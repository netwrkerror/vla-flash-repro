"""Tests for tools/scrub_trace.py on a synthetic trace (no real paths, users, or tokens).

Fixtures use a synthetic home (/home/alice). Fake tokens and temp paths are assembled at runtime
so no token- or temp-path literal sits in the repo (the pre-commit hygiene scan would flag it).
Run: python -m unittest discover -s tools/tests -t .
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import scrub_trace  # noqa: E402

USER = "alice"
HOME = f"/home/{USER}"
TMP = "/".join(["", "private", "tmp", "claude-" + "502"])
SESSION = "0123abcd-0000-4000-8000-00000000beef"
SYN_ROOT = f"{HOME}/projects/demo/repo"  # synthetic repo; its parent is the <workspace>
HEX64 = "ab12" * 16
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
        {"tool": "Read", "file_path": f"{TMP}/-home-{USER}-projects-demo-repo/{SESSION}/scratchpad/x.py"},
        {"env": {"HF_TOKEN": HF, "GITHUB_TOKEN": GH}, "modal": {"token_id": AK, "token_secret": AS}},
        {"config": {"api_key": GENERIC}, "cli": f"tool --token {GENERIC} --verbose"},
        # Benign strings that must survive unchanged.
        {"text": "use the defaults as-is", "cache_key": "data/triton/pi0_libero_spatial_cache/draft_triton.pkl",
         "key": "short", "sha": "da6ceccad603695a8a3d6fa14dd410c3", "word": f"{USER}name stays", "fn": "hf_hub_download",
         "tokenizer_model": HEX64},
    ]


class TestScrubText(unittest.TestCase):
    def setUp(self) -> None:
        self.raw = synthetic_jsonl()
        self.out, self.counts, self.examples = scrub_trace.scrub_text(self.raw, HOME, USER, root=SYN_ROOT)

    def test_secrets_and_identity_removed(self) -> None:
        for secret in (HF, GH, AK, AS, GENERIC, HOME):
            self.assertNotIn(secret, self.out)
        self.assertNotIn(f"-home-{USER}-", self.out)
        self.assertNotIn(HOME.replace("/", "\\/"), self.out)

    def test_counts(self) -> None:
        self.assertEqual(self.counts["hf"], 1)
        self.assertEqual(self.counts["github"], 1)
        self.assertEqual(self.counts["modal_ak"], 1)
        self.assertEqual(self.counts["modal_as"], 1)
        self.assertEqual(self.counts["generic_secret"], 2)
        self.assertEqual(self.counts["home_path"], 3)  # two plain + one escaped
        self.assertEqual(self.counts["path_scratch"], 1)
        self.assertEqual(self.counts["username"], 0)   # the -home-<user>- segment went with <scratch>

    def test_output_is_valid_jsonl_with_expected_values(self) -> None:
        recs = [json.loads(line) for line in self.out.splitlines() if line.strip()]
        self.assertEqual(recs[0]["cwd"], "~/workspace/repo")
        self.assertEqual(recs[1]["file_path"], "<scratch>/x.py")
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

    def test_record_options_via_cli(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src, rx = Path(d) / "trace.jsonl", Path(d) / "rx.txt"
            src.write_text(session_jsonl())
            rx.write_text("# comment\n(?s)## Private\\n.*?(?=\\n## |\\Z)\n")
            p = self._run(str(src), "-o", str(Path(d) / "out.jsonl"), "--max-records", "5", "--redact-output", "3",
                          "--redact-regex", str(rx), "--mask-claude-ids", "--mask-connectors")
            self.assertEqual(p.returncode, 0, p.stderr)
            out = (Path(d) / "out.jsonl").read_text()
            for leak in (SECRET_OUTPUT, ACCOUNT, "req_" + "A1" * 8, "Gmail", "private line"):
                self.assertNotIn(leak, out)
            self.assertIn("records_dropped", p.stdout)

    def test_redact_output_must_point_at_a_tool_result(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "trace.jsonl"
            src.write_text(session_jsonl())
            p = self._run(str(src), "--redact-output", "1")
            self.assertEqual(p.returncode, 2)


# Synthetic Claude Code-style session: owner record, a tool call, its result (+ a request
# copy of it), an attachment listing connectors, an API request, and one later record.
ACCOUNT = "0000aaaa-1111-2222-3333-444455556666"
SECRET_OUTPUT = "sibling-project-a\nsibling-project-b"
REQ = "req_" + "A1" * 8


def session_records() -> list[dict]:
    result = {"type": "tool_result", "tool_use_id": "toolu_1", "content": SECRET_OUTPUT}
    return [
        {"type": "session-owner", "accountUuid": ACCOUNT, "organizationUuid": ACCOUNT[::-1]},
        {"type": "assistant", "requestId": REQ, "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "toolu_1", "name": "Bash", "input": {"command": "ls .."}}]}},
        {"type": "user", "message": {"role": "user", "content": [result]},
         "toolUseResult": {"stdout": SECRET_OUTPUT}},
        {"type": "api-request-blob", "message": {"role": "user", "content": [dict(result)]}},
        {"type": "attachment", "attachment": {"text": "need sign-in: claude.ai Gmail\nclaude.ai Google Drive",
                                              "notes": "# Notes\n## Private\nprivate line\n## Public\nkept"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "later"}]}},
    ]


def session_jsonl() -> str:
    return "\n".join(json.dumps(r) for r in session_records()) + "\n"


class TestRecordRedactions(unittest.TestCase):
    def setUp(self) -> None:
        rx = [re.compile(r"(?s)## Private\n.*?(?=\n## |\Z)")]
        self.out, self.counts = scrub_trace.redact_records(
            session_jsonl(), max_records=5, output_recs={3}, regexes=rx, mask_ids=True, mask_connectors=True)
        self.recs = [json.loads(l) for l in self.out.splitlines()]

    def test_truncation(self) -> None:
        self.assertEqual(len(self.recs), 5)
        self.assertEqual(self.counts["records_dropped"], 1)

    def test_output_and_its_copies_redacted_call_kept(self) -> None:
        self.assertNotIn("sibling-project", self.out)
        self.assertEqual(self.recs[2]["message"]["content"][0]["content"], scrub_trace.OUTPUT_PLACEHOLDER)
        self.assertEqual(self.recs[2]["toolUseResult"], scrub_trace.OUTPUT_PLACEHOLDER)
        self.assertEqual(self.recs[3]["message"]["content"][0]["content"], scrub_trace.OUTPUT_PLACEHOLDER)
        self.assertEqual(self.recs[1]["message"]["content"][0]["input"]["command"], "ls ..")
        self.assertEqual(self.counts["tool_outputs_redacted"], 2)

    def test_ids_connectors_and_regex(self) -> None:
        for leak in (ACCOUNT, ACCOUNT[::-1], REQ, "Gmail", "Google Drive", "private line"):
            self.assertNotIn(leak, self.out)
        self.assertEqual(self.recs[0]["accountUuid"], scrub_trace.CLAUDE_ID)
        self.assertIn("## Public\nkept", self.recs[4]["attachment"]["notes"])
        self.assertEqual(self.counts["connector"], 2)
        self.assertEqual(self.counts["author_regex"], 1)

    def test_bad_record_numbers_rejected(self) -> None:
        with self.assertRaises(ValueError):
            scrub_trace.redact_records(session_jsonl(), output_recs={99})
        with self.assertRaises(ValueError):
            scrub_trace.redact_records(session_jsonl(), output_recs={1})  # no tool result there


class TestWorkspacePaths(unittest.TestCase):
    def test_parent_folder_and_scratch_become_tokens(self) -> None:
        rec = {"a": f"{SYN_ROOT}/run.py", "b": f"cd {HOME}/projects/demo && ls", "c": f"~/projects/demo/other/x",
               "d": f"$HOME/projects/demo/repo-docs", "e": f"-home-{USER}-projects-demo-repo", "f": f"{TMP}/landing.html",
               "g": f"{TMP}/s/123456/scratchpad/shots/a.png", "h": f"{HOME}/.cache/uv"}
        out, counts, _ = scrub_trace.scrub_text(json.dumps(rec), HOME, USER, root=SYN_ROOT)
        got = json.loads(out)
        self.assertEqual(got["a"], "<workspace>/repo/run.py")
        self.assertEqual(got["b"], "cd <workspace> && ls")
        self.assertEqual(got["c"], "<workspace>/other/x")
        self.assertEqual(got["d"], "<workspace>/repo-docs")
        self.assertEqual(got["e"], "<workspace>-repo")
        self.assertEqual(got["f"], "<scratch>/landing.html")
        self.assertEqual(got["g"], "<scratch>/shots/a.png")
        self.assertEqual(got["h"], "~/.cache/uv")  # outside the workspace: home rule applies
        self.assertNotIn("projects/demo", out)


if __name__ == "__main__":
    unittest.main()


# --- emails, extra identifiers, embedded images (added 2026-12-11) -------------------------

EMAIL = "jane.doe" + "@" + "example.com"
NOREPLY = "12345+someone" + "@" + "users.noreply.github.com"
ANTHROPIC = "noreply" + "@" + "anthropic.com"
EXTRA = "synth-" + "handle42"
B64 = "iVBORw0KGgo" + "A" * 200


class TestEmailsExtrasImages(unittest.TestCase):
    def test_email_masked_noreply_and_anthropic_kept(self) -> None:
        text = json.dumps({"ctx": f"user email is {EMAIL}", "author": NOREPLY, "co": ANTHROPIC})
        out, counts, _ = scrub_trace.scrub_text(text, HOME, USER)
        self.assertNotIn(EMAIL, out)
        self.assertIn(NOREPLY, out)
        self.assertIn(ANTHROPIC, out)
        self.assertEqual(counts["email"], 1)
        self.assertEqual(json.loads(out)["ctx"], "user email is <redacted:email>")

    def test_extra_identifiers_case_insensitive(self) -> None:
        text = json.dumps({"a": f"User: {EXTRA}", "b": EXTRA.upper(), "c": "handle42 alone"})
        out, counts, _ = scrub_trace.scrub_text(text, HOME, USER, extra=[EXTRA, "handle42"])
        self.assertNotIn(EXTRA, out)
        self.assertNotIn(EXTRA.upper(), out)
        self.assertNotIn("handle42", out.lower())
        self.assertEqual(counts["extra_0"], 2)

    def test_strip_images_keeps_valid_jsonl(self) -> None:
        recs = [
            {"message": {"content": [{"type": "text", "text": "see page"},
                                     {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": B64}}]}},
            {"message": {"content": [{"type": "document", "source": {"type": "base64", "data": B64}}]}},
            {"note": "data:image/png;base64," + B64},
            {"plain": "no images here"},
        ]
        text = "\n".join(json.dumps(r) for r in recs) + "\n"
        out, n = scrub_trace.strip_images(text)
        self.assertEqual(n, 3)
        self.assertNotIn(B64, out)
        parsed = [json.loads(line) for line in out.splitlines() if line.strip()]
        self.assertEqual(parsed[0]["message"]["content"][1], {"type": "text", "text": scrub_trace.IMAGE_PLACEHOLDER})
        self.assertEqual(parsed[3], recs[3])

    def test_cli_strip_images_and_extra_env(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "t.jsonl"
            src.write_text(json.dumps({"x": f"{EXTRA} {EMAIL}", "img": {"type": "image", "source": {"type": "base64", "data": B64}}}) + "\n")
            env = {**os.environ, "HOME": HOME, "USER": USER, "LOGNAME": USER, "SCRUB_EXTRA": EXTRA}
            p = subprocess.run([sys.executable, str(ROOT / "tools" / "scrub_trace.py"), str(src), "--strip-images"],
                               env=env, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            out = (Path(d) / "t.scrubbed.jsonl").read_text()
            for secret in (EXTRA, EMAIL, B64):
                self.assertNotIn(secret, out)
                self.assertNotIn(secret, p.stdout)
            self.assertIn("images_stripped", p.stdout)


class TestEmailFalsePositives(unittest.TestCase):
    def test_decorators_in_escaped_code_untouched(self) -> None:
        code = "x = 1\n@dataclasses.dataclass(frozen=True)\nclass A:\n    pass\n@app.function(cpu=8)\ndef f(): ...\n"
        text = json.dumps({"tool_input": code, "who": f"mail {EMAIL}"})
        out, counts, _ = scrub_trace.scrub_text(text, HOME, USER)
        self.assertEqual(json.loads(out)["tool_input"], code)  # still valid JSON, code unchanged
        self.assertEqual(counts["email"], 1)
        self.assertNotIn(EMAIL, out)

    def test_email_after_escaped_newline_masked(self) -> None:
        text = json.dumps({"msg": f"line one\n{EMAIL}\nline three"})
        out, counts, _ = scrub_trace.scrub_text(text, HOME, USER)
        self.assertEqual(counts["email"], 1)
        self.assertEqual(json.loads(out)["msg"], "line one\n<redacted:email>\nline three")


class TestBinaryBlobs(unittest.TestCase):
    def test_tool_use_result_base64_and_long_blobs(self) -> None:
        rec = {"toolUseResult": {"type": "image", "file": {"base64": B64, "type": "image/jpeg"}},
               "other": "JVBERi0xLjcK" + "Q" * 3000, "short": "abc123", "prose": "word " * 600}
        out, n = scrub_trace.strip_images(json.dumps(rec))
        obj = json.loads(out)
        self.assertEqual(n, 2)
        self.assertEqual(obj["toolUseResult"]["file"]["base64"], scrub_trace.BLOB_PLACEHOLDER)
        self.assertEqual(obj["other"], scrub_trace.BLOB_PLACEHOLDER)
        self.assertEqual(obj["short"], "abc123")
        self.assertEqual(obj["prose"], rec["prose"])  # long text with spaces between words is kept
