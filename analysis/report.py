"""Per-server-process analysis of upstream client outputs (infer.jsonl + episode_log.json).

A "process" is one server launch serving one method on one suite (one LIBERO client run).
Inputs per process directory (as written by modal_app.run_shard / smoke_gpu):
  summary.json                      runner record (startup, cache stats, exit codes)
  client/<name>/episode_log.json    upstream episode records (+ patch 0002 timing)
  client/<name>/episodes/*/infer.jsonl

Definitions (also written into every report):
  latency            server-side `sample_actions_ms` (upstream's metric); `total_ms` secondary.
  request order      episodes in client order, then infer_id.
  warmup cut-off k   per process, in requests. For each route (full/draft), ref = the
                     route's minimum latency in the process (robust when compile outliers
                     outnumber warm requests, as in smoke 20261209-0126 compiled: 2 of 3 full
                     requests were compiles). A request is slow if latency > SLOW_FACTOR x ref.
                     k = smallest index such that the next WINDOW requests (or all remaining)
                     contain no slow request. Requests [0, k) are warmup and excluded from
                     latency (D-010). Slow requests after k are counted, not excluded.
  replanning round   requests sharing (task_id, episode_idx, env_step): a rejected draft
                     (L=0) and its full fallback land on the same env_step (frame_idx differs).
                     Round latency = sum. A round is warm only if all its requests are >= k.
  acceptance         over ALL draft requests (a policy property, not a latency): share with
                     accepted_prefix_len > 0, share with L = 12, mean L, histogram of L.
  executed actions   counted from the client's trace.jsonl (actions actually stepped, per
                     infer_id): min(12, L) after a draft round, 0 after a rejection, and a
                     final chunk cut short when the episode ends. `chunk_exec_len` is the plan.
  per-action latency warm rounds only: sum of round latency / sum of actions executed in them.
"""

from __future__ import annotations

import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness import stats  # noqa: E402

SLOW_FACTOR = 2.0
WINDOW = 10
CHUNK = 12


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def load_process(pdir: Path) -> dict:
    """Load one process directory into ordered requests + episodes."""
    summary = json.loads((pdir / "summary.json").read_text()) if (pdir / "summary.json").exists() else {}
    logs = sorted(pdir.glob("client/*/episode_log.json"))
    episodes = json.loads(logs[0].read_text()) if logs else []
    reqs: list[dict] = []
    for ep_order, ep in enumerate(episodes):
        infer_path = logs[0].parent / ep["infer_path"]
        trace_path = logs[0].parent / ep["trace_path"]
        executed: dict[int, int] = {}
        if trace_path.exists():
            for t in _load_jsonl(trace_path):
                if t.get("executed_action") is not None:
                    executed[t["infer_id"]] = executed.get(t["infer_id"], 0) + 1
        for r in sorted(_load_jsonl(infer_path), key=lambda r: r["infer_id"]):
            r["_ep_order"] = ep_order
            r["_executed"] = executed.get(r["infer_id"], 0) if trace_path.exists() else None
            reqs.append(r)
    return {"dir": pdir, "summary": summary, "episodes": episodes, "requests": reqs}


def warmup_cutoff(reqs: list[dict], key: str = "sample_actions_ms") -> tuple[int, dict]:
    n = len(reqs)
    if n == 0:
        return 0, {}
    ref = {}
    for route in {r["route_type"] for r in reqs}:
        ref[route] = min(r[key] for r in reqs if r["route_type"] == route and r.get(key) is not None)
    slow = [r.get(key) is None or r[key] > SLOW_FACTOR * ref[r["route_type"]] for r in reqs]
    for k in range(n + 1):
        if not any(slow[k:k + WINDOW]):
            return k, ref
    return n, ref


def _summ(xs: list[float]) -> dict | None:
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in stats.summarize(xs).items()} if xs else None


def analyze_process(proc: dict) -> dict:
    reqs = proc["requests"]
    k, ref = warmup_cutoff(reqs)
    for i, r in enumerate(reqs):
        r["_warm"] = i >= k
    warm = [r for r in reqs if r["_warm"]]
    slow_after = sum(1 for r in warm if r["sample_actions_ms"] > SLOW_FACTOR * ref[r["route_type"]])

    rounds: dict[tuple, list[dict]] = {}
    for r in reqs:
        rounds.setdefault((r["task_id"], r["episode_idx"], r["env_step"]), []).append(r)
    warm_rounds = [rs for rs in rounds.values() if all(x["_warm"] for x in rs)]

    by_route = {}
    for route in sorted({r["route_type"] for r in reqs}):
        xs = [r["sample_actions_ms"] for r in warm if r["route_type"] == route]
        tot = [r["total_ms"] for r in warm if r["route_type"] == route and r.get("total_ms") is not None]
        by_route[route] = {"sample_actions_ms": _summ(xs), "total_ms": _summ(tot)}

    drafts = [r for r in reqs if r["route_type"] == "draft"]
    acceptance = None
    if drafts:
        acceptance = {
            "n_draft_requests": len(drafts),
            "accept_any": round(sum(r["accepted_prefix_len"] > 0 for r in drafts) / len(drafts), 4),
            "accept_full_chunk": round(sum(r["accepted_prefix_len"] >= CHUNK for r in drafts) / len(drafts), 4),
            "mean_accepted_len": round(sum(r["accepted_prefix_len"] for r in drafts) / len(drafts), 3),
            "L_hist": {str(L): sum(r["accepted_prefix_len"] == L for r in drafts)
                       for L in sorted({r["accepted_prefix_len"] for r in drafts})},
        }

    eps = proc["episodes"]
    warm_eps = {r["_ep_order"] for r in reqs} - {r["_ep_order"] for r in reqs if not r["_warm"]}
    wall = [e["episode_wall_s"] for e in eps if e.get("episode_wall_s") is not None]
    wall_warm = [e["episode_wall_s"] for i, e in enumerate(eps) if i in warm_eps and e.get("episode_wall_s") is not None]

    s = proc["summary"]
    return {
        "n_requests": len(reqs),
        "warmup_cutoff_requests": k,
        "warmup_ref_ms": {kk: round(v, 3) for kk, v in ref.items()},
        "warmup_requests_ms_sum": round(sum(r["sample_actions_ms"] for r in reqs[:k]), 1),
        "first_request_ms": reqs[0]["sample_actions_ms"] if reqs else None,
        "n_warm_requests": len(warm),
        "slow_after_cutoff": slow_after,
        "per_request_ms": _summ([r["sample_actions_ms"] for r in warm]),
        "per_request_by_route": by_route,
        "per_round_ms": _summ([sum(x["sample_actions_ms"] for x in rs) for rs in warm_rounds]),
        "n_warm_rounds": len(warm_rounds),
        "per_executed_action_ms": per_action(warm_rounds),
        "acceptance": acceptance,
        "episodes": {
            "n": len(eps),
            "success": sum(bool(e.get("success")) for e in eps),
            "env_steps": [e.get("env_steps_taken") for e in eps],
            "episode_wall_s_all": _summ(wall),
            "episode_wall_s_warm": _summ(wall_warm),
        },
        "server_startup_s": s.get("server_startup_s"),
        "cache": s.get("cache"),
        "client_exit": (s.get("client") or {}).get("exit"),
    }


def per_action(rounds: list[list[dict]]) -> dict | None:
    """Sum of round latency / sum of actions executed in those rounds (trace-based)."""
    if not rounds or any(r.get("_executed") is None for rs in rounds for r in rs):
        return None
    lat = sum(r["sample_actions_ms"] for rs in rounds for r in rs)
    acts = sum(r["_executed"] for rs in rounds for r in rs)
    return {"ms_per_action": round(lat / acts, 4) if acts else None, "actions": acts, "rounds": len(rounds),
            "latency_ms_sum": round(lat, 2)}


def ratio_of_means(num: list[float], den: list[float]) -> dict:
    out = {"n_num": len(num), "n_den": len(den), "ratio": None}
    if num and den:
        out["ratio"] = round((sum(num) / len(num)) / (sum(den) / len(den)), 4)
        ci = stats.bootstrap_ratio_ci(num, den, n_boot=5000, seed=0)  # request-level, indicative only
        out["ci95_request_level"] = [round(ci["lo"], 4), round(ci["hi"], 4)]
    return out


def draft_full_ratio(procs: list[dict], key: str = "sample_actions_ms") -> dict:
    """Pooled warm draft mean / warm full mean over the given processes."""
    d = [r[key] for p in procs for r in p["requests"] if r.get("_warm") and r["route_type"] == "draft"]
    f = [r[key] for p in procs for r in p["requests"] if r.get("_warm") and r["route_type"] == "full"]
    return ratio_of_means(d, f)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        proc = load_process(Path(arg))
        print(arg)
        print(json.dumps(analyze_process(proc), indent=2))
