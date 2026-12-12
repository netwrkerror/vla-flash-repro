"""Summarize one run folder (logs/<run>) into report.json + report.md (+ explainer.json).

Process dirs: <run>/remote/<run_id>/shards/<shard_id>/attempt-N/<method>/ . The highest
attempt per shard is analyzed; earlier attempts are listed, never dropped from disk.
Blocks: "paired" (same-GPU shards; verdict ratios, D-006) and "main" (one method per
container; success rates, secondary ratios). Diagnostics are summarized separately and
never enter a method row (VERDICT_CRITERIA rule 7).
Wording until the full run + diagnosis are done (the author, 2026-12-10): a pair whose
criterion (1) is not met is "not reproduced on the released code (L40S)", never "falsified".
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis import report  # noqa: E402
from analysis import upstream_metrics  # noqa: E402
from harness import stats  # noqa: E402

# Cold reference: smoke run 20261209-0126 (logs/20261209-0114-smoke-gpu), no compile cache,
# libero_spatial, n = 1 process per backend.
SMOKE_COLD = {
    "compiled": {"startup_s": 94.05, "warmup_ms": 784026.9, "first_request_ms": 662094.0},
    "triton": {"startup_s": 16.01, "warmup_ms": 24406.4, "first_request_ms": 15996.3},
}
DRAFT_BACKEND = {"flash": "compiled (fp32 draft)", "flash_triton": "triton (bf16 draft)"}
MIN_RATIO_N = 20
SUITES = ("libero_spatial", "libero_object", "libero_goal", "libero_10")
# Paper Table 2 (arXiv 2605.13778, p. 8; PDF sha256 7f69c624...), percent. FLASH = FLASH-pi0.
PAPER_TABLE2 = {
    "flash": {"FR": dict(zip(SUITES, (71.6, 72.4, 63.7, 57.5))), "Acc": dict(zip(SUITES, (75.8, 78.1, 81.4, 82.4)))},
    "flash_triton": {"FR": dict(zip(SUITES, (68.9, 86.4, 62.4, 49.6))), "Acc": dict(zip(SUITES, (60.2, 89.3, 66.9, 62.5)))},
}
# Upstream issue #4 (dexmal/realtime-vla-flash, opened 2026-10-01, open, 0 comments), FLASH+Triton, percent.
ISSUE4_FLASH_TRITON = {"round": dict(zip(SUITES, (75.6, 88.1, 70.7, 61.8))),
                       "action": dict(zip(SUITES, (69.1, 86.2, 63.2, 48.8)))}


def _attempt_num(p: Path) -> int:
    m = re.match(r"attempt-(\d+)$", p.name)
    return int(m.group(1)) if m else -1


def discover(logdir: Path) -> tuple[list[dict], dict, list[dict]]:
    procs, attempts, diags = [], {}, []
    for shard in sorted(logdir.glob("remote/*/shards/*")):
        atts = sorted((a for a in shard.glob("attempt-*") if a.is_dir()), key=_attempt_num)
        if not atts:
            continue
        attempts[shard.name] = [a.name for a in atts]
        last = atts[-1]
        spec = json.loads((last / "spec.json").read_text()) if (last / "spec.json").exists() else {}
        ss = json.loads((last / "shard_summary.json").read_text()) if (last / "shard_summary.json").exists() else {}
        kind = spec.get("kind", "paired")
        for d in spec.get("diagnostics", []):
            diags.append({"shard": shard.name, "suite": spec["suite"], "name": d["name"], "dir": last / d["name"]})
        for m in spec.get("methods", []):
            mdir = last / m["name"]
            if not (mdir / "summary.json").exists():
                procs.append({"shard": shard.name, "suite": spec["suite"], "method": m["name"], "kind": kind,
                              "backend": m["backend"], "missing": True, "container_s": ss.get("container_s")})
                continue
            p = report.load_process(mdir)
            p.update({"shard": shard.name, "suite": spec["suite"], "method": m["name"], "backend": m["backend"], "kind": kind,
                      "container_s": ss.get("container_s"), "order": [x["name"] for x in spec["methods"]].index(m["name"])})
            p["analysis"] = report.analyze_process(p)
            procs.append(p)
    return procs, attempts, diags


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


PAIRS = {  # name: (baseline, treatment); VERDICT_CRITERIA.md (frozen, D-012)
    "pair_A_triton_over_flash_triton": ("triton", "flash_triton"),
    "pair_B_torch_over_flash": ("torch", "flash"),
    "ratio2_torch_over_flash_triton": ("torch", "flash_triton"),
    "secondary_torch_over_triton": ("torch", "triton"),  # Triton kernels alone; hardware-dependent
}


def _episode_rounds(procs, method) -> dict[str, list[list[float]]]:
    """suite -> list of episodes -> warm per-round latencies (sample_actions_ms)."""
    out: dict[str, list[list[float]]] = {}
    for p in procs:
        if p.get("missing") or p["method"] != method:
            continue
        g: dict = {}
        for r in p["requests"]:
            g.setdefault((r["task_id"], r["episode_idx"]), {}).setdefault(r["env_step"], []).append(r)
        eps = []
        for rounds in g.values():
            xs = [sum(x["sample_actions_ms"] for x in rs) for rs in rounds.values() if all(x["_warm"] for x in rs)]
            if xs:
                eps.append(xs)
        out.setdefault(p["suite"], []).extend(eps)
    return out


def pair_ratio(procs, base: str, treat: str, n_boot: int = 5000, seed: int = 0) -> dict | None:
    """Pooled per-round mean ratio base/treat; CI by resampling episodes within each suite."""
    import random

    b, t = _episode_rounds(procs, base), _episode_rounds(procs, treat)
    suites = sorted(set(b) & set(t))
    if not suites:
        return None

    def ratio(bs, ts):
        bx = [x for s in suites for ep in bs[s] for x in ep]
        tx = [x for s in suites for ep in ts[s] for x in ep]
        return (sum(bx) / len(bx)) / (sum(tx) / len(tx))

    rng = random.Random(seed)
    boots = []
    for _ in range(n_boot):
        bs = {s: [rng.choice(b[s]) for _ in b[s]] for s in suites}
        ts = {s: [rng.choice(t[s]) for _ in t[s]] for s in suites}
        boots.append(ratio(bs, ts))
    boots.sort()
    return {"ratio": round(ratio(b, t), 4), "ci95": [round(stats.percentile(boots, 2.5), 4), round(stats.percentile(boots, 97.5), 4)],
            "suites": suites, "episodes_base": sum(len(b[s]) for s in suites),
            "episodes_treat": sum(len(t[s]) for s in suites),
            "rounds_base": sum(len(ep) for s in suites for ep in b[s]),
            "rounds_treat": sum(len(ep) for s in suites for ep in t[s])}


STAGES = ("encoder_ms", "vlm_prefill_ms", "draft_ms", "action_verify_ms", "full_fallback_ms", "total_ms",
          "sample_actions_ms")


def stage_breakdown(procs) -> dict:
    """Warm mean per upstream stage timer, by method and route (where the time goes)."""
    out: dict = {}
    for p in procs:
        if p.get("missing"):
            continue
        for r in p["requests"]:
            if not r["_warm"]:
                continue
            d = out.setdefault(p["method"], {}).setdefault(r["route_type"], {"n": 0, **{k: 0.0 for k in STAGES}})
            d["n"] += 1
            for k in STAGES:
                d[k] += float(r.get(k) or 0.0)
    for routes in out.values():
        for d in routes.values():
            for k in STAGES:
                d[k] = round(d[k] / d["n"], 3)
    return out


def _warm_rounds(p) -> list[list[dict]]:
    g: dict = {}
    for r in p["requests"]:
        g.setdefault((r["task_id"], r["episode_idx"], r["env_step"]), []).append(r)
    return [rs for rs in g.values() if all(x["_warm"] for x in rs)]


def _pooled_per_action(procs, method) -> dict | None:
    rounds = [rs for p in procs if not p.get("missing") and p["method"] == method for rs in _warm_rounds(p)]
    return report.per_action(rounds)


def explainer_export(rep: dict, source: str = "") -> dict:
    """Compact numbers for the explainer: per-route costs, acceptance, per-action latency."""
    out = {"source": f"{source}; warm requests only; server-side sample_actions_ms; L40S",
           "methods": {}}
    for m, v in rep["pooled_warm_by_method"].items():
        out["methods"][m] = {
            "per_round_ms_mean": (v["per_round_ms"] or {}).get("mean"),
            "per_request_ms_mean": (v["per_request_ms"] or {}).get("mean"),
            "per_executed_action_ms": (v.get("per_executed_action_ms") or {}).get("ms_per_action"),
            "route_costs_ms": rep["stage_breakdown_warm_mean_ms"].get(m, {}),
        }
    for m, fs in (rep.get("flash_path_stats") or {}).items():
        out["methods"].setdefault(m, {})["flash_path_pooled"] = fs.get("pooled")
    for m, a in rep["acceptance"].items():
        hist: dict = {}
        for suite_acc in a["per_suite"].values():
            for L, n in ((suite_acc or {}).get("L_hist") or {}).items():
                hist[L] = hist.get(L, 0) + n
        out["methods"].setdefault(m, {})["acceptance"] = {
            "draft_backend": a["draft_backend"], "n_draft_requests": a["n_draft_requests"],
            "P_L_gt_0": a["accept_any"], "P_L_eq_12": a["accept_full_chunk"], "mean_L": a["mean_accepted_len"],
            "L_hist": dict(sorted(hist.items(), key=lambda kv: int(kv[0]))),
        }
    return out


def _s(xs):
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in stats.summarize(xs).items()} if xs else None


UPSTREAM_KEYS = ("success_rate_mean", "infer_latency_mean_ms", "effective_infer_latency_mean_ms",
                 "avg_latency_per_action_ms", "draft_ratio_action", "draft_infer_ratio", "accepted_ratio_pct")


def upstream_block(ok: list[dict]) -> dict:
    """Upstream analyzer metrics (reimplemented, analysis/upstream_metrics.py) at warmup 0 and 3
    episodes per task: per method per suite, mean over suites, and point-estimate pair ratios."""
    out: dict = {"by_method": {}, "pairs": {}}
    for p in ok:
        out["by_method"].setdefault(p["method"], {})[p["suite"]] = upstream_metrics.for_process(p)
    for m, suites in out["by_method"].items():
        def _mean_over(w, k):  # None when no suite has a value (e.g. warmup 3 with 3 trials per task)
            vals = [v[w][k] for v in suites.values() if v.get(w) and v[w].get(k) is not None]
            return sum(vals) / len(vals) if vals else None

        suites["mean_over_suites"] = {w: {k: _mean_over(w, k) for k in UPSTREAM_KEYS} for w in ("warmup_0", "warmup_3")}
    for name, (b, t) in PAIRS.items():
        mb, mt = out["by_method"].get(b, {}).get("mean_over_suites"), out["by_method"].get(t, {}).get("mean_over_suites")
        if mb and mt:
            out["pairs"][name] = {w: {k: (round(mb[w][k] / mt[w][k], 4) if mt[w][k] and mb[w][k] is not None else None)
                                      for k in ("infer_latency_mean_ms", "effective_infer_latency_mean_ms")}
                                  for w in ("warmup_0", "warmup_3")}
    return out


def build_block(procs: list[dict]) -> dict:
    ok = [p for p in procs if not p.get("missing")]
    methods = sorted({p["method"] for p in ok}, key=["torch", "triton", "flash", "flash_triton"].index)

    per_process = []
    for p in procs:
        row = {k: p.get(k) for k in ("shard", "kind", "suite", "method", "backend", "order", "missing")}
        if not p.get("missing"):
            a = p["analysis"]
            row.update({k: a[k] for k in ("server_startup_s", "first_request_ms", "warmup_cutoff_requests",
                                          "warmup_requests_ms_sum", "n_requests", "n_warm_requests",
                                          "slow_after_cutoff", "n_warm_rounds", "acceptance", "client_exit")})
            row["per_request_ms"], row["per_round_ms"] = a["per_request_ms"], a["per_round_ms"]
            row["per_executed_action_ms"] = a["per_executed_action_ms"]
            row["per_request_by_route"] = a["per_request_by_route"]
            row["episodes"] = a["episodes"]
            row["cache_new_files"] = (p["summary"].get("cache") or {}).get("new_files")
        per_process.append(row)

    pooled = {m: {"per_request_ms": _s(_pool(ok, m)), "per_round_ms": _s(_pool(ok, m, rounds=True)),
                  "per_executed_action_ms": _pooled_per_action(ok, m)} for m in methods}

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

    return {
        "per_process": per_process,
        "pooled_warm_by_method": pooled,
        "acceptance": acceptance,
        "draft_full_ratio": ratios,
        "cache_reuse": {"smoke_cold_reference": SMOKE_COLD, "processes": cache},
        "paired_round_ratio_indicative": paired,
        "pairs_pooled_indicative": {k: pair_ratio(ok, *v) for k, v in PAIRS.items()},
        "stage_breakdown_warm_mean_ms": stage_breakdown(ok),
        "flash_path_stats": flash_path_stats(ok),
        "upstream_analyzer": upstream_block(ok),
    }


def flash_path_stats(procs: list[dict]) -> dict:
    """FR two ways (issue #4) and Acc (Table 2) per suite + pooled, all requests and episodes.

    FR round-level  = draft requests / all requests   (= draft_rounds / infer_calls)
    FR action-level = actions executed from draft requests / all executed actions (trace)
    Acc             = mean accepted prefix L / 12 over draft requests; also over L > 0 only.
    """
    out: dict = {}
    for m in ("flash", "flash_triton"):
        agg: dict = {}
        for p in procs:
            if p.get("missing") or p["method"] != m:
                continue
            for key in (p["suite"], "pooled"):
                a = agg.setdefault(key, {"req": 0, "draft_req": 0, "act": 0, "draft_act": 0, "L_sum": 0,
                                         "L_pos_sum": 0, "L_pos_n": 0, "eps": 0})
                a["eps"] += p["analysis"]["episodes"]["n"]
                for r in p["requests"]:
                    a["req"] += 1
                    ex = r.get("_executed") or 0
                    a["act"] += ex
                    if r["route_type"] == "draft":
                        a["draft_req"] += 1
                        a["draft_act"] += ex
                        a["L_sum"] += r["accepted_prefix_len"]
                        if r["accepted_prefix_len"] > 0:
                            a["L_pos_sum"] += r["accepted_prefix_len"]
                            a["L_pos_n"] += 1
        if not agg:
            continue
        out[m] = {}
        for key, a in agg.items():
            def pct(x, y):
                return round(100 * x / y, 1) if y else None
            out[m][key] = {
                "FR_round_pct": pct(a["draft_req"], a["req"]), "FR_action_pct": pct(a["draft_act"], a["act"]),
                "Acc_all_draft_pct": pct(a["L_sum"], 12 * a["draft_req"]),
                "Acc_accepted_only_pct": pct(a["L_pos_sum"], 12 * a["L_pos_n"]),
                "n_requests": a["req"], "n_draft_requests": a["draft_req"], "n_executed_actions": a["act"],
                "n_episodes": a["eps"],
            }
    return out


def success_rates(procs: list[dict]) -> dict:
    """Per method per suite + pooled, Wilson 95% CI; pair differences with power (main shards)."""
    import math

    by: dict = {}
    for p in procs:
        if p.get("missing"):
            continue
        e = p["analysis"]["episodes"]
        d = by.setdefault(p["method"], {}).setdefault(p["suite"], {"k": 0, "n": 0})
        d["k"] += e["success"]
        d["n"] += e["n"]
    out: dict = {"by_method": {}, "pairs": {}}
    for m, suites in by.items():
        k, n = sum(v["k"] for v in suites.values()), sum(v["n"] for v in suites.values())
        out["by_method"][m] = {
            "pooled": {"k": k, "n": n, **_wilson(k, n)},
            "per_suite": {s: {**v, **_wilson(v["k"], v["n"])} for s, v in sorted(suites.items())},
        }
    for name, (base, treat) in PAIRS.items():
        b, t = out["by_method"].get(base), out["by_method"].get(treat)
        if not b or not t:
            continue
        kb, nb, kt, nt = b["pooled"]["k"], b["pooled"]["n"], t["pooled"]["k"], t["pooled"]["n"]
        pb, pt = kb / nb, kt / nt
        se = math.sqrt(pb * (1 - pb) / nb + pt * (1 - pt) / nt)
        drop = pb - pt
        se94 = math.sqrt(2 * 0.94 * 0.06 / min(nb, nt))
        out["pairs"][name] = {
            "baseline_sr": round(pb, 4), "flash_sr": round(pt, 4), "drop_pp": round(100 * drop, 2),
            "ci95_pp": [round(100 * (drop - 1.96 * se), 2), round(100 * (drop + 1.96 * se), 2)],
            "mde80_pp": round(100 * 2.80 * se, 2), "mde80_pp_at_p094": round(100 * 2.80 * se94, 2),
            "n_base": nb, "n_flash": nt,
        }
    return out


def _wilson(k: int, n: int) -> dict:
    if n == 0:
        return {"rate": None, "wilson95": None}
    w = stats.wilson_ci(k, n)
    return {"rate": round(k / n, 4), "wilson95": [round(w["lo"], 4), round(w["hi"], 4)]}


def _c1(lat: dict | None) -> str:
    if not lat:
        return "untested"
    lo, hi = lat["ci95"]
    return "not met" if hi < 1.5 else ("met" if lo >= 1.5 else "inconclusive")


def hackathon_view(lat_pairs: dict, sr: dict, sens_pairs: dict | None = None) -> dict:
    """Frozen criteria (D-012) applied per pair, mechanically; wording per 2026-12-10 rule.
    D-014: for pair A, if the frozen and per-task sensitivity views give different criterion (1)
    labels, pair A is "inconclusive" (both shown)."""
    out = {}
    for name, label in (("pair_A_triton_over_flash_triton", "A: FLASH+Triton vs Triton"),
                        ("pair_B_torch_over_flash", "B: FLASH-pi0 vs Torch-pi0")):
        lat, s = lat_pairs.get(name), (sr.get("pairs") or {}).get(name)
        c1 = c2 = "untested"
        if lat:
            lo, hi = lat["ci95"]
            c1 = "not met" if hi < 1.5 else ("met" if lo >= 1.5 else "inconclusive")
        if s:
            lo, hi = s["ci95_pp"]
            c2 = "not met" if (s["drop_pp"] > 2 and lo > 0) else ("met" if hi <= 2 else "inconclusive (underpowered)")
        status = ("not reproduced on the released code (L40S)" if "not met" in (c1, c2)
                  else "consistent with the claim" if (c1 == "met" and c2 == "met") else "inconclusive")
        c1_sens = _c1((sens_pairs or {}).get(name)) if sens_pairs else None
        if name.startswith("pair_A") and c1_sens is not None and c1_sens != c1:
            status = f"inconclusive (D-014: frozen (1) {c1}, per-task sensitivity (1) {c1_sens})"
        out[name] = {"pair": label, "criterion_1_latency": c1, "criterion_1_latency_sensitivity": c1_sens,
                     "criterion_2_success": c2, "status": status, "latency": lat, "success": s}
    return out


def summarize_diag(d: dict) -> dict:
    """Diagnostic 2: compiled verify profiling (latency-only)."""
    import statistics

    f = d["dir"] / "diag" / "diag_verify.json"
    out: dict = {"name": d["name"], "suite": d["suite"], "present": f.exists()}
    err = d["dir"] / "server.err"
    if err.exists():
        txt = err.read_text(errors="replace")
        pats = {"graph_break": r"[Gg]raph break", "recompile": r"[Rr]ecompiling", "cudagraph_skip": r"skipping cudagraphs",
                "cudagraph_record": r"[Rr]ecording cudagraph|cudagraph.*record"}
        out["server_err_counts"] = {k: len(re.findall(v, txt)) for k, v in pats.items()}
        lines = [ln.strip() for ln in txt.splitlines() if re.search("|".join(pats.values()), ln)]
        out["server_err_examples"] = list(dict.fromkeys(ln[:300] for ln in lines))[:12]
    if not f.exists():
        return out
    j = json.loads(f.read_text())
    out.update({"logs_enabled": j.get("logs_enabled"), "errors": j.get("errors"), "calls": j.get("calls"),
                "config": j.get("config")})
    for kind in ("verify", "full"):
        recs = j["records"].get(kind, [])
        timed = [r["wall_ms"] for r in recs if r.get("phase") == "timed" and "wall_ms" in r]
        prof = [r for r in recs if r.get("phase") == "profiled" and "cuda_kernels" in r]
        api: dict = {}
        for r in prof:
            for k2, v in (r.get("runtime_api_counts") or {}).items():
                api[k2] = api.get(k2, 0) + v
        regions: dict = {}
        for r in prof:
            for k2, v in (r.get("compiled_region_counts") or {}).items():
                regions[k2] = regions.get(k2, 0) + v
        out[kind] = {
            "timed_n": len(timed), "timed_wall_ms_mean": round(statistics.mean(timed), 3) if timed else None,
            "timed_wall_ms_p50": round(statistics.median(timed), 3) if timed else None,
            "profiled_n": len(prof),
            "kernels_per_call_mean": round(statistics.mean(r["cuda_kernels"] for r in prof), 1) if prof else None,
            "cuda_kernel_ms_per_call_mean": round(statistics.mean(r["cuda_kernel_ms"] for r in prof), 3) if prof else None,
            "wall_ms_under_profiler_mean": round(statistics.mean(r["wall_ms_under_profiler"] for r in prof), 3) if prof else None,
            "runtime_api_counts_per_call": {k2: round(v / len(prof), 2) for k2, v in api.items()} if prof else None,
            "compiled_region_counts_per_call": {k2: round(v / len(prof), 2) for k2, v in regions.items()} if prof else None,
            "top_by_self_cpu_example": prof[-1].get("top_by_self_cpu") if prof else None,
        }
    c = j.get("dynamo_counters") or {}
    out["dynamo"] = {"graph_break": c.get("graph_break"), "stats": c.get("stats"),
                     "inductor_cudagraph": {k: v for k, v in (c.get("inductor") or {}).items() if "cudagraph" in k},
                     "recompiles": {k: v for k, v in (c.get("stats") or {}).items() if "recompil" in k.lower()}}
    return out


def per_task_segments(procs: list[dict]) -> list[dict]:
    """SENSITIVITY ONLY (not the frozen metric): apply the warmup cut-off per (process, task),
    because the Triton backend pays a one-time setup on the first request(s) of each new task
    prompt (reduced run 20261210-1318). Frozen rule 5 cuts once per process."""
    out = []
    for p in procs:
        if p.get("missing"):
            continue
        tasks: dict = {}
        for r in p["requests"]:
            tasks.setdefault(r["task_id"], []).append(r)
        for reqs in tasks.values():
            q = {**p, "requests": [dict(r) for r in reqs]}
            report.analyze_process(q)
            out.append(q)
    return out


def sensitivity_per_task(procs: list[dict]) -> dict:
    seg = per_task_segments(procs)
    methods = sorted({p["method"] for p in seg}, key=["torch", "triton", "flash", "flash_triton"].index)
    return {
        "note": "SENSITIVITY, not the frozen metric (D-012 rule 5): warmup cut-off applied per (process, task).",
        "pairs": {k: pair_ratio(seg, *v) for k, v in PAIRS.items()},
        "pooled": {m: {"per_request_ms": _s(_pool(seg, m)), "per_round_ms": _s(_pool(seg, m, rounds=True)),
                       "per_executed_action_ms": _pooled_per_action(seg, m)} for m in methods},
    }


def build(logdir: Path) -> dict:
    procs, attempts, diags = discover(logdir)
    kinds = sorted({p["kind"] for p in procs}, key=["paired", "main"].index)
    if not kinds:  # diagnostic-only run (e.g. diag3): see analysis/diag3.py
        return {"definitions": report.__doc__, "attempts": attempts, "primary_block": None, "blocks": {},
                "diagnostics_only": [d["name"] for d in diags]}
    blocks = {k: build_block([p for p in procs if p["kind"] == k]) for k in kinds}
    primary = "paired" if "paired" in blocks else kinds[0]
    sr_source = "main" if "main" in blocks else primary
    sr = success_rates([p for p in procs if p["kind"] == sr_source])
    sr_paired = success_rates([p for p in procs if p["kind"] == "paired"]) if sr_source != "paired" else None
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
        "primary_block": primary,
        "blocks": blocks,
        "success_rates": {"source": sr_source, **sr},
        "success_rates_paired_separate": sr_paired,
        "sensitivity_per_task_warmup": (sens := {k: sensitivity_per_task([p for p in procs if p["kind"] == k]) for k in kinds}),
        "hackathon_per_pair": hackathon_view(blocks[primary]["pairs_pooled_indicative"], sr, sens[primary]["pairs"]),
        "diagnostics": [summarize_diag(d) for d in diags],
        "shards": shards,
        "est_usd_total_from_container_s": round(sum(v["est_usd"] or 0 for v in shards.values()), 3),
    }


def _fmt(x, nd=1):
    return "-" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def block_L_hist(acceptance: dict) -> dict:
    """L histogram of THIS block's draft requests (summed over its suites). Before 2026-12-11 the
    per-method-container table showed the same-GPU block's histogram (taken from explainer.json)."""
    hist: dict = {}
    for suite_acc in (acceptance.get("per_suite") or {}).values():
        for L, n in ((suite_acc or {}).get("L_hist") or {}).items():
            hist[L] = hist.get(L, 0) + n
    return dict(sorted(hist.items(), key=lambda kv: int(kv[0])))


def block_md(rep: dict, title: str, ex: dict) -> list[str]:
    L = [f"## {title}", "", "### Per server process", "",
         "| suite | method | order | startup s | 1st req ms | cut-off (req) | warmup ms | warm req | req mean | req p50 | req p90 | req p99 | rounds | round mean | round p50 | round p90 | round p99 | ms/action | slow after | eps ok |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rep["per_process"]:
        if r.get("missing"):
            L.append(f"| {r['suite']} | {r['method']} | - | MISSING | | | | | | | | | | | | | | | | |")
            continue
        q, d = r["per_request_ms"] or {}, r["per_round_ms"] or {}
        e = r["episodes"]
        L.append(f"| {r['suite']} | {r['method']} | {r['order']} | {_fmt(r['server_startup_s'])} | {_fmt(r['first_request_ms'])} | "
                 f"{r['warmup_cutoff_requests']} | {_fmt(r['warmup_requests_ms_sum'])} | {r['n_warm_requests']} | "
                 f"{_fmt(q.get('mean'), 2)} | {_fmt(q.get('p50'), 2)} | {_fmt(q.get('p90'), 2)} | {_fmt(q.get('p99'), 2)} | "
                 f"{r['n_warm_rounds']} | {_fmt(d.get('mean'), 2)} | {_fmt(d.get('p50'), 2)} | {_fmt(d.get('p90'), 2)} | "
                 f"{_fmt(d.get('p99'), 2)} | {_fmt((r['per_executed_action_ms'] or {}).get('ms_per_action'), 3)} | "
                 f"{r['slow_after_cutoff']} | {e['success']}/{e['n']} |")
    L += ["", "### Pooled warm latency by method (all suites)", "",
          "| method | req n | req mean | req p50 | req p90 | req p99 | round n | round mean | round p50 | round p90 | round p99 | ms / executed action (actions) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for m, v in rep["pooled_warm_by_method"].items():
        q, d = v["per_request_ms"] or {}, v["per_round_ms"] or {}
        L.append(f"| {m} | {q.get('n')} | {_fmt(q.get('mean'), 2)} | {_fmt(q.get('p50'), 2)} | {_fmt(q.get('p90'), 2)} | "
                 f"{_fmt(q.get('p99'), 2)} | {d.get('n')} | {_fmt(d.get('mean'), 2)} | {_fmt(d.get('p50'), 2)} | "
                 f"{_fmt(d.get('p90'), 2)} | {_fmt(d.get('p99'), 2)} | "
                 f"{_fmt((v.get('per_executed_action_ms') or {}).get('ms_per_action'), 3)} "
                 f"({(v.get('per_executed_action_ms') or {}).get('actions')}) |")
    L += ["", "### Acceptance (all draft requests)", "", "| method | draft | n | P(L>0) | P(L=12) | mean L | L histogram |",
          "|---|---|---|---|---|---|---|"]
    for m, a in rep["acceptance"].items():
        L.append(f"| {m} | {a['draft_backend']} | {a['n_draft_requests']} | {a['accept_any']} | {a['accept_full_chunk']} | "
                 f"{a['mean_accepted_len']} | {block_L_hist(a)} |")
    L += ["", "### Draft / full latency ratio (warm, pooled)", "",
          "| method | n draft | n full | ratio (sample_actions_ms) | 95% CI (request-level) | ratio (total_ms) | n >= 20 both |",
          "|---|---|---|---|---|---|---|"]
    for m, r in rep["draft_full_ratio"].items():
        L.append(f"| {m} | {r['n_num']} | {r['n_den']} | {r['ratio']} | {r.get('ci95_request_level')} | "
                 f"{r['total_ms']['ratio']} | {r['meets_min_n']} |")
    L += ["", "### Where the time goes: warm mean per upstream stage timer (ms)", "",
          "| method | route | n | encoder | prefill | draft | verify | full | total_ms | sample_actions_ms |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for m, routes in rep["stage_breakdown_warm_mean_ms"].items():
        for route, d in sorted(routes.items()):
            L.append(f"| {m} | {route} | {d['n']} | {d['encoder_ms']} | {d['vlm_prefill_ms']} | {d['draft_ms']} | "
                     f"{d['action_verify_ms']} | {d['full_fallback_ms']} | {d['total_ms']} | {d['sample_actions_ms']} |")
    L += ["", "### Compile cache reuse (vs smoke cold, libero_spatial, no cache)", "",
          "| suite | method | order | startup s | 1st req ms | warmup ms | warmup / smoke cold | new cache files |",
          "|---|---|---|---|---|---|---|---|"]
    for c in rep["cache_reuse"]["processes"]:
        L.append(f"| {c['suite']} | {c['method']} | {c['order_in_container']} | {_fmt(c['startup_s'])} | {_fmt(c['first_request_ms'])} | "
                 f"{_fmt(c['warmup_ms'])} | {c['warmup_vs_smoke_cold']} | {c['new_cache_files']} |")
    L += ["", "### Latency pairs, pooled per round", "",
          "| pair | ratio | 95% CI (episode bootstrap, stratified by suite) | episodes base/treat | rounds base/treat |",
          "|---|---|---|---|---|"]
    for k, v in rep["pairs_pooled_indicative"].items():
        if v:
            L.append(f"| {k} | {v['ratio']} | {v['ci95']} | {v['episodes_base']}/{v['episodes_treat']} | "
                     f"{v['rounds_base']}/{v['rounds_treat']} |")
    ua = rep.get("upstream_analyzer") or {}
    if ua.get("by_method"):
        L += ["", "### Upstream analyzer metrics (analyze_sweep.py @ da6cecc, reimplemented; successful episodes; warmup per task)", "",
              "| method | warmup eps/task | SR mean | infer_latency_mean_ms | effective_infer_latency_mean_ms | ms/action | FR action | FR round | Acc % |",
              "|---|---|---|---|---|---|---|---|---|"]
        for m, suites in ua["by_method"].items():
            for w in ("warmup_0", "warmup_3"):
                v = suites["mean_over_suites"][w]
                L.append(f"| {m} | {w[-1]} | {_fmt(v['success_rate_mean'], 4)} | {_fmt(v['infer_latency_mean_ms'], 2)} | "
                         f"{_fmt(v['effective_infer_latency_mean_ms'], 2)} | {_fmt(v['avg_latency_per_action_ms'], 3)} | "
                         f"{_fmt(v['draft_ratio_action'], 3)} | {_fmt(v['draft_infer_ratio'], 3)} | "
                         f"{_fmt(v.get('accepted_ratio_pct'), 1)} |")
        L += ["", "| pair | warmup eps/task | ratio of infer_latency_mean_ms | ratio of effective_infer_latency_mean_ms |", "|---|---|---|---|"]
        for k, v in ua["pairs"].items():
            for w in ("warmup_0", "warmup_3"):
                L.append(f"| {k} | {w[-1]} | {v[w]['infer_latency_mean_ms']} | {v[w]['effective_infer_latency_mean_ms']} |")
    L += ["", "### Per-suite per-round mean ratios", ""]
    for s, v in rep["paired_round_ratio_indicative"].items():
        L.append(f"- {s}: " + ", ".join(f"{k} = {x}" for k, x in v.items()))
    L.append("")
    return L


def to_md(rep: dict, logdir: Path) -> str:
    ex = rep.get("explainer", {}).get("methods", {})
    L = [f"# Run report: {logdir.name}", "",
         "Server-side `sample_actions_ms`, warm requests only (cut-off rule in report.json `definitions`).",
         "Not a verdict: VERDICT.md is written after the full run. Wording rule (2026-12-10): a pair",
         "with criterion (1) not met is \"not reproduced on the released code (L40S)\", not \"falsified\".", "",
         "## Frozen criteria (D-012) applied per pair", "",
         f"| pair | latency ratio ({rep['primary_block']}) | 95% CI | (1) latency | (1) per-task sensitivity | SR drop pp ({rep['success_rates']['source']}) | 95% CI pp | MDE80 pp | (2) success | status |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for v in rep["hackathon_per_pair"].values():
        lat, s = v["latency"] or {}, v["success"] or {}
        L.append(f"| {v['pair']} | {lat.get('ratio')} | {lat.get('ci95')} | {v['criterion_1_latency']} | "
                 f"{v.get('criterion_1_latency_sensitivity')} | "
                 f"{s.get('drop_pp')} | {s.get('ci95_pp')} | {s.get('mde80_pp')} | {v['criterion_2_success']} | {v['status']} |")
    sr = rep["success_rates"]
    L += ["", f"## Success rates (source: {sr['source']} shards; Wilson 95% CI)", "",
          "| method | pooled k/n | rate | Wilson 95% | per suite (rate) |", "|---|---|---|---|---|"]
    for m, v in sr["by_method"].items():
        ps = ", ".join(f"{s[7:]} {x['rate']}" for s, x in v["per_suite"].items())
        L.append(f"| {m} | {v['pooled']['k']}/{v['pooled']['n']} | {v['pooled']['rate']} | {v['pooled']['wilson95']} | {ps} |")
    L += ["", "| pair | baseline SR | FLASH SR | drop pp | 95% CI pp | MDE (80% power) pp | MDE at p=0.94 pp |",
          "|---|---|---|---|---|---|---|"]
    for k, v in sr["pairs"].items():
        L.append(f"| {k} | {v['baseline_sr']} | {v['flash_sr']} | {v['drop_pp']} | {v['ci95_pp']} | {v['mde80_pp']} | {v['mde80_pp_at_p094']} |")
    L += ["", "## Flash-path rate (FR) two ways and acceptance (Acc), vs paper Table 2 and upstream issue #4", "",
          "FR round = draft requests / all requests; FR action = actions executed from draft requests / all executed",
          "actions (issue #4: action-level matches Table 2). Acc = mean accepted L / 12 over draft requests (Table 2",
          "definition); Acc>0 = same over accepted (L > 0) drafts only. All requests and episodes. Percent.", "",
          "| method | suite | paper FR | issue #4 round | issue #4 action | block | ours FR round | ours FR action | paper Acc | ours Acc | ours Acc (L>0) | episodes | draft req |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in ("flash_triton", "flash"):
        for suite in (*SUITES, "pooled"):
            for kind, blk in rep["blocks"].items():
                v = (blk.get("flash_path_stats", {}).get(m) or {}).get(suite)
                if not v:
                    continue
                paper = PAPER_TABLE2[m]
                i4 = ISSUE4_FLASH_TRITON if m == "flash_triton" else {"round": {}, "action": {}}
                L.append(f"| {m} | {suite} | {paper['FR'].get(suite, '-')} | {i4['round'].get(suite, '-')} | "
                         f"{i4['action'].get(suite, '-')} | {kind} | {v['FR_round_pct']} | {v['FR_action_pct']} | "
                         f"{paper['Acc'].get(suite, '-')} | {v['Acc_all_draft_pct']} | {v['Acc_accepted_only_pct']} | "
                         f"{v['n_episodes']} | {v['n_draft_requests']} |")
    L += ["", "## SENSITIVITY (not the frozen metric): warmup cut-off per (process, task)", "",
          "| block | pair | ratio | 95% CI | rounds base/treat |", "|---|---|---|---|---|"]
    for kind, sens in rep.get("sensitivity_per_task_warmup", {}).items():
        for k, v in sens["pairs"].items():
            if v:
                L.append(f"| {kind} | {k} | {v['ratio']} | {v['ci95']} | {v['rounds_base']}/{v['rounds_treat']} |")
    L += ["", "| block | method | round mean | round p99 | req mean | req p99 | ms / executed action |", "|---|---|---|---|---|---|---|"]
    for kind, sens in rep.get("sensitivity_per_task_warmup", {}).items():
        for m, v in sens["pooled"].items():
            d, q = v["per_round_ms"] or {}, v["per_request_ms"] or {}
            L.append(f"| {kind} | {m} | {_fmt(d.get('mean'), 2)} | {_fmt(d.get('p99'), 2)} | {_fmt(q.get('mean'), 2)} | "
                     f"{_fmt(q.get('p99'), 2)} | {_fmt((v.get('per_executed_action_ms') or {}).get('ms_per_action'), 3)} |")
    L.append("")
    names = {"paired": "Same-GPU (paired) shards: primary", "main": "Per-method containers (main): secondary"}
    for kind, blk in rep["blocks"].items():
        L += block_md(blk, names.get(kind, kind), ex)
    for d in rep["diagnostics"]:
        L += [f"## Diagnostic: {d['name']} ({d['suite']}; latency-only, not a row)", "",
              "```json", json.dumps({k: v for k, v in d.items() if k not in ("verify", "full")}, indent=1, default=str)[:4000], "```", ""]
        for kind in ("verify", "full"):
            if d.get(kind):
                dd = {k: v for k, v in d[kind].items() if k != "top_by_self_cpu_example"}
                L += [f"**{kind}**: `{json.dumps(dd, default=str)}`", ""]
                if d[kind].get("top_by_self_cpu_example"):
                    L += ["```", d[kind]["top_by_self_cpu_example"], "```", ""]
    L += ["## Shards and cost", "", "| shard | container s | est $ | error |", "|---|---|---|---|"]
    for k, v in rep["shards"].items():
        L.append(f"| {k} | {_fmt(v['container_s'])} | {_fmt(v['est_usd'], 3)} | {v['error'] or ''} |")
    L += ["", f"Estimated from container time: ${rep['est_usd_total_from_container_s']}. "
          "Billing snapshots: billing_before.txt / billing_after.txt (billing can lag).", ""]
    return "\n".join(L)


def main(logdir: Path) -> None:
    logdir = Path(logdir)
    rep = build(logdir)
    if rep.get("primary_block") is None:
        (logdir / "report.json").write_text(json.dumps(rep, indent=2, default=str))
        print(f"[summarize_run] diagnostic-only run; see analysis/diag3.py")
        return
    rep["explainer"] = explainer_export(rep["blocks"][rep["primary_block"]], source=f"{rep['primary_block']} shards")
    (logdir / "report.json").write_text(json.dumps(rep, indent=2, default=str))
    (logdir / "report.md").write_text(to_md(rep, logdir))
    (logdir / "explainer.json").write_text(json.dumps(rep["explainer"], indent=2))
    print(f"[summarize_run] wrote {logdir / 'report.md'}")
    cfg = logdir / "config.json"
    if cfg.exists() and (logdir / "remote").exists():  # real run folder: publish to results/<mode>/<run>
        mode = json.loads(cfg.read_text())["mode"]
        dest = ROOT / "results" / mode / logdir.name
        dest.mkdir(parents=True, exist_ok=True)
        for f in ("report.json", "report.md", "explainer.json"):
            (dest / f).write_text((logdir / f).read_text())
        print(f"[summarize_run] copied to {dest.relative_to(ROOT)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
