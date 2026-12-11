"""Tests for tools/scrub_trace.py on a synthetic trace (no real paths, users, or tokens).

Fake tokens are assembled at runtime so no token-shaped literal sits in the repo.
Run: python -m unittest discover -s tools/tests -t .
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import scrub_trace  # noqa: E402

USER = "synthuser"
HOME = f"/Users/{USER}"
HF = "hf" + "_" + "A1b2C3d4" * 5          # 40 chars after the prefix
GH = "gh" + "p_" + "Z9y8X7w6" * 5
AK = "ak" + "-" + "Q1w2E3r4T5y6U7i8"
AS = "as" + "-" + "P0o9I8u7Y6t5R4e3W2"
GENERIC = "s3cr3t" * 7                     # 42 chars, no prefix


# Some serializers escape "/" as "\\/"; this line is raw JSON text in that form.
ESCAPED_LINE = '{"escaped": "' + HOME.replace("/", "\\/") + '\\/file.txt"}'


def synthetic_jsonl() -> str:
    lines = [json.dumps(r) for r in synthetic_records()]
    lines.insert(4, ESCAPED_LINE)
    return "\n".join(lines) + "\n"


def synthetic_records() -> list[dict]:
    return [
        {"tool": "Bash", "command": f"cd {HOME}/workspace/repo && ls", "cwd": f"{HOME}/workspace/repo"},
        {"tool": "Read", "file_path": f"/private/tmp/claude-502/-Users-{USER}-workspace-repo/scratch/x.py"},
        {"env": {"HF_TOKEN": HF, "GITHUB_TOKEN": GH}, "modal": {"token_id": AK, "token_secret": AS}},
        {"config": {"api_key": GENERIC}, "cli": f"tool --token {GENERIC} --verbose"},
        # Benign strings that must survive unchanged.
        {"text": "use the defaults as-is", "cache_key": "data/triton/pi0_libero_spatial_cache/draft_triton.pkl",
         "key": "short", "sha": "da6ceccad603695a8a3d6fa14dd410c3", "word": f"{USER}name stays", "fn": "hf_hub_download"},
    ]


class TestScrubText(unittest.TestCase):
    def setUp(self) -> None:
        self.raw = synthetic_jsonl()
        self.out, self.counts, self.examples = scrub_trace.scrub_text(self.raw, HOME, USER)

    def test_secrets_and_identity_removed(self) -> None:
        for secret in (HF, GH, AK, AS, GENERIC, HOME):
            self.assertNotIn(secret, self.out)
        self.assertNotIn(f"-Users-{USER}-", self.out)
        self.assertNotIn(HOME.replace("/", "\\/"), self.out)

    def test_counts(self) -> None:
        self.assertEqual(self.counts["hf"], 1)
        self.assertEqual(self.counts["github"], 1)
        self.assertEqual(self.counts["modal_ak"], 1)
        self.assertEqual(self.counts["modal_as"], 1)
        self.assertEqual(self.counts["generic_secret"], 2)
        self.assertEqual(self.counts["home_path"], 3)  # two plain + one escaped
        self.assertEqual(self.counts["username"], 1)   # the -Users-<user>- path segment

    def test_output_is_valid_jsonl_with_expected_values(self) -> None:
        recs = [json.loads(line) for line in self.out.splitlines() if line.strip()]
        self.assertEqual(recs[0]["cwd"], "~/workspace/repo")
        self.assertIn("-Users-<user>-", recs[1]["file_path"])
        self.assertEqual(recs[2]["env"]["HF_TOKEN"], "<redacted:hf>")
        self.assertEqual(recs[3]["config"]["api_key"], "<redacted:generic_secret>")
        self.assertEqual(recs[3]["cli"], "tool --token <redacted:generic_secret> --verbose")
        self.assertEqual(recs[4]["escaped"], "~/file.txt")

    def test_benign_strings_untouched(self) -> None:
        recs = [json.loads(line) for line in self.out.splitlines() if line.strip()]
        self.assertEqual(recs[5], synthetic_records()[4])

    def test_examples_hide_originals(self) -> None:
        self.assertEqual(len(self.examples), 3)
        for ex in self.examples:
            for secret in (HF, GH, AK, AS, GENERIC, HOME, USER):
                self.assertNotIn(secret, ex)


class TestCli(unittest.TestCase):
    def _run(self, *args: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "HOME": HOME, "USER": USER, "LOGNAME": USER}
        return subprocess.run([sys.executable, str(ROOT / "tools" / "scrub_trace.py"), *args],
                              env=env, capture_output=True, text=True)

    def test_writes_copy_and_keeps_original(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "trace.jsonl"
            raw = synthetic_jsonl()
            src.write_text(raw)
            p = self._run(str(src))
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(src.read_text(), raw)
            dst = Path(d) / "trace.scrubbed.jsonl"
            self.assertNotIn(HF, dst.read_text())
            self.assertIn("hf ", p.stdout)
            self.assertIn("examples (scrubbed context):", p.stdout)
            for secret in (HF, GH, AK, AS, GENERIC, HOME):
                self.assertNotIn(secret, p.stdout + p.stderr)

    def test_json_document(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "trace.json"
            src.write_text(json.dumps({"records": synthetic_records()}, indent=2))
            p = self._run(str(src), "-o", str(Path(d) / "out.json"))
            self.assertEqual(p.returncode, 0, p.stderr)
            data = json.loads((Path(d) / "out.json").read_text())
            self.assertEqual(data["records"][0]["cwd"], "~/workspace/repo")

    def test_refuses_to_overwrite_input(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "trace.jsonl"
            src.write_text(json.dumps({"cwd": HOME}) + "\n")
            p = self._run(str(src), "-o", str(src))
            self.assertEqual(p.returncode, 2)
            self.assertEqual(src.read_text(), json.dumps({"cwd": HOME}) + "\n")


if __name__ == "__main__":
    unittest.main()
