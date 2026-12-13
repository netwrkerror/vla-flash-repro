#!/usr/bin/env python3
"""Warm full-request cost on the Triton-pi0 and FLASH+Triton-pi0 servers, with and without per-task setup.

Read-only over the client's per-episode infer.jsonl files in a run's same-GPU (paired) shards.
Warmup rule as in analysis/report.py: per server process, requests in send order, a request is
slow if sample_actions_ms > 2.0 x its route's minimum, and the cut-off k is the first index
whose next 10 requests contain no slow one. "Setup" requests are the first request and the
first draft request of each task (the per-task setup finding); the ones that fall after k are
removed in the second view.

Usage (from the reproduction repo, or with a relative path to it):
  python3 -I explainer/full_cost_gap.py <run>/remote/<run>/shards

Used for the FULL_* keys in results.js (run 20261210-1809-full).
"""

from __future__ import annotations

import glob
import json
import statistics
import sys

SLOW_FACTOR, WINDOW = 2.0, 10  # analysis/report.py


def load(pattern: str) -> list[dict]:
    reqs = []
    for path in glob.glob(pattern):
        with open(path) as fh:
            for line in fh:
                r = json.loads(line)
                r.pop("chunk_actions", None)
                reqs.append(r)
    reqs.sort(key=lambda r: r["client_send_timestamp_s"])
    return reqs


def cutoff(reqs: list[dict]) -> int:
    ref = {rt: min(r["sample_actions_ms"] for r in reqs if r["route_type"] == rt) for rt in {r["route_type"] for r in reqs}}
    slow = [r["sample_actions_ms"] > SLOW_FACTOR * ref[r["route_type"]] for r in reqs]
    for k in range(len(reqs) + 1):
        if not any(slow[k:k + WINDOW]):
            return k
    return len(reqs)


def summarize(shards: str, method: str) -> dict:
    full, full_wo, setup, staged = [], [], [], []
    for proc in sorted(glob.glob(f"{shards}/paired__*/attempt-*/{method}")):
        reqs = load(f"{proc}/client/{method}/episodes/*/infer.jsonl")
        k = cutoff(reqs)
        special: dict = {}
        for i, r in enumerate(reqs):
            special.setdefault(("any", r["task_id"]), i)
            if r["route_type"] == "draft":
                special.setdefault(("draft", r["task_id"]), i)
        special_idx = set(special.values())
        for i, r in enumerate(reqs):
            if i < k or r["route_type"] != "full":
                continue
            full.append(r["sample_actions_ms"])
            staged.append(r["total_ms"])
            (setup if i in special_idx else full_wo).append(r["sample_actions_ms"])
    return {
        "method": method,
        "n_full": len(full),
        "full_ms_mean": round(statistics.fmean(full), 2),
        "staged_total_ms_mean": round(statistics.fmean(staged), 2),
        "setup_full_requests": len(setup),
        "setup_full_s_sum": round(sum(setup) / 1000, 1),
        "full_ms_mean_without_setup": round(statistics.fmean(full_wo), 2),
    }


if __name__ == "__main__":
    for m in ("triton", "flash_triton"):
        print(json.dumps(summarize(sys.argv[1], m)))
