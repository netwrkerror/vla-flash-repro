#!/usr/bin/env python3
"""Generate results.json (repo root, served at the Space root) from recorded artifacts only.

No result is typed by hand:
- paper values and the hackathon tolerances are parsed from the hackathon claim row
  (logs/20261209-1445-claim-row/stdout.txt, quoted verbatim in VERDICT_CRITERIA.md);
- measured values come from results/full/<FULL_RUN>/{report,explainer}.json;
- expected pilot ranges come from the fresh-clone pilot results/pilot/<PILOT_RUN>/report.json;
- entrypoint commands and runtimes come from logs/<run>/{command.txt,calls.json,report.json}.

Usage:
  python3 analysis/build_results_json.py           write results.json
  python3 analysis/build_results_json.py --check   exit 1 if results.json is not up to date
Stdlib only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results.json"
FULL_RUN = "20261210-1809-full"
PILOT_RUN = "20261211-0446-pilot"
REDUCED_RUN = "20261210-1318-reduced-2"
CLAIM_ROW = "logs/20261209-1445-claim-row/stdout.txt"
HARDWARE = "1x NVIDIA L40S (Modal)"
HEADLINE_CLAIM = "pair_A_latency_speedup"  # summarised in the flat top-level fields
METHODS = ("torch", "triton", "flash", "flash_triton")
PAIRS = {  # claim pair -> (report key, baseline method, FLASH method)
    "A": ("pair_A_triton_over_flash_triton", "triton", "flash_triton"),
    "B": ("pair_B_torch_over_flash", "torch", "flash"),
    "ratio2": ("ratio2_torch_over_flash_triton", "torch", "flash_triton"),
}
LABELS = {"torch": "Torch-pi0", "triton": "Triton-pi0", "flash": "FLASH-pi0", "flash_triton": "FLASH+Triton-pi0"}


def _load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _num(rx: str, text: str, group: int = 1) -> float:
    m = re.search(rx, text)
    if not m:
        raise ValueError(f"claim row: pattern not found: {rx}")
    return float(m.group(group))


def paper_values() -> dict:
    """Paper Table 1 values and hackathon tolerances, parsed from the claim row text."""
    row = _load(CLAIM_ROW)["rows"][0]["row"]
    c, f = row["claim"], row["falsification_criterion"]
    torch_ms = _num(r"over Torch-pi0 \(([\d.]+) ms\)", c)
    if torch_ms != _num(r"FLASH-pi0 cuts latency from ([\d.]+) to", c):
        raise ValueError("claim row: inconsistent Torch-pi0 latency")
    sr = re.search(r"is ([\d.]+)% vs\. ([\d.]+)% \(Triton\) and ([\d.]+)% \(Torch\)", c)
    return {
        "source": f"{CLAIM_ROW} (claim_source: {row['claim_source']})",
        "latency_ms": {"torch": torch_ms,
                       "triton": _num(r"from ([\d.]+) ms \(Triton-pi0\)", c),
                       "flash": _num(r"FLASH-pi0 cuts latency from [\d.]+ to ([\d.]+) ms", c),
                       "flash_triton": _num(r"to ([\d.]+) ms, a [\d.]+x speedup", c)},
        "stated_speedup": {"ratio2": _num(r"a ([\d.]+)x speedup over Torch-pi0", c),
                           "B": _num(r"to [\d.]+ ms \(([\d.]+)x\) at", c)},
        "success_pct": {"flash_triton": float(sr.group(1)), "triton": float(sr.group(2)), "torch": float(sr.group(3)),
                        "flash": _num(r"\(([\d.]+)x\) at ([\d.]+)% vs\.", c, 2)},
        "tolerance": {"latency_ratio": _num(r"clearly less than ~([\d.]+)x", f),
                      "success_drop_pp": _num(r"more than ~([\d.]+) points", f)},
        "falsification_criterion": f,
        "metric": row["metric"],
    }


def _reported_ratio(paper: dict, key: str, base: str, flash: str) -> dict:
    if key in paper["stated_speedup"]:
        return {"value": paper["stated_speedup"][key], "how": "stated in the claim"}
    ms = paper["latency_ms"]
    return {"value": round(ms[base] / ms[flash], 2), "how": f"{ms[base]} / {ms[flash]} ms (claim row)"}


def _pct(x):
    return None if x is None else round(100 * x, 2)


def claims(paper: dict, rep: dict, ex: dict) -> list[dict]:
    pb = rep["blocks"]["paired"]
    up_pairs, up_methods = pb["upstream_analyzer"]["pairs"], pb["upstream_analyzer"]["by_method"]
    frozen, sens = pb["pairs_pooled_indicative"], rep["sensitivity_per_task_warmup"]["paired"]["pairs"]
    hk, sr_pairs, sr_methods = rep["hackathon_per_pair"], rep["success_rates"]["pairs"], rep["success_rates"]["by_method"]
    tol = paper["tolerance"]
    out = []
    for name, (key, base, flash) in PAIRS.items():
        h = hk.get(key, {})
        fr, se = frozen[key], sens[key]
        latency = {
            "claim_id": f"latency_speedup_{name}" if name == "ratio2" else f"pair_{name}_latency_speedup",
            "claim": f"{LABELS[flash]} vs {LABELS[base]}: replanning-latency speedup ({LABELS[base]} / {LABELS[flash]})",
            "metric": "baseline / FLASH mean latency per replanning round (sum of requests for the same frame); "
                      "same-GPU paired shards, 4 suites, tasks 0 and 5 x 50 trials",
            "reported": _reported_ratio(paper, name, base, flash),
            "measured": {
                "upstream_analyzer": {
                    "value": up_pairs[key]["warmup_3"]["effective_infer_latency_mean_ms"],
                    "definition": "ratio of upstream analyze_sweep effective_infer_latency_mean_ms, 3 warmup "
                                  "episodes per task, successful episodes (paper-comparable view)"},
                "frozen_rule": {"value": fr["ratio"], "ci95": fr["ci95"],
                                "definition": "per replanning round, warm requests, warmup cut once per server "
                                              "process (VERDICT_CRITERIA.md rule 5); 95% CI by episode bootstrap "
                                              "within suite",
                                "n_episodes": [fr["episodes_base"], fr["episodes_treat"]],
                                "n_rounds": [fr["rounds_base"], fr["rounds_treat"]]},
                "per_task_sensitivity": {"value": se["ratio"], "ci95": se["ci95"],
                                         "definition": "as frozen_rule, warmup cut per (server process, task) "
                                                       "(D-014 sensitivity view)"},
            },
            "tolerance": ({"criterion": "hackathon (1)", "min_ratio": tol["latency_ratio"],
                           "rule": "refuted if 95% CI upper < min_ratio; met if 95% CI lower >= min_ratio; "
                                   "otherwise inconclusive (VERDICT_CRITERIA.md)"}
                          if name in ("A", "B") else
                          {"criterion": None, "note": "secondary ratio; no hackathon tolerance"}),
            "status": ({"frozen_rule": h["criterion_1_latency"], "per_task_sensitivity": h["criterion_1_latency_sensitivity"]}
                       if h else None),
        }
        out.append(latency)
        if name in ("A", "B"):
            s = sr_pairs[key]
            out.append({
                "claim_id": f"pair_{name}_success_drop",
                "claim": f"{LABELS[flash]} vs {LABELS[base]}: success-rate cost of FLASH",
                "metric": "baseline SR - FLASH SR, percentage points, pooled over 4 suites; per-method containers, "
                          "10 tasks x 50 trials per suite",
                "reported": {"value": round(paper["success_pct"][base] - paper["success_pct"][flash], 2),
                             "how": f"{paper['success_pct'][base]} - {paper['success_pct'][flash]} % (claim row)"},
                "measured": {"value": s["drop_pp"], "ci95": s["ci95_pp"], "n": [s["n_base"], s["n_flash"]],
                             "mde80_pp": s["mde80_pp"]},
                "tolerance": {"criterion": "hackathon (2)", "max_drop_pp": tol["success_drop_pp"],
                              "rule": "refuted if drop > max and 95% CI excludes 0; met if 95% CI upper <= max; "
                                      "otherwise inconclusive (VERDICT_CRITERIA.md)"},
                "status": h["criterion_2_success"],
            })
    for m in METHODS:
        p = sr_methods[m]["pooled"]
        out.append({
            "claim_id": f"success_rate_{m}",
            "claim": f"{LABELS[m]} average success rate over the four LIBERO suites",
            "metric": "success %, pooled 4 suites; per-method containers, 10 tasks x 50 trials per suite",
            "reported": {"value": paper["success_pct"][m], "how": "claim row"},
            "measured": {"value": _pct(p["rate"]), "ci95": [_pct(x) for x in p["wilson95"]], "n": p["n"],
                         "ci_method": "Wilson"},
            "tolerance": {"criterion": None, "note": "judged through the pair success-drop claims"},
            "status": None,
        })
    for m in METHODS:
        out.append({
            "claim_id": f"latency_ms_{m}",
            "claim": f"{LABELS[m]} average replanning latency (ms)",
            "metric": "ms per replanning round; absolute ms are hardware-specific (RTX 4090D vs L40S)",
            "reported": {"value": paper["latency_ms"][m], "how": "claim row (RTX 4090D)"},
            "measured": {
                "upstream_analyzer": {"value": up_methods[m]["mean_over_suites"]["warmup_3"]["effective_infer_latency_mean_ms"],
                                      "definition": "effective_infer_latency_mean_ms, 3 warmup episodes per task, "
                                                    "mean over suites, same-GPU shards"},
                "frozen_rule": {"value": ex["methods"][m]["per_round_ms_mean"],
                                "definition": "mean per replanning round, warm requests, same-GPU shards"},
            },
            "tolerance": {"criterion": None, "note": "not judged: different GPU; ratios are judged instead"},
            "status": None,
        })
    return out


def verdict(rep: dict) -> dict:
    """Overall hackathon label by the frozen rule (VERDICT_CRITERIA.md), with D-014 for pair A."""
    per_pair, labels = {}, []
    for name, (key, _, _) in list(PAIRS.items())[:2]:
        h = rep["hackathon_per_pair"][key]
        c1 = h["criterion_1_latency"] if h["criterion_1_latency"] == h["criterion_1_latency_sensitivity"] else "inconclusive"
        c2 = h["criterion_2_success"].split(" ")[0]
        labels += [c1, c2]
        per_pair[f"pair_{name}"] = h["status"]
    label = "falsified" if any(x.startswith("not") for x in labels) else ("verified" if all(x == "met" for x in labels) else "inconclusive")
    return {"label": label, "per_pair": per_pair, "rule": "VERDICT_CRITERIA.md (hackathon criterion, D-012, D-014)",
            "write_up": "VERDICT.md"}


def entrypoint() -> dict:
    out = {}
    for mode, run in (("pilot", PILOT_RUN), ("full", FULL_RUN)):
        cmd = (ROOT / "logs" / run / "command.txt").read_text().strip()
        out[mode] = "uv run run.py" + cmd.split("run.py", 1)[1]
        out[f"{mode}_recorded_in"] = f"logs/{run}/command.txt"
    return out


def runtime(run: str) -> dict:
    rep = _load(f"logs/{run}/report.json")
    shards = rep["shards"].values()
    calls = ROOT / "logs" / run / "calls.json"
    wall = None
    if calls.exists():
        c = json.loads(calls.read_text())
        wall = round((max(x["t1"] for x in c) - min(x["t0"] for x in c)) / 60, 1)
    out = {"run_id": run, "wall_min": wall}
    if wall is None:
        out["wall_min_note"] = "no calls.json recorded for this run"
    return out | {
            "max_container_wall_min": round(max(s["wall_s_local"] for s in shards) / 60, 1),
            "gpu_container_min": round(sum(s["container_s"] for s in shards) / 60, 1),
            "n_containers": len(rep["shards"]), "est_usd": rep["est_usd_total_from_container_s"]}


def pilot_ranges(rep: dict) -> dict:
    pb = rep["blocks"]["paired"]
    fr, up = pb["pairs_pooled_indicative"], pb["upstream_analyzer"]["pairs"]
    sr = rep["success_rates"]["by_method"]
    return {
        "source": f"results/pilot/{PILOT_RUN}/report.json (fresh-clone pilot)",
        "definition": "95% CIs from the fresh-clone pilot, as a guide for a pilot re-run (a re-run's own estimate "
                      "can fall outside them). Upstream-analyzer ratios are point values at warmup 0 (3 trials per "
                      "task leave nothing after a 3-episode warmup), so compile and per-task setup dominate them.",
        "n_episodes_per_method": sr["flash_triton"]["pooled"]["n"],
        "latency_ratio_frozen_rule": {f"pair_{n}" if n != "ratio2" else n: {"value": fr[k]["ratio"], "ci95": fr[k]["ci95"]}
                                      for n, (k, _, _) in PAIRS.items()},
        "latency_ratio_upstream_analyzer_warmup0": {f"pair_{n}" if n != "ratio2" else n:
                                                    up[k]["warmup_0"]["effective_infer_latency_mean_ms"]
                                                    for n, (k, _, _) in PAIRS.items()},
        "success_rate_pct": {m: {"value": _pct(sr[m]["pooled"]["rate"]), "ci95": [_pct(x) for x in sr[m]["pooled"]["wilson95"]]}
                             for m in METHODS},
        "runtime": runtime(PILOT_RUN),
    }


def build() -> dict:
    rep = _load(f"results/full/{FULL_RUN}/report.json")
    ex = _load(f"results/full/{FULL_RUN}/explainer.json")
    pilot = _load(f"results/pilot/{PILOT_RUN}/report.json")
    paper = paper_values()
    claim_list = claims(paper, rep, ex)
    head = next(c for c in claim_list if c["claim_id"] == HEADLINE_CLAIM)
    eps, runtimes, v = entrypoint(), {"pilot": runtime(PILOT_RUN), "reduced": runtime(REDUCED_RUN),
                                      "full": runtime(FULL_RUN)}, verdict(rep)
    return {
        # Flat summary of the headline claim (checker shape); details below.
        "claim_id": "2605.13778/table-1",
        "metric": "pair A latency speedup, FLASH+Triton vs Triton, upstream analyzer",
        "reported": head["reported"]["value"],
        "measured": round(head["measured"]["upstream_analyzer"]["value"], 2),
        "measured_frozen_rule": round(head["measured"]["frozen_rule"]["value"], 3),
        "verdict": v["label"],
        "tolerance": head["tolerance"],
        "entrypoint": eps["full"],
        "entrypoint_pilot": eps["pilot"],
        "hardware": HARDWARE,
        "runtime_min": round(runtimes["full"]["wall_min"]),
        "headline_claim": HEADLINE_CLAIM,
        "paper": {"title": "Realtime-VLA FLASH: Speculative Inference Framework for Diffusion-based VLAs",
                  "arxiv_id": "2605.13778", "claim_source": paper["source"], "hardware": "RTX 4090D"},
        "generated_by": "analysis/build_results_json.py",
        "sources": {"full": f"results/full/{FULL_RUN}/", "pilot": f"results/pilot/{PILOT_RUN}/", "claim_row": CLAIM_ROW},
        "entrypoints": eps,
        "runtime_min_by_mode": runtimes,
        "verdict_detail": v,
        "hackathon_criterion": {"metric": paper["metric"], "falsification_criterion": paper["falsification_criterion"],
                                "tolerance": paper["tolerance"]},
        "claims": claim_list,
        "expected_pilot": pilot_ranges(pilot),
    }


def render(d: dict) -> str:
    return json.dumps(d, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    text = render(build())
    if args.check:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("results.json is up to date" if ok else "results.json is stale; run analysis/build_results_json.py")
        return 0 if ok else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
