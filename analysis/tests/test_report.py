"""Synthetic tests for analysis/report.py: warmup cut-off, round grouping, acceptance, ratio."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from analysis import report  # noqa: E402


def req(i, route, ms, step, L=12, ep=0):
    return {"infer_id": i, "route_type": route, "sample_actions_ms": ms, "total_ms": ms, "env_step": step,
            "accepted_prefix_len": L, "task_id": 0, "episode_idx": ep, "_ep_order": ep}


def compiled_like():
    # 3 compiles, warm draft, full-after-draft recompile, then warm traffic incl. a rejected round.
    rs = [req(0, "full", 662000, 10), req(1, "draft", 105000, 22), req(2, "draft", 8000, 34),
          req(3, "draft", 30, 46, L=0), req(4, "full", 8800, 46)]
    step = 58
    for i in range(5, 40):
        if i % 4 == 0:
            rs.append(req(i, "draft", 30, step, L=0))
            rs.append(req(i + 100, "full", 41, step))
        else:
            rs.append(req(i, "draft", 29 + (i % 3), step))
        step += 12
    return rs


class TestReport(unittest.TestCase):
    def test_cutoff_excludes_compiles_and_recompile(self):
        k, ref = report.warmup_cutoff(compiled_like())
        self.assertEqual(k, 5)
        self.assertEqual(ref, {"full": 41, "draft": 29})

    def test_rounds_group_by_env_step_and_acceptance(self):
        proc = {"requests": compiled_like(), "episodes": [], "summary": {}}
        out = report.analyze_process(proc)
        self.assertEqual(out["warmup_cutoff_requests"], 5)
        # Each rejected draft + its full fallback share an env_step: round = 30 + 41.
        self.assertEqual(out["per_round_ms"]["max"], 71)
        self.assertEqual(out["slow_after_cutoff"], 0)
        acc = out["acceptance"]
        self.assertEqual(acc["n_draft_requests"], sum(r["route_type"] == "draft" for r in compiled_like()))
        self.assertLess(acc["accept_any"], 1.0)

    def test_draft_full_ratio(self):
        proc = {"requests": compiled_like(), "episodes": [], "summary": {}}
        report.analyze_process(proc)  # sets _warm
        r = report.draft_full_ratio([proc])
        self.assertGreater(r["n_num"], 20)
        self.assertAlmostEqual(r["ratio"], 30 / 41, delta=0.03)

    def test_per_action_uses_executed_counts(self):
        # accepted draft (12 run), rejected draft (0) + full (12), final full cut to 6 by episode end
        rounds = [[{"sample_actions_ms": 8.0, "_executed": 12}],
                  [{"sample_actions_ms": 8.0, "_executed": 0}, {"sample_actions_ms": 32.0, "_executed": 12}],
                  [{"sample_actions_ms": 32.0, "_executed": 6}]]
        out = report.per_action(rounds)
        self.assertEqual(out["actions"], 30)
        self.assertAlmostEqual(out["ms_per_action"], 80.0 / 30, places=4)
        self.assertIsNone(report.per_action([[{"sample_actions_ms": 1.0, "_executed": None}]]))

    def test_all_warm_when_no_outliers(self):
        rs = [req(i, "full", 31.5, 10 + 12 * i) for i in range(15)]
        self.assertEqual(report.warmup_cutoff(rs)[0], 0)


if __name__ == "__main__":
    unittest.main()
