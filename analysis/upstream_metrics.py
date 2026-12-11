"""Upstream analyzer metrics, reimplemented from scripts/spec/exp/analyze_sweep.py @ da6cecc.

Frozen rule 5 asks for upstream's own metrics at 0 and 3 warmup episodes. Upstream's
analyzer expects its sweep folder layout, so the formulas are reimplemented here, line by line:

- Warmup is per TASK: task records sorted by episode_idx, latency records = records[warmup:]
  (analyze_sweep.py:336-337). Latency metrics use successful episodes only (:338-339, :343).
- Task infer_latency_mean_ms = mean of per-episode infer_latency_mean_ms (:285-287); suite value
  = mean over tasks (`_mean` skips None, :20-24).
- effective_infer_latency_mean_ms = sum(infer_latency_sum_ms) / count of infer records with
  chunk_exec_len > 0, pooled over tasks (:192-213, :170-190).
- avg_latency_per_action_ms = sum(infer_latency_sum_ms) / sum(executed_action_count) (:294).
- success_rate_mean = mean over tasks of per-task success rate over all episodes (:340, :359).
- draft_ratio (FR) = ACTION-level: sum(route_ratio_by_action["draft"] * executed_action_count) /
  sum(executed_action_count) over successful episodes (:47-60, :426-430; task-level :312 prefers
  the action ratio). draft_infer_ratio = mean over tasks of draft_rounds / infer_calls over
  successful episodes (:263-264, task mean in the suite summary).
- Acc ("accepted_ratio_mean") = client per-episode accepted_action_len_mean (spec_client_libero.py
  :207-209, :320-323: sum of accepted_prefix_len over requests flagged include_in_draft_accept_metrics,
  which draft rounds set to 1 and full rounds to 0 (spec_serve_policy.py:480, :636), divided by
  draft rounds), averaged over successful episodes per task (:309-311), then tasks (:418), then
  suites (:738-740), and reported / max_exec_steps (12) x 100 (:105-112).
"""

from __future__ import annotations

import json
from pathlib import Path


def _mean(xs):
    xs = [float(x) for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _effective_chunks(rec: dict, log_dir: Path) -> int | None:
    path = log_dir / rec["infer_path"] if rec.get("infer_path") else None
    if path is None or not path.exists():
        return None
    n = 0
    for line in path.read_text().splitlines():
        if line.strip() and int(json.loads(line).get("chunk_exec_len", 0)) > 0:
            n += 1
    return n


def suite_metrics(episodes: list[dict], log_dir: Path, warmup: int) -> dict:
    tasks: dict[int, list[dict]] = {}
    for r in episodes:
        tasks.setdefault(int(r["task_id"]), []).append(r)
    t_lat, t_sr, t_dir, t_acc = [], [], [], []
    eff_sum, eff_n, act_sum, act_n = 0.0, 0, 0.0, 0
    ok_all = []
    for tid in sorted(tasks):
        recs = sorted(tasks[tid], key=lambda r: int(r.get("episode_idx", 0)))
        lat = [r for r in recs[max(0, warmup):] if r.get("success")]
        ok = [r for r in recs if r.get("success")]
        ok_all += ok
        t_sr.append(sum(bool(r.get("success")) for r in recs) / len(recs))
        t_lat.append(_mean([r.get("infer_latency_mean_ms") for r in lat]))
        t_acc.append(_mean([r.get("accepted_action_len_mean") for r in ok]))
        for r in lat:
            c = _effective_chunks(r, log_dir)
            if r.get("infer_latency_sum_ms") is not None and c and c > 0:
                eff_sum += float(r["infer_latency_sum_ms"])
                eff_n += c
            if r.get("infer_latency_sum_ms") is not None and int(r.get("executed_action_count") or 0) > 0:
                act_sum += float(r["infer_latency_sum_ms"])
                act_n += int(r["executed_action_count"])
        calls = sum(int(r.get("infer_calls") or 0) for r in ok)
        t_dir.append(sum(int(r.get("draft_rounds") or 0) for r in ok) / calls if calls else None)
    w = tot = 0.0
    for r in ok_all:
        n = int(r.get("executed_action_count") or 0)
        if n > 0:
            w += float((r.get("route_ratio_by_action") or {}).get("draft", 0.0)) * n
            tot += n
    return {
        "warmup_episodes_per_task": warmup,
        "success_rate_mean": _mean(t_sr),
        "infer_latency_mean_ms": _mean(t_lat),
        "effective_infer_latency_mean_ms": eff_sum / eff_n if eff_n else None,
        "avg_latency_per_action_ms": act_sum / act_n if act_n else None,
        "draft_ratio_action": w / tot if tot else None,
        "draft_infer_ratio": _mean(t_dir),
        "accepted_ratio_pct": (_mean(t_acc) / 12.0 * 100.0) if _mean(t_acc) is not None else None,
        "n_episodes": len(episodes), "n_tasks": len(tasks),
    }


def for_process(proc: dict) -> dict:
    """proc from analysis.report.load_process (needs 'episodes' and the client log dir)."""
    logs = sorted(Path(proc["dir"]).glob("client/*/episode_log.json"))
    if not logs:
        return {}
    return {f"warmup_{w}": suite_metrics(proc["episodes"], logs[0].parent, w) for w in (0, 3)}
