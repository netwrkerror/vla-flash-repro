"""Summarize one run folder (logs/<run>) into report.json + report.md.

Process dirs: <run>/remote/<run_id>/shards/<shard_id>/attempt-N/<method>/ . The highest
attempt per shard is analyzed; earlier attempts are listed, never dropped from disk.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis import report  # noqa: E402
from harness import stats  # noqa: E402

# Cold reference: smoke run 20261209-0126 (logs/20261209-0114-smoke-gpu), no compile cache,
# libero_spatial, n = 1 process per backend.
SMOKE_COLD = {
    "compiled": {"startup_s": 94.05, "warmup_ms": 784026.9, "first_request_ms": 662094.0},
    "triton": {"startup_s": 16.01, "warmup_ms": 24406.4, "first_request_ms": 15996.3},
}
DRAFT_BACKEND = {"flash": "compiled (fp32 draft)", "flash_triton": "triton (bf16 draft)"}
MIN_RATIO_N = 20


def _attempt_num(p: Path) -> int:
    m = re.match(r"attempt-(\d+)$", p.name)
    return int(m.group(1)) if m else -1


def discover(logdir: Path) -> tuple[list[dict], dict]:
    procs, attempts = [], {}
    for shard in sorted(logdir.glob("remote/*/shards/*")):
        atts = sorted((a for a in shard.glob("attempt-*") if a.is_dir()), key=_attempt_num)
        if not atts:
            continue
        attempts[shard.name] = [a.name for a in atts]
        last = atts[-1]
        spec = json.loads((last / "spec.json").read_text()) if (last / "spec.json").exists() else {}
        ss = json.loads((last / "shard_summary.json").read_text()) if (last / "shard_summary.json").exists() else {}
        for m in spec.get("methods", []):
            mdir = last / m["name"]
            if not (mdir / "summary.json").exists():
                procs.append({"shard": shard.name, "suite": spec["suite"], "method": m["name"],
                              "backend": m["backend"], "missing": True, "container_s": ss.get("container_s")})
                continue
            p = report.load_process(mdir)
            p.update({"shard": shard.name, "suite": spec["suite"], "method": m["name"], "backend": m["backend"],
                      "container_s": ss.get("container_s"), "order": [x["name"] for x in spec["methods"]].index(m["name"])})
            p["analysis"] = report.analyze_process(p)
            procs.append(p)
    return procs, attempts


def _pool(procs, method, key="sample_actions_ms", rounds=False):
    xs = []
    for p in procs:
        if p.get("missing") or p["method"] != method:
            continue
        reqs = p["requests"]
        if not rounds:
            xs += [r[key] for r in reqs if r["_warm"]]
        else:
            g: dict = {}
            for r in reqs:
                g.setdefault((r["task_id"], r["episode_idx"], r["env_step"]), []).append(r)
            xs += [sum(x[key] for x in rs) for rs in g.values() if all(x["_warm"] for x in rs)]
    return xs


def _s(xs):
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in stats.summarize(xs).items()} if xs else None


def build(logdir: Path) -> dict:
    procs, attempts = discover(logdir)
    ok = [p for p in procs if not p.get("missing")]
    methods = sorted({p["method"] for p in ok}, key=["torch", "triton", "flash", "flash_triton"].index)

    per_process = []
    for p in procs:
        row = {k: p.get(k) for k in ("shard", "suite", "method", "backend", "order", "missing")}
        if not p.get("missing"):
            a = p["analysis"]
            row.update({k: a[k] for k in ("server_startup_s", "first_request_ms", "warmup_cutoff_requests",
                                          "warmup_requests_ms_sum", "n_requests", "n_warm_requests",
                                          "slow_after_cutoff", "n_warm_rounds", "acceptance", "client_exit")})
            row["per_request_ms"], row["per_round_ms"] = a["per_request_ms"], a["per_round_ms"]
            row["per_request_by_route"] = a["per_request_by_route"]
            row["episodes"] = a["episodes"]
            row["cache_new_files"] = (p["summary"].get("cache") or {}).get("new_files")
        per_process.append(row)

    pooled = {m: {"per_request_ms": _s(_pool(ok, m)), "per_round_ms": _s(_pool(ok, m, rounds=True))} for m in methods}

    acceptance = {}
    for m in ("flash", "flash_triton"):
        ds = [r for p in ok if p["method"] == m for r in p["requests"] if r["route_type"] == "draft"]
        if ds:
            acceptance[m] = {
                "draft_backend": DRAFT_BACKEND[m], "n_draft_requests": len(ds),
                "accept_any": round(sum(r["accepted_prefix_len"] > 0 for r in ds) / len(ds), 4),
                "accept_full_chunk": round(sum(r["accepted_prefix_len"] >= 12 for r in ds) / len(ds), 4),
                "mean_accepted_len": round(sum(r["accepted_prefix_len"] for r in ds) / len(ds), 3),
                "per_suite": {p["suite"]: p["analysis"]["acceptance"] for p in ok if p["method"] == m},
            }

    ratios = {}
    for m in ("flash", "flash_triton"):
        ps = [p for p in ok if p["method"] == m]
        if ps:
            r = report.draft_full_ratio(ps)
            r["total_ms"] = report.draft_full_ratio(ps, key="total_ms")
            r["meets_min_n"] = r["n_num"] >= MIN_RATIO_N and r["n_den"] >= MIN_RATIO_N
            r["per_suite"] = {p["suite"]: report.draft_full_ratio([p]) for p in ps}
            ratios[m] = r

    cache = []
    for p in ok:
        a, ref = p["analysis"], SMOKE_COLD[p["backend"]]
        cache.append({"suite": p["suite"], "method": p["method"], "order_in_container": p["order"],
                      "startup_s": a["server_startup_s"], "first_request_ms": a["first_request_ms"],
                      "warmup_ms": a["warmup_requests_ms_sum"],
                      "warmup_vs_smoke_cold": round(a["warmup_requests_ms_sum"] / ref["warmup_ms"], 4),
                      "new_cache_files": (p["summary"].get("cache") or {}).get("new_files")})

    paired = {}
    for suite in sorted({p["suite"] for p in ok}):
        rnd = {p["method"]: p["analysis"]["per_round_ms"] for p in ok if p["suite"] == suite}
        ft = (rnd.get("flash_triton") or {}).get("mean")
        if ft:
            paired[suite] = {f"{b}/flash_triton": round(rnd[b]["mean"] / ft, 3)
                             for b in ("triton", "torch") if rnd.get(b)}

    shards = {}
    manifest = json.loads((logdir / "manifest.json").read_text()) if (logdir / "manifest.json").exists() else []
    for item in manifest:
        res = item.get("result") or {}
        cs = res.get("container_s")
        shards[item["shard_id"]] = {"wall_s_local": item.get("wall_s"), "container_s": cs, "error": item.get("error"),
                                    "est_usd": round(cs / 3600 * (1.99 + 4 * 0.0473 + 32 * 0.008), 3) if cs else None}
    return {
        "definitions": report.__doc__,
        "attempts": attempts,
        "per_process": per_process,
        "pooled_warm_by_method": pooled,
        "acceptance": acceptance,
        "draft_full_ratio": ratios,
        "cache_reuse": {"smoke_cold_reference": SMOKE_COLD, "processes": cache},
        "paired_round_ratio_indicative": paired,
        "shards": shards,
        "est_usd_total_from_container_s": round(sum(v["est_usd"] or 0 for v in shards.values()), 3),
    }


def _fmt(x, nd=1):
    return "-" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def to_md(rep: dict, logdir: Path) -> str:
    L = [f"# Run report: {logdir.name}", "",
         "Server-side `sample_actions_ms`, warm requests only (cut-off rule in report.json `definitions`).",
         "Pilot numbers carry no verdict.", "",
         "## Per server process", "",
         "| suite | method | order | startup s | 1st req ms | cut-off (req) | warmup ms | warm req | req mean | req p50 | req p90 | req p99 | rounds | round mean | round p50 | round p90 | round p99 | slow after | eps ok |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rep["per_process"]:
        if r.get("missing"):
            L.append(f"| {r['suite']} | {r['method']} | - | MISSING | | | | | | | | | | | | | | | |")
            continue
        q, d = r["per_request_ms"] or {}, r["per_round_ms"] or {}
        e = r["episodes"]
        L.append(f"| {r['suite']} | {r['method']} | {r['order']} | {_fmt(r['server_startup_s'])} | {_fmt(r['first_request_ms'])} | "
                 f"{r['warmup_cutoff_requests']} | {_fmt(r['warmup_requests_ms_sum'])} | {r['n_warm_requests']} | "
                 f"{_fmt(q.get('mean'), 2)} | {_fmt(q.get('p50'), 2)} | {_fmt(q.get('p90'), 2)} | {_fmt(q.get('p99'), 2)} | "
                 f"{r['n_warm_rounds']} | {_fmt(d.get('mean'), 2)} | {_fmt(d.get('p50'), 2)} | {_fmt(d.get('p90'), 2)} | "
                 f"{_fmt(d.get('p99'), 2)} | {r['slow_after_cutoff']} | {e['success']}/{e['n']} |")
    L += ["", "## Pooled warm latency by method (all suites)", "",
          "| method | req n | req mean | req p50 | req p90 | req p99 | round n | round mean | round p50 | round p90 | round p99 |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m, v in rep["pooled_warm_by_method"].items():
        q, d = v["per_request_ms"] or {}, v["per_round_ms"] or {}
        L.append(f"| {m} | {q.get('n')} | {_fmt(q.get('mean'), 2)} | {_fmt(q.get('p50'), 2)} | {_fmt(q.get('p90'), 2)} | "
                 f"{_fmt(q.get('p99'), 2)} | {d.get('n')} | {_fmt(d.get('mean'), 2)} | {_fmt(d.get('p50'), 2)} | "
                 f"{_fmt(d.get('p90'), 2)} | {_fmt(d.get('p99'), 2)} |")
    L += ["", "## Acceptance (all draft requests)", "", "| method | draft | n | L>0 | L=12 | mean L |", "|---|---|---|---|---|---|"]
    for m, a in rep["acceptance"].items():
        L.append(f"| {m} | {a['draft_backend']} | {a['n_draft_requests']} | {a['accept_any']} | {a['accept_full_chunk']} | {a['mean_accepted_len']} |")
    L += ["", "## Draft / full latency ratio (warm, pooled)", "",
          "| method | n draft | n full | ratio (sample_actions_ms) | 95% CI (request-level) | ratio (total_ms) | n >= 20 both |",
          "|---|---|---|---|---|---|---|"]
    for m, r in rep["draft_full_ratio"].items():
        L.append(f"| {m} | {r['n_num']} | {r['n_den']} | {r['ratio']} | {r.get('ci95_request_level')} | "
                 f"{r['total_ms']['ratio']} | {r['meets_min_n']} |")
    L += ["", "## Compile cache reuse (vs smoke cold, libero_spatial, no cache)", "",
          "| suite | method | order | startup s | 1st req ms | warmup ms | warmup / smoke cold | new cache files |",
          "|---|---|---|---|---|---|---|---|"]
    for c in rep["cache_reuse"]["processes"]:
        L.append(f"| {c['suite']} | {c['method']} | {c['order_in_container']} | {_fmt(c['startup_s'])} | {_fmt(c['first_request_ms'])} | "
                 f"{_fmt(c['warmup_ms'])} | {c['warmup_vs_smoke_cold']} | {c['new_cache_files']} |")
    L += ["", "## Paired per-round mean ratios (same container; indicative only)", ""]
    for s, v in rep["paired_round_ratio_indicative"].items():
        L.append(f"- {s}: " + ", ".join(f"{k} = {x}" for k, x in v.items()))
    L += ["", "## Shards and cost", "", "| shard | container s | est $ | error |", "|---|---|---|---|"]
    for k, v in rep["shards"].items():
        L.append(f"| {k} | {_fmt(v['container_s'])} | {_fmt(v['est_usd'], 3)} | {v['error'] or ''} |")
    L += ["", f"Estimated from container time: ${rep['est_usd_total_from_container_s']}. "
          "Billing snapshots: billing_before.txt / billing_after.txt (billing can lag).", ""]
    return "\n".join(L)


def main(logdir: Path) -> None:
    logdir = Path(logdir)
    rep = build(logdir)
    (logdir / "report.json").write_text(json.dumps(rep, indent=2, default=str))
    (logdir / "report.md").write_text(to_md(rep, logdir))
    print(f"[summarize_run] wrote {logdir / 'report.md'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
