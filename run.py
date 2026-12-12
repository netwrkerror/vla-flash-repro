#!/usr/bin/env python3
"""Realtime-VLA FLASH reproduction, end to end on Modal L40S.

    uv run run.py --mode pilot --budget-usd 9.70            # launch, pull, analyze
    uv run run.py --mode pilot --budget-usd 9.70 --dry-run  # write config only, no Modal
    uv run run.py --analyze-only logs/<run>                 # re-run analysis on pulled data

Methods (D-004): torch = compiled + force-full, triton = triton + force-full,
flash = compiled, flash_triton = triton. Paper settings per suite come from upstream's
own scripts/spec/exp/config/main_exp.json (byte copy at config/main_exp.da6cecc.json).

Every run gets logs/<UTC YYYYMMDD-HHMM>-<mode>/ with command.txt, config.json, env.json,
stdout.txt/stderr.txt, billing snapshots, manifest.json and remote/ (raw shard outputs).
Analysis goes to <logdir>/report.{json,md} and is copied to results/<mode>/.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

def usd_per_h(memory_mb: int = 32768) -> float:
    """L40S + 4 cores + memory (modal billing rates, 2026-12-08)."""
    return 1.99 + 4 * 0.0473 + memory_mb / 1024 * 0.008


GPU_USD_PER_H = usd_per_h()
SUITES = ("libero_spatial", "libero_object", "libero_goal", "libero_10")
METHODS = {
    "torch": {"name": "torch", "backend": "compiled", "force_full": True},
    "triton": {"name": "triton", "backend": "triton", "force_full": True},
    "flash": {"name": "flash", "backend": "compiled", "force_full": False},
    "flash_triton": {"name": "flash_triton", "backend": "triton", "force_full": False},
}
METHOD_ORDER = ["torch", "triton", "flash", "flash_triton"]
DIAGNOSTICS = {  # never Table 1 rows (VERDICT_CRITERIA rule 7)
    "diag_verify_profile": {"name": "diag_verify_profile", "backend": "compiled", "force_full": False,
                            "launcher": "/opt/remote/diag_verify_server.py", "tasks": "0-9", "trials": 2,
                            "env": {"DIAG_SKIP": "8", "DIAG_N": "20"}},
}
MAX_CONCURRENT = 10  # Modal GPU concurrency we plan for

MODES = {
    # Paired only: one container per suite runs all 4 methods on the same GPU (D-006).
    # Re-runs of every mode launch all methods via the bare launcher (D-013). The recorded pilot
    # and reduced runs (logs/) used the documented launch; their config.json says so.
    "pilot": {"paired": {"tasks": "0", "trials": 3}, "main": None, "launcher": True,
              "restore_set": "smoke", "save_cache": False,
              "container_timeout_s": 3480, "server_timeout_s": 1800,
              "client_timeout_s": {"compiled": 2400, "triton": 1200}},
    # Approved 2026-12-10: paired 10 tasks x 3 trials; reduced main 10 x 10; diagnostic 2
    # (compiled verify profiling) in the paired libero_spatial container. Budget <= $15.
    "reduced": {"paired": {"tasks": "0-9", "trials": 3}, "main": {"tasks": "0-9", "trials": 10}, "launcher": True,
                "restore_set": "smoke", "save_cache": False,
                "diagnostics": {"libero_spatial": ["diag_verify_profile"]},
                "container_timeout_s": 5400, "server_timeout_s": 1800,
                "client_timeout_s": {"compiled": 5400, "triton": 5400}},
    # Diagnostic 3 (approved 2026-12-10, <= $2): launch path x compile cache, FLASH-pi0 and
    # Torch-pi0, libero_spatial, one container, each process with its own cache copy.
    "diag3": {"paired": None, "main": None, "container_timeout_s": 2940, "server_timeout_s": 1800,
              "client_timeout_s": {"compiled": 1800, "triton": 1200}},
    # Diagnostic 3, second container: the first (20261210-1442) was terminated by Modal after 3 of
    # 8 processes. Most discriminating first; torch__row_empty left out to stay within $2 total.
    "diag3b": {"paired": None, "main": None, "container_timeout_s": 1980, "server_timeout_s": 1800,
               "client_timeout_s": {"compiled": 1800, "triton": 1200}, "memory_mb": 49152},
    # Diagnostic 3c (approved 2026-12-10, <= $0.70, one attempt): bisect the launcher; Triton check.
    "diag3c": {"paired": None, "main": None, "container_timeout_s": 960, "server_timeout_s": 600,
               "client_timeout_s": {"compiled": 600, "triton": 400}, "memory_mb": 49152},
    # Approved 2026-12-10 (D-015): same-GPU tasks 0 and 5 x 50 trials; main 10 x 50; guard $55.
    # D-013: every method through the bare launcher (upstream server script unmodified).
    "full": {"paired": {"tasks": "0,5", "trials": 50}, "main": {"tasks": "0-9", "trials": 50},
             "launcher": True, "memory_mb": 49152, "restore_set": "smoke", "save_cache": False,
             "container_timeout_s": 6000, "server_timeout_s": 1800,  # longest shard ~75 min expected
             "client_timeout_s": {"compiled": 6000, "triton": 6000}},
}


_PATH_NORM = None


def redact(text: str) -> str:
    """Repo-relative paths in logs: repo root -> '.', anything outside it -> '<workspace>',
    agent temp folders -> '<scratch>' (tools/pathnorm.py)."""
    global _PATH_NORM
    if _PATH_NORM is None:
        sys.path.insert(0, str(ROOT / "tools"))
        import pathnorm
        _PATH_NORM = pathnorm.build(ROOT)
    for _, rx, repl in _PATH_NORM:
        text = rx.sub(repl, text)
    return text


class Tee:
    """Console + log file. The log copy has repo-relative paths (see redact)."""

    def __init__(self, console, logfile):
        self.console, self.logfile = console, logfile

    @property
    def streams(self):
        return (self.console, self.logfile)

    def write(self, s):
        self.console.write(s)
        self.console.flush()
        self.logfile.write(redact(s))
        self.logfile.flush()

    def flush(self):
        for st in self.streams:
            st.flush()

    def isatty(self):
        return False


def paper_settings() -> tuple[dict, dict]:
    spec = json.loads((ROOT / "config" / "main_exp.da6cecc.json").read_text())
    per_suite = {}
    for run in spec["runs"]:
        sa = dict(run["server_args"])
        sa.pop("backend")  # set per method
        per_suite[run["suites"][0]] = sa
    return per_suite, spec["client_base_args"]


# D-013 (2026-12-10): launch-path sensitivity in our environment. Upstream's server, started as
# `python scripts/spec/spec_serve_policy.py`, runs the compiled verify at 16-33 ms; started via
# this launcher (imports torch and upstream's runtime module from the repo root, then runs the
# unmodified script with runpy; no logging, wrapping or dumps) it runs at ~4-5 ms. Triton
# unchanged. Tested in diagnostics 3/3c (results/diag3/). Mechanism not identified.
BARE_LAUNCHER = {"launcher": "/opt/remote/diag_verify_server.py",
                 "env": {"DIAG_WRAP": "0", "DIAG_LOGS": "0", "DIAG_DUMP": "0"}}

DIAG3_CONDITIONS = {  # launch path x cache; "row" = upstream script exactly as the Table 1 rows
    "row_restored": {"cache_mode": "restored"},
    "launcher_logs": {"cache_mode": "restored", "launcher": "/opt/remote/diag_verify_server.py", "env": {"DIAG_WRAP": "0"}},
    "launcher_wrapped": {"cache_mode": "restored", "launcher": "/opt/remote/diag_verify_server.py",
                         "env": {"DIAG_WRAP": "1", "DIAG_SKIP": "8", "DIAG_N": "20"}},
    "row_empty": {"cache_mode": "empty"},
    # diagnostic 3c: bisect the launcher
    "launcher_nologs": {"cache_mode": "restored", "launcher": "/opt/remote/diag_verify_server.py",
                        "env": {"DIAG_WRAP": "0", "DIAG_LOGS": "0", "DIAG_DUMP": "0"}},
    "row_torchlogs": {"cache_mode": "restored", "env": {"TORCH_LOGS": "cudagraph_static_inputs"}},
}
DIAG3_ORDER = {
    "diag3": ["flash__row_restored", "torch__launcher_logs", "flash__launcher_wrapped", "torch__row_restored",
              "flash__launcher_logs", "torch__launcher_wrapped", "flash__row_empty", "torch__row_empty"],
    "diag3b": ["flash__launcher_logs", "torch__row_restored", "torch__launcher_wrapped", "flash__row_empty"],
    "diag3c": ["flash__launcher_nologs", "flash__row_torchlogs", "flash_triton__row_restored",
               "flash_triton__launcher_logs", "flash_triton__launcher_nologs"],
}


def build_shards(mode: str, run_id: str) -> list[dict]:
    cfg = MODES[mode]
    settings, client = paper_settings()
    common = {"run_id": run_id, "seed": client["seed"], "server_timeout_s": cfg["server_timeout_s"],
              "client_timeout_s": cfg["client_timeout_s"], "restore_cache": True,
              "restore_set": cfg.get("restore_set", "all"), "save_cache": cfg.get("save_cache", True)}
    launch = BARE_LAUNCHER if cfg.get("launcher") else {}

    def meth(name: str) -> dict:
        return {**METHODS[name], **launch}

    if mode in DIAG3_ORDER:
        procs = []
        for name in DIAG3_ORDER[mode]:
            meth, cond = name.split("__", 1)
            procs.append({**METHODS[meth], **DIAG3_CONDITIONS[cond], "name": name, "condition": cond,
                          "row_method": meth, "tasks": "0-3", "trials": 1})
        return [{**common, "shard_id": f"{mode}__libero_spatial", "kind": "diag3", "suite": "libero_spatial",
                 "settings": settings["libero_spatial"], "methods": [], "diagnostics": procs,
                 "tasks": "0-3", "trials": 1, "isolate_cache": True, "save_cache": False,
                 "restore_set": "smoke"}]  # exactly what the reduced-run rows restored
    shards = []
    if cfg["paired"]:
        for i, suite in enumerate(SUITES):
            order = METHOD_ORDER[i:] + METHOD_ORDER[:i]  # rotate so no method always runs first
            diags = [DIAGNOSTICS[d] for d in cfg.get("diagnostics", {}).get(suite, [])]
            shards.append({**common, "shard_id": f"paired__{suite}", "kind": "paired", "suite": suite,
                           "settings": settings[suite], "methods": [meth(m) for m in order],
                           "diagnostics": diags, **cfg["paired"]})
    if cfg["main"]:
        for suite in reversed(SUITES):  # longest suite (libero_10) first
            for m in METHOD_ORDER:
                shards.append({**common, "shard_id": f"main__{m}__{suite}", "kind": "main", "suite": suite,
                               "settings": settings[suite], "methods": [meth(m)], **cfg["main"]})
    return shards


def _sh(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    return redact(p.stdout + p.stderr)


def make_logdir(mode: str) -> Path:
    base = ROOT / "logs" / f"{dt.datetime.now(dt.timezone.utc):%Y%m%d-%H%M}-{mode}"
    d, i = base, 2
    while d.exists():
        d, i = Path(f"{base}-{i}"), i + 1
    d.mkdir(parents=True)
    return d


FATAL_ERRORS = ("RemoteError", "FunctionTimeoutError", "InputCancellation", "ExecutionError", "InvalidError")
MAX_TRANSIENT = 40  # consecutive polling errors (x 15 s = 10 min) before a shard counts as failed


def _save_calls(logdir: Path, calls: list[dict]) -> None:
    rows = [{k: c.get(k) for k in ("shard_id", "call_id", "t0", "t1", "error")} for c in calls]
    (logdir / "calls.json").write_text(json.dumps(rows, indent=2))


def launch(shards: list[dict], timeout_s: int, budget_usd: float, logdir: Path, memory_mb: int = 32768,
           prior: list[dict] | None = None) -> list[dict]:
    """Detached app: containers keep running if this process loses its connection (the full run
    of 20261210-1648 and diag 3 were killed by "local client disconnected"). Every call id is
    written to calls.json, so `run.py --resume <logdir>` can re-attach and keep the budget clock."""
    os.environ["VLA_SHARD_TIMEOUT_S"] = str(timeout_s)
    os.environ["VLA_SHARD_MEMORY_MB"] = str(memory_mb)
    import modal

    import modal_app

    by_id = {spec["shard_id"]: spec for spec in shards}
    calls: list[dict] = []
    for row in prior or []:  # resume: re-attach to calls launched by an earlier process
        c = {**row, "spec": by_id[row["shard_id"]], "transient": 0}
        if c.get("call_id") and c.get("t1") is None:
            c["call"] = modal.FunctionCall.from_id(c["call_id"])
        calls.append(c)
    started = {c["shard_id"] for c in calls}
    pending = [spec for spec in shards if spec["shard_id"] not in started]  # paired first
    cancelled = any(c.get("error") == "cancelled by budget guard" for c in calls)
    with modal.enable_output(), modal_app.app.run(detach=True):
        while pending or any(c["t1"] is None for c in calls):
            while pending and not cancelled and sum(c["t1"] is None for c in calls) < MAX_CONCURRENT:
                spec = pending.pop(0)
                call = modal_app.run_shard.spawn(spec)
                calls.append({"shard_id": spec["shard_id"], "spec": spec, "call": call, "call_id": call.object_id,
                              "t0": time.time(), "t1": None, "transient": 0})
                print(f"[run.py] spawned {spec['shard_id']} ({call.object_id})", flush=True)
                _save_calls(logdir, calls)
            for c in calls:
                if c["t1"] is not None:
                    continue
                try:
                    c["result"] = c["call"].get(timeout=0)
                    c["t1"] = time.time()
                    print(f"[run.py] done {c['shard_id']} in {c['t1'] - c['t0']:.0f}s", flush=True)
                except (TimeoutError, modal.exception.TimeoutError):  # not done yet
                    c["transient"] = 0
                except Exception as exc:
                    name = type(exc).__name__
                    if name in FATAL_ERRORS or c["transient"] >= MAX_TRANSIENT:
                        c["error"], c["t1"] = f"{name}: {exc}", time.time()  # keep failures as data
                        print(f"[run.py] FAILED {c['shard_id']}: {c['error']}", flush=True)
                    else:  # connection trouble on our side: the detached container keeps running
                        c["transient"] += 1
                        print(f"[run.py] transient {name} polling {c['shard_id']} ({c['transient']})", flush=True)
                _save_calls(logdir, calls)
            now = time.time()
            # Conservative: every container billed from spawn until it returns.
            est = sum(((c["t1"] or now) - c["t0"]) for c in calls) / 3600 * usd_per_h(memory_mb)
            if not cancelled and est > budget_usd:
                print(f"[run.py] BUDGET GUARD: projected ${est:.2f} > ${budget_usd:.2f}; cancelling", flush=True)
                for c in calls:
                    if c["t1"] is None:
                        try:
                            c["call"].cancel()
                        except Exception as exc:
                            print(f"[run.py] cancel failed for {c['shard_id']}: {exc}", flush=True)
                        c["error"], c["t1"] = "cancelled by budget guard", time.time()
                for spec in pending:
                    calls.append({"shard_id": spec["shard_id"], "spec": spec, "call_id": None, "t0": now, "t1": now,
                                  "error": "not started (budget guard)"})
                pending = []
                cancelled = True
                _save_calls(logdir, calls)
            time.sleep(15)
    results = [{"shard_id": c["shard_id"], "call_id": c.get("call_id"), "wall_s": round(c["t1"] - c["t0"], 1),
                "error": c.get("error"), "result": c.get("result")} for c in calls]
    (logdir / "manifest.json").write_text(json.dumps(results, indent=2, default=str))
    return results


def pull(run_id: str, logdir: Path) -> None:
    dest = logdir / "remote"
    dest.mkdir(exist_ok=True)
    subprocess.run(["modal", "volume", "get", "--force", "vla-flash-runs", f"/{run_id}", str(dest)], cwd=ROOT)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=sorted(MODES))
    ap.add_argument("--budget-usd", type=float, help="hard cap; shards are cancelled past it")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--analyze-only", type=Path, help="existing logs/<run> folder")
    ap.add_argument("--resume", type=Path, help="re-attach to a run's detached calls (logs/<run>)")
    args = ap.parse_args()

    from analysis import summarize_run

    if args.analyze_only:
        summarize_run.main(args.analyze_only)
        return 0
    if args.resume:
        return resume(args.resume)
    if not args.mode or args.budget_usd is None:
        ap.error("--mode and --budget-usd are required")

    logdir = make_logdir(args.mode)
    out_f, err_f = open(logdir / "stdout.txt", "w"), open(logdir / "stderr.txt", "w")
    sys.stdout, sys.stderr = Tee(sys.__stdout__, out_f), Tee(sys.__stderr__, err_f)
    run_id = logdir.name
    shards = build_shards(args.mode, run_id)
    cfg = MODES[args.mode]
    (logdir / "command.txt").write_text(redact(shlex.join([sys.executable, *sys.argv])) + "\n")
    config = {"mode": args.mode, "run_id": run_id, "budget_usd": args.budget_usd, "gpu_usd_per_h": GPU_USD_PER_H,
              "mode_config": cfg, "methods": METHODS, "git_sha": _sh(["git", "rev-parse", "HEAD"]).strip(),
              "git_dirty": bool(_sh(["git", "status", "--porcelain", "--untracked-files=no"]).strip()),
              "shards": shards}
    (logdir / "config.json").write_text(json.dumps(config, indent=2))
    (logdir / "env.json").write_text(_sh([sys.executable, "-m", "harness.env_info", "--no-redact"]))
    worst = len(shards) * cfg["container_timeout_s"] / 3600 * usd_per_h(cfg.get("memory_mb", 32768))
    print(f"[run.py] {run_id}: {len(shards)} shards; timeout-bound worst case ${worst:.2f}; budget ${args.budget_usd:.2f}")
    if config["git_dirty"]:
        print("[run.py] WARNING: tracked files have uncommitted changes")
    if args.dry_run:
        print("[run.py] dry run: nothing launched")
        return 0

    (logdir / "billing_before.txt").write_text(_sh(["modal", "billing", "summary"]))
    try:
        launch(shards, cfg["container_timeout_s"], args.budget_usd, logdir, cfg.get("memory_mb", 32768))
    finally:
        pull(run_id, logdir)
        (logdir / "billing_after.txt").write_text(_sh(["modal", "billing", "summary"]))
    summarize_run.main(logdir)
    dest = ROOT / "results" / args.mode / run_id
    dest.mkdir(parents=True, exist_ok=True)
    for f in ("report.json", "report.md"):
        if (logdir / f).exists():
            shutil.copy2(logdir / f, dest / f)
    return 0


def resume(logdir: Path) -> int:
    from analysis import summarize_run

    out_f, err_f = open(logdir / "stdout.txt", "a"), open(logdir / "stderr.txt", "a")
    sys.stdout, sys.stderr = Tee(sys.__stdout__, out_f), Tee(sys.__stderr__, err_f)
    config = json.loads((logdir / "config.json").read_text())
    cfg = MODES[config["mode"]]
    prior = json.loads((logdir / "calls.json").read_text()) if (logdir / "calls.json").exists() else []
    print(f"[run.py] resume {logdir.name}: {len(prior)} calls on record")
    try:
        launch(config["shards"], cfg["container_timeout_s"], config["budget_usd"], logdir,
               cfg.get("memory_mb", 32768), prior=prior)
    finally:
        pull(config["run_id"], logdir)
        (logdir / "billing_after.txt").write_text(_sh(["modal", "billing", "summary"]))
    summarize_run.main(logdir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
