"""CPU self-test for harness/. Run from the repo root:

    uv run --no-project --managed-python --python 3.12 --with jsonschema \
        python -m unittest discover -s harness/tests -t . -v
"""

from __future__ import annotations

import json
import os
import random
import unittest
from pathlib import Path

from harness import env_info, stats, timer

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "results.schema.json"


class TestStats(unittest.TestCase):
    def test_percentiles_1_to_100(self):
        # numpy.percentile(np.arange(1, 101), [50, 90, 99]) == [50.5, 90.1, 99.01]
        s = stats.summarize(list(range(1, 101)))
        self.assertEqual(s["n"], 100)
        self.assertAlmostEqual(s["mean"], 50.5)
        self.assertAlmostEqual(s["p50"], 50.5)
        self.assertAlmostEqual(s["p90"], 90.1)
        self.assertAlmostEqual(s["p99"], 99.01)
        self.assertEqual((s["min"], s["max"]), (1.0, 100.0))
        # sample std of 1..100 = sqrt(100*101/12) = 29.0115...
        self.assertAlmostEqual(s["std"], 29.011491975882016)

    def test_matches_numpy_linear(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy not installed (optional cross-check)")
        rng = random.Random(3)
        for n in (1, 2, 7, 101, 1000):
            xs = [rng.expovariate(1 / 30) for _ in range(n)]
            s = stats.summarize(xs)
            want = np.percentile(np.array(xs), [50, 90, 99], method="linear")
            for got, w in zip((s["p50"], s["p90"], s["p99"]), want):
                self.assertAlmostEqual(got, float(w), places=9)

    def test_single_sample(self):
        s = stats.summarize([3.0])
        self.assertEqual((s["n"], s["std"], s["p50"], s["p99"]), (1, 0.0, 3.0, 3.0))

    def test_unsorted_input(self):
        self.assertAlmostEqual(stats.summarize([4, 1, 3, 2])["p50"], 2.5)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            stats.summarize([])

    def test_bootstrap_covers_known_ratio(self):
        rng = random.Random(1)
        base = [rng.gauss(40.0, 2.0) for _ in range(400)]
        treat = [rng.gauss(20.0, 1.5) for _ in range(400)]
        ci = stats.bootstrap_ratio_ci(base, treat, n_boot=2000, seed=0)
        self.assertLess(ci["lo"], 2.0)
        self.assertGreater(ci["hi"], 2.0)
        self.assertLess(ci["lo"], ci["ratio"])
        self.assertGreater(ci["hi"], ci["ratio"])
        self.assertLess(ci["hi"] - ci["lo"], 0.1)

    def test_bootstrap_deterministic_with_seed(self):
        a, b = [1.0, 2.0, 3.0, 4.0], [1.0, 1.5, 2.0]
        self.assertEqual(
            stats.bootstrap_ratio_ci(a, b, n_boot=500, seed=7),
            stats.bootstrap_ratio_ci(a, b, n_boot=500, seed=7),
        )

    def test_wilson_textbook(self):
        # Wilson 95% CI for 81/263, computed by hand from the closed form:
        # centre 0.31074, half-width 0.05546 -> (0.2553, 0.3662).
        ci = stats.wilson_ci(81, 263)
        self.assertAlmostEqual(ci["lo"], 0.2553, places=4)
        self.assertAlmostEqual(ci["hi"], 0.3662, places=4)

    def test_wilson_edges(self):
        self.assertEqual(stats.wilson_ci(0, 10)["lo"], 0.0)
        self.assertEqual(stats.wilson_ci(10, 10)["hi"], 1.0)
        with self.assertRaises(ValueError):
            stats.wilson_ci(11, 10)


class TestTimer(unittest.TestCase):
    def test_measure_counts_and_warmup(self):
        calls = []

        def work():
            calls.append(1)
            sum(i * i for i in range(20_000))

        r = timer.measure(work, warmup=3, iters=25)
        self.assertEqual(len(calls), 28)
        self.assertEqual(len(r["samples_ms"]), 25)
        self.assertEqual(r["summary"]["n"], 25)
        self.assertTrue(all(x > 0 for x in r["samples_ms"]))
        self.assertEqual(r["device"], "cpu")

    def test_stopwatch(self):
        with timer.Stopwatch() as sw:
            sum(range(10_000))
        self.assertIsNotNone(sw.ms)
        self.assertGreater(sw.ms, 0)

    def test_bad_args(self):
        with self.assertRaises(ValueError):
            timer.measure(lambda: None, warmup=0, iters=0)
        with self.assertRaises(ValueError):
            timer.measure(lambda: None, warmup=0, iters=1, device="mps")


class TestEnvInfo(unittest.TestCase):
    def test_collect_keys_and_redaction(self):
        info = env_info.collect(argv=[os.path.expanduser("~/x.py"), "--flag"])
        for key in ("timestamp_utc", "argv", "python", "os", "machine", "cpu", "gpus",
                    "cuda_driver_version", "packages", "git"):
            self.assertIn(key, info)
        self.assertEqual(info["argv"][0], "~/x.py")
        home = os.path.expanduser("~")
        self.assertNotIn(home, json.dumps(info))
        self.assertIn("torch", info["packages"])

    def test_redact_home_nested(self):
        out = env_info.redact_home({"a": ["/h/u/x", ("/h/u",)], "b": 3}, home="/h/u")
        self.assertEqual(out, {"a": ["~/x", ["~"]], "b": 3})


class TestSchema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import jsonschema
        except ImportError:  # pragma: no cover
            raise unittest.SkipTest("jsonschema not installed (test-only dependency)")
        cls.jsonschema = jsonschema
        cls.schema = json.loads(SCHEMA_PATH.read_text())
        jsonschema.Draft202012Validator.check_schema(cls.schema)

    def _validator(self):
        return self.jsonschema.Draft202012Validator(self.schema)

    def _example(self):
        samples = timer.measure(lambda: sum(range(5_000)), warmup=1, iters=10)["samples_ms"]
        sr = stats.wilson_ci(470, 500)
        return {
            "schema_version": "0.1.0",
            "run_id": "20261125-1200-example",
            "run_dir": "runs/20261125-1200-example",
            "status": "measured",
            "method": "flash-triton-pi0",
            "suite": "libero_spatial",
            "server_config": {"backend": "triton", "tau_radius": 0.15, "verify_k": 2},
            "success": {
                "n_tasks": 10, "n_trials_per_task": 50, "n_episodes": 500,
                "n_success": 470, "rate": sr["rate"], "seed": 7,
                "ci": {"lo": sr["lo"], "hi": sr["hi"], "confidence": 0.95, "method": "wilson"},
            },
            "latency": [{
                "metric": "sample_actions_ms", "unit": "ms", "scope": "per_request",
                "episodes": "success", "warmup_episodes": 0, "source": "server",
                "stats": stats.summarize(samples),
            }],
            "env": env_info.collect(),
            "command": "example",
        }

    def test_example_record_validates(self):
        errors = list(self._validator().iter_errors(self._example()))
        self.assertEqual(errors, [], [e.message for e in errors])

    def test_scope_is_required(self):
        rec = self._example()
        del rec["latency"][0]["scope"]
        self.assertFalse(self._validator().is_valid(rec))

    def test_untested_must_not_carry_numbers(self):
        rec = self._example()
        rec["status"] = "untested"
        self.assertFalse(self._validator().is_valid(rec))
        del rec["success"], rec["latency"]
        self.assertTrue(self._validator().is_valid(rec))


if __name__ == "__main__":
    unittest.main()
