#!/usr/bin/env python3
"""Share of replanning rounds forced onto the full route, from a run's same-GPU (paired) shards.

Read-only over the client's per-episode infer.jsonl files. A round is all requests with the same
(task, episode, env_step). Its kind comes from its first request:

  forced_start     first round of an episode (no KV cache yet)
  forced_periodic  full, and the suite's refresh period N (main_exp.json) was reached
  forced_other     any other full-first round (gripper / phase fallback)
  draft_accepted   draft with accepted prefix L > 0
  draft_rejected   draft with L = 0, followed by a full request on the same env_step

Usage (from the reproduction repo, or with a relative path to it):
  python3 -I explainer/forced_share.py <run>/remote/<run>/shards [flash_triton|flash]

Used for the step-5 model inputs FORCED_*/ROUNDS_N_* in results.js (run 20261210-1809-full).
"""

from __future__ import annotations

import collections
import glob
import json
import sys

N_REFRESH = {"libero_spatial": 0, "libero_object": 0, "libero_goal": 4, "libero_10": 2}  # main_exp.json


def count(shards: str, method: str) -> dict:
    c: collections.Counter = collections.Counter()
    anomalies: collections.Counter = collections.Counter()
    for suite, n in N_REFRESH.items():
        pattern = f"{shards}/paired__{suite}/attempt-*/{method}/client/{method}/episodes/*/infer.jsonl"
        for path in sorted(glob.glob(pattern)):
            rounds: dict[int, list[dict]] = {}
            with open(path) as fh:
                for line in fh:
                    r = json.loads(line)
                    rounds.setdefault(r["env_step"], []).append(r)
            since_full = 0
            c["episodes"] += 1
            for i, (_, reqs) in enumerate(sorted(rounds.items())):
                if reqs[0]["route_type"] == "full":
                    kind = "forced_start" if i == 0 else "forced_periodic" if n and since_full >= n else "forced_other"
                    since_full = 0
                    anomalies["full_round_multi_request"] += len(reqs) != 1
                elif reqs[0]["accepted_prefix_len"] > 0:
                    kind = "draft_accepted"
                    since_full += 1
                    anomalies["accepted_multi_request"] += len(reqs) != 1
                else:
                    kind = "draft_rejected"
                    since_full = 0
                    anomalies["rejected_not_draft_then_full"] += not (len(reqs) == 2 and reqs[1]["route_type"] == "full")
                c[kind] += 1
                c["rounds"] += 1
    forced = c["forced_start"] + c["forced_periodic"] + c["forced_other"]
    drafted = c["draft_accepted"] + c["draft_rejected"]
    return {
        "method": method, "episodes": c["episodes"], "rounds": c["rounds"], "forced": forced,
        "forced_start": c["forced_start"], "forced_periodic": c["forced_periodic"], "forced_other": c["forced_other"],
        "f_forced": round(forced / c["rounds"], 4) if c["rounds"] else None,
        "draft_accepted": c["draft_accepted"], "draft_rejected": c["draft_rejected"],
        "p_accept": round(c["draft_accepted"] / drafted, 4) if drafted else None,
        "anomalies": {k: v for k, v in anomalies.items() if v},
    }


if __name__ == "__main__":
    shards = sys.argv[1]
    for m in sys.argv[2:] or ["flash_triton", "flash"]:
        print(json.dumps(count(shards, m)))
