"""Diagnostic 3: does the launch path or the restored compile cache decide compiled speed?

Reads every diag3 process (logs/*-diag3*/remote/*/shards/diag3*/attempt-*/<method>__<condition>/)
and, as earlier observations of the same conditions on libero_spatial, the reduced run's
FLASH-pi0 / Torch-pi0 rows (row launch, shared restored cache) and diagnostic 2 (wrapped
launcher). Per process: verify p50 (warm draft requests, upstream action_verify_ms), draft
request p50, full request p50, startup, first request, new cache files, dynamo counters.
Latency-only; none of this is a Table 1 row (VERDICT_CRITERIA rule 7).
Usage: uv run analysis/diag3.py  ->  results/diag3/diag3.{json,md}
"""

from __future__ import annotations

import json
from pathlib import Path
import statistics as st
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis import report  # noqa: E402


def _p50(xs):
    return round(st.median(xs), 2) if xs else None


def process_row(d: Path, source: str, condition: str, method: str) -> dict:
    p = report.load_process(d)
    a = report.analyze_process(p)
    w = [r for r in p["requests"] if r["_warm"]]
    dr = [r for r in w if r["route_type"] == "draft"]
    fu = [r for r in w if r["route_type"] == "full"]
    s = json.loads((d / "summary.json").read_text()) if (d / "summary.json").exists() else {}
    diag = d / "diag" / "diag_verify.json"
    counters = json.loads(diag.read_text()).get("dynamo_counters", {}) if diag.exists() else {}
    return {
        "source": source, "process": d.name, "method": method, "condition": condition,
        "startup_s": s.get("server_startup_s"), "first_request_s": round(a["first_request_ms"] / 1000, 1) if a["first_request_ms"] else None,
        "warmup_cutoff": a["warmup_cutoff_requests"], "n_warm_draft": len(dr), "n_warm_full": len(fu),
        "verify_p50_ms": _p50([r["action_verify_ms"] for r in dr]),
        "draft_req_p50_ms": _p50([r["sample_actions_ms"] for r in dr]),
        "full_req_p50_ms": _p50([r["sample_actions_ms"] for r in fu]),
        "new_cache_files": (s.get("cache") or {}).get("new_files"),
        "dynamo_unique_graphs": (counters.get("stats") or {}).get("unique_graphs"),
        "dynamo_graph_breaks": counters.get("graph_break"),
        "client_exit": (s.get("client") or {}).get("exit"),
    }


def collect() -> list[dict]:
    rows = []
    for d in sorted(ROOT.glob("logs/*-diag3*/remote/*/shards/diag3*/attempt-*/*__*")):
        if (d / "client").exists() and list(d.glob("client/*/episode_log.json")):
            method, cond = d.name.split("__", 1)
            rows.append(process_row(d, d.parents[5].name, cond, method))  # logs/<run>/remote/<id>/shards/<s>/attempt-N/<p>
    ref = ROOT / "logs/20261210-1318-reduced-2/remote/20261210-1318-reduced-2/shards"
    for glob, cond, method in (("paired__libero_spatial/attempt-*/flash", "row_restored_shared (reduced)", "flash"),
                               ("main__flash__libero_spatial/attempt-*/flash", "row_restored_shared (reduced)", "flash"),
                               ("paired__libero_spatial/attempt-*/torch", "row_restored_shared (reduced)", "torch"),
                               ("main__torch__libero_spatial/attempt-*/torch", "row_restored_shared (reduced)", "torch"),
                               ("paired__libero_spatial/attempt-*/diag_verify_profile", "launcher_wrapped_shared (diag 2)", "flash")):
        for d in sorted(ref.glob(glob)):
            rows.append(process_row(d, "20261210-1318-reduced-2", cond, method))
    return rows


def to_md(rows: list[dict]) -> str:
    L = ["# Diagnostic 3: launch path x compile cache (libero_spatial, L40S)", "",
         "Warm requests; p50 of upstream server-side timers. `restored` = smoke cache archives, copied per",
         "process (diag 3) or shared within the container (reduced run). Latency-only, never a row.", "",
         "| source | method | condition | startup s | 1st req s | warm draft n | verify p50 ms | draft req p50 ms | full req p50 ms | new cache files | dynamo graphs |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        nc = r["new_cache_files"]
        ncs = sum(nc.values()) if isinstance(nc, dict) else nc
        L.append(f"| {r['source']} | {r['method']} | {r['condition']} | {r['startup_s']} | {r['first_request_s']} | "
                 f"{r['n_warm_draft']} | {r['verify_p50_ms']} | {r['draft_req_p50_ms']} | {r['full_req_p50_ms']} | "
                 f"{ncs} | {r['dynamo_unique_graphs']} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    rows = collect()
    out = ROOT / "results" / "diag3"
    out.mkdir(parents=True, exist_ok=True)
    (out / "diag3.json").write_text(json.dumps(rows, indent=2, default=str))
    (out / "diag3.md").write_text(to_md(rows))
    print(to_md(rows))
