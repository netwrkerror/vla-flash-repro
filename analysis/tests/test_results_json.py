"""results.json is generated (not edited) and matches the run reports and the claim row."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analysis import build_results_json as b  # noqa: E402


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


class TestResultsJson(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = (ROOT / "results.json").read_text(encoding="utf-8")
        cls.d = json.loads(cls.text)
        cls.claims = {c["claim_id"]: c for c in cls.d["claims"]}
        cls.rep = load(f"results/full/{b.FULL_RUN}/report.json")
        cls.ex = load(f"results/full/{b.FULL_RUN}/explainer.json")
        cls.pilot = load(f"results/pilot/{b.PILOT_RUN}/report.json")

    def test_up_to_date(self) -> None:
        self.assertEqual(self.text, b.render(b.build()), "results.json differs from the generator's output")

    def test_required_fields(self) -> None:
        for k in ("entrypoints", "hardware", "runtime_min_by_mode", "verdict_detail", "claims", "expected_pilot"):
            self.assertIn(k, self.d)
        self.assertEqual(self.d["hardware"], "1x NVIDIA L40S (Modal)")
        self.assertEqual(set(self.d["runtime_min_by_mode"]), {"pilot", "reduced", "full"})
        for c in self.d["claims"]:
            for k in ("claim_id", "metric", "reported", "measured", "tolerance"):
                self.assertIn(k, c, c.get("claim_id"))

    def test_flat_headline_fields(self) -> None:
        d, head = self.d, self.claims[b.HEADLINE_CLAIM]
        self.assertEqual(d["claim_id"], "2605.13778/table-1")
        self.assertEqual(d["metric"], "pair A latency speedup, FLASH+Triton vs Triton, upstream analyzer")
        self.assertEqual(d["reported"], 2.08)
        self.assertEqual(d["reported"], head["reported"]["value"])
        self.assertEqual(d["measured"], 2.07)
        self.assertEqual(d["measured"], round(head["measured"]["upstream_analyzer"]["value"], 2))
        self.assertEqual(d["measured_frozen_rule"], 1.687)
        self.assertEqual(d["measured_frozen_rule"],
                         round(self.rep["hackathon_per_pair"]["pair_A_triton_over_flash_triton"]["latency"]["ratio"], 3))
        self.assertEqual(d["verdict"], "inconclusive")
        self.assertEqual(d["tolerance"], head["tolerance"])
        self.assertEqual(d["tolerance"]["min_ratio"], d["hackathon_criterion"]["tolerance"]["latency_ratio"])
        self.assertEqual(d["entrypoint"], d["entrypoints"]["full"])
        self.assertEqual(d["entrypoint_pilot"], d["entrypoints"]["pilot"])
        self.assertTrue(d["entrypoint"].startswith("uv run run.py --mode full"))
        self.assertTrue(d["entrypoint_pilot"].startswith("uv run run.py --mode pilot"))
        self.assertEqual(d["runtime_min"], 102)
        self.assertEqual(d["runtime_min"], round(d["runtime_min_by_mode"]["full"]["wall_min"]))

    def test_claims_list_unchanged_by_flat_fields(self) -> None:
        self.assertEqual([c["claim_id"] for c in self.d["claims"]][:2], ["pair_A_latency_speedup", "pair_A_success_drop"])
        self.assertEqual(len(self.d["claims"]), 13)

    def test_verdict_matches_write_up(self) -> None:
        self.assertEqual(self.d["verdict_detail"]["label"], "inconclusive")
        first = (ROOT / "VERDICT.md").read_text(encoding="utf-8")
        self.assertRegex(first, r"Label \(hackathon criterion\): inconclusive")

    def test_reported_values_are_in_claim_row(self) -> None:
        claim = load(b.CLAIM_ROW)["rows"][0]["row"]["claim"]
        nums = set(re.findall(r"\d+\.\d+", claim))
        for m in b.METHODS:
            self.assertIn(f"{self.claims[f'latency_ms_{m}']['reported']['value']:.1f}", nums)
            self.assertIn(f"{self.claims[f'success_rate_{m}']['reported']['value']:.1f}", nums)
        self.assertIn("3.04", nums)
        self.assertEqual(self.claims["pair_A_latency_speedup"]["reported"]["value"], 2.08)

    def test_measured_values_match_reports(self) -> None:
        pb = self.rep["blocks"]["paired"]
        for name, (key, base, flash) in b.PAIRS.items():
            cid = "latency_speedup_ratio2" if name == "ratio2" else f"pair_{name}_latency_speedup"
            m = self.claims[cid]["measured"]
            self.assertEqual(m["upstream_analyzer"]["value"],
                             pb["upstream_analyzer"]["pairs"][key]["warmup_3"]["effective_infer_latency_mean_ms"])
            self.assertEqual(m["frozen_rule"]["value"], pb["pairs_pooled_indicative"][key]["ratio"])
            self.assertEqual(m["frozen_rule"]["ci95"], pb["pairs_pooled_indicative"][key]["ci95"])
            self.assertEqual(m["per_task_sensitivity"]["value"],
                             self.rep["sensitivity_per_task_warmup"]["paired"]["pairs"][key]["ratio"])
            if name in ("A", "B"):
                self.assertEqual(m["frozen_rule"]["value"], self.rep["hackathon_per_pair"][key]["latency"]["ratio"])
                s = self.claims[f"pair_{name}_success_drop"]["measured"]
                self.assertEqual(s["value"], self.rep["success_rates"]["pairs"][key]["drop_pp"])
                self.assertEqual(s["ci95"], self.rep["success_rates"]["pairs"][key]["ci95_pp"])
        for m in b.METHODS:
            p = self.rep["success_rates"]["by_method"][m]["pooled"]
            self.assertAlmostEqual(self.claims[f"success_rate_{m}"]["measured"]["value"], 100 * p["rate"], places=6)
            self.assertEqual(self.claims[f"latency_ms_{m}"]["measured"]["frozen_rule"]["value"],
                             self.ex["methods"][m]["per_round_ms_mean"])

    def test_headline_numbers_match_readme(self) -> None:
        # README Table 1 quotes the upstream-analyzer speedups to 2 decimals.
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for cid in ("pair_A_latency_speedup", "pair_B_latency_speedup", "latency_speedup_ratio2"):
            v = self.claims[cid]["measured"]["upstream_analyzer"]["value"]
            self.assertIn(f"{v:.2f}", readme, cid)

    def test_expected_pilot_matches_pilot_report(self) -> None:
        e = self.d["expected_pilot"]
        pp = self.pilot["blocks"]["paired"]["pairs_pooled_indicative"]
        self.assertEqual(e["latency_ratio_frozen_rule"]["pair_A"]["ci95"], pp["pair_A_triton_over_flash_triton"]["ci95"])
        self.assertEqual(e["n_episodes_per_method"], self.pilot["success_rates"]["by_method"]["flash"]["pooled"]["n"])


if __name__ == "__main__":
    unittest.main()
