"""Finding: the Triton backend pays a one-time setup on each new task prompt.

For every server process of a run, take the first request of each task after the process's
first task (that one is process warmup: compile, CUDA graphs) and, for FLASH+Triton /
FLASH-pi0, the first draft request of each such task, and compare them
with the rest of that process's warm requests. Reports, per method and pooled:
  first-request-per-task sample_actions_ms (n, min, p50, mean, max, p99) and its total_ms
  (the staged timers; shows whether the cost sits outside them), first-draft-per-task,
  and the process's warm p99 with and without these requests.
Usage: uv run analysis/per_task_setup.py logs/<run>   ->  <run>/per_task_setup.{json,md}
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis import summarize_run as sr  # noqa: E402
from harness import stats  # noqa: E402


def _summ(xs):
    if not xs:
        return None
    s = stats.summarize(xs)
    return {k: round(v, 2) if isinstance(v, float) else v for k, v in s.items()}


def analyze(run: Path) -> dict:
    procs, _, _ = sr.discover(run)
    out: dict = {"run": run.name, "by_method": {}, "processes": []}
    agg: dict = {}
    for p in procs:
        if p.get("missing"):
            continue
        reqs = p["requests"]
        first_req, first_draft = {}, {}
        for i, r in enumerate(reqs):
            first_req.setdefault(r["task_id"], i)
            if r["route_type"] == "draft":
                first_draft.setdefault(r["task_id"], i)
        k = p["analysis"]["warmup_cutoff_requests"]
        special = set(first_req.values()) | set(first_draft.values())
        warm = [r["sample_actions_ms"] for i, r in enumerate(reqs) if i >= k]
        warm_wo = [r["sample_actions_ms"] for i, r in enumerate(reqs) if i >= k and i not in special]
        task0 = reqs[0]["task_id"] if reqs else None  # process warmup task: excluded
        fr = [reqs[i] for t, i in first_req.items() if t != task0]
        fd = [reqs[i] for t, i in first_draft.items() if t != task0]
        row = {
            "shard": p["shard"], "kind": p["kind"], "suite": p["suite"], "method": p["method"], "backend": p["backend"],
            "tasks": len(first_req), "tasks_after_first": len(fr),
            "first_request_per_task_ms": _summ([r["sample_actions_ms"] for r in fr]),
            "first_request_per_task_total_ms": _summ([r["total_ms"] for r in fr]),
            "first_draft_per_task_ms": _summ([r["sample_actions_ms"] for r in fd]),
            "warm_p99_ms": round(stats.percentile(sorted(warm), 99), 2) if warm else None,
            "warm_p99_without_first_per_task_ms": round(stats.percentile(sorted(warm_wo), 99), 2) if warm_wo else None,
        }
        out["processes"].append(row)
        a = agg.setdefault(p["method"], {"fr": [], "fr_total": [], "fd": [], "backend": p["backend"]})
        a["fr"] += [r["sample_actions_ms"] for r in fr]
        a["fr_total"] += [r["total_ms"] for r in fr]
        a["fd"] += [r["sample_actions_ms"] for r in fd]
    for m, a in agg.items():
        out["by_method"][m] = {"backend": a["backend"], "first_request_per_task_ms": _summ(a["fr"]),
                               "first_request_per_task_total_ms": _summ(a["fr_total"]),
                               "first_draft_per_task_ms": _summ(a["fd"])}
    return out


def to_md(rep: dict) -> str:
    L = [f"# Finding: Triton per-task setup cost ({rep['run']})", "",
         "First request of each new task after the first task of each server process (the first task is",
         "process warmup), all processes; server-side `sample_actions_ms`. `total_ms` is upstream's staged",
         "timer for the same requests: when it stays ~normal, the cost sits outside the staged stages.", "",
         "| method | backend | n | min | p50 | mean | p99 | max | total_ms p50 | first draft/task p50 | first draft/task max |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m, v in rep["by_method"].items():
        f, t, d = v["first_request_per_task_ms"] or {}, v["first_request_per_task_total_ms"] or {}, v["first_draft_per_task_ms"] or {}
        L.append(f"| {m} | {v['backend']} | {f.get('n')} | {f.get('min')} | {f.get('p50')} | {f.get('mean')} | {f.get('p99')} | "
                 f"{f.get('max')} | {t.get('p50')} | {d.get('p50', '-')} | {d.get('max', '-')} |")
    L += ["", "Per process: warm p99 with and without the first request / first draft of each task.", "",
          "| kind | suite | method | tasks | warm p99 ms | warm p99 without first-per-task ms |", "|---|---|---|---|---|---|"]
    for r in rep["processes"]:
        L.append(f"| {r['kind']} | {r['suite']} | {r['method']} | {r['tasks']} | {r['warm_p99_ms']} | "
                 f"{r['warm_p99_without_first_per_task_ms']} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    run = Path(sys.argv[1])
    rep = analyze(run)
    (run / "per_task_setup.json").write_text(json.dumps(rep, indent=2))
    (run / "per_task_setup.md").write_text(to_md(rep))
    dest = ROOT / "results" / json.loads((run / "config.json").read_text())["mode"] / run.name
    dest.mkdir(parents=True, exist_ok=True)
    for f in ("per_task_setup.json", "per_task_setup.md"):
        (dest / f).write_text((run / f).read_text())
    print(to_md(rep).split("\n\nPer process")[0])
