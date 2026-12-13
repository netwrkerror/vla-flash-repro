"""Tests for tools/pathnorm.py and tools/hygiene_scan.py on synthetic paths.

Fixtures use a synthetic home (/home/alice). Strings the hygiene scan itself flags (macOS user
paths, temp paths, emails) are assembled at runtime.
Run: python -m unittest discover -s tools/tests -t .
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import hygiene_scan  # noqa: E402
import pathnorm  # noqa: E402

USER = "alice"
HOME = f"/home/{USER}"
TMP = "/".join(["", "private", "tmp", "claude-" + "502"])
SYN_ROOT = f"{HOME}/projects/demo/repo"
SESSION = "0123abcd-0000-4000-8000-00000000beef"


class TestPathnormLogMode(unittest.TestCase):
    def norm(self, s: str) -> str:
        return pathnorm.normalize(s, SYN_ROOT, HOME, USER, mode="log")[0]

    def test_root_parent_home_scratch(self) -> None:
        self.assertEqual(self.norm(f"File \"{SYN_ROOT}/run.py\", line 3"), 'File "./run.py", line 3')
        self.assertEqual(self.norm(f"wrote ~/projects/demo/repo/logs/x"), "wrote ./logs/x")
        self.assertEqual(self.norm(f"{SYN_ROOT}-docs/a"), "<workspace>/repo-docs/a")
        self.assertEqual(self.norm(f"{HOME}/.local/share/uv/python/x.py"), "<workspace>/.local/share/uv/python/x.py")
        self.assertEqual(self.norm('"~/.cache/uv"'), '"<workspace>/.cache/uv"')
        self.assertEqual(self.norm(f"{TMP}/-home-{USER}-projects-demo-repo/{SESSION}/scratchpad/f/m.py"), "<scratch>/f/m.py")
        self.assertEqual(self.norm(f"{TMP}/-home-{USER}-projects-demo-repo/{SESSION}/tasks/b.output"), "<scratch>/tasks/b.output")

    def test_placeholder_home_and_truncated_paths(self) -> None:
        self.assertEqual(self.norm("<HOME>/projects/demo/other/x"), "<workspace>/other/x")
        self.assertEqual(self.norm('"cwd": "~/projects/dem..."'), '"cwd": "<workspace>..."')
        self.assertEqual(self.norm("~/projects/elsewhere/x"), "<workspace>/projects/elsewhere/x")  # home rule only

    def test_console_wrapped_path(self) -> None:
        s = f"{TMP}/-home-{USER}-projects-demo-repo/{SESSION}/scratchpad/fresh/m.py"
        wrapped = f"│   {s[:30]}\n│   {s[30:61]}\n│   {s[61:]}"
        self.assertEqual(self.norm(wrapped), "│   <scratch>/fresh/m.py")

    def test_unrelated_text_untouched(self) -> None:
        s = "x ~ y, a~/b, /opt/app/x.py, cd .. && ls, https://example.org/a"
        self.assertEqual(self.norm(s), s)


class TestHygieneScan(unittest.TestCase):
    def setUp(self) -> None:
        self.checks = hygiene_scan.build_checks(Path(SYN_ROOT), HOME, USER, ["Synthname"])

    def test_layout_terms(self) -> None:
        self.assertEqual(hygiene_scan.layout_terms(Path(SYN_ROOT), HOME), ["projects/demo", "demo"])

    def test_scan_text_hits_with_line_numbers(self) -> None:
        text = "\n".join([
            "clean line",                                 # 1
            f"path {HOME}/notes.txt",                     # 2  home path
            f"{TMP}/x",                                   # 3  temp path + scratch
            "written by synthname",                       # 4  extra value, case-insensitive
            "see projects/demo for details",                   # 5  layout term
            "bot <noreply@anthropic.com>",                # 6  allowed email
            "mail someone" + "@" + "example.org",         # 7  email
            "/" + "Users" + "/bob/x",                     # 8  absolute user path (built at runtime)
        ])
        hits = hygiene_scan.scan_text(text, self.checks)
        lines = {n for n, _ in hits}
        self.assertEqual(lines, {2, 3, 4, 5, 7, 8})
        self.assertIn((2, "home_path"), hits)
        self.assertIn((8, "abs_user_path"), hits)
        self.assertIn((3, "tmp_path"), hits)
        self.assertIn((4, "extra_0"), hits)
        self.assertIn((7, "email"), hits)

    def test_clean_text(self) -> None:
        self.assertEqual(hygiene_scan.scan_text("logs/x/stdout.txt ./run.py <workspace>/a <scratch>/b", self.checks), [])


class TestHygieneGit(unittest.TestCase):
    """Staged-diff and commit-message scans in a throwaway repository."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@users.noreply.github.com",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@users.noreply.github.com"}
        self.git = lambda *a: subprocess.run(["git", *a], cwd=self.repo, env=env, check=True, capture_output=True)
        self.git("init", "-q")
        self.git("config", "core.hooksPath", "/dev/null")
        (self.repo / "a.txt").write_text("one\ntwo\n")
        self.git("add", "a.txt")
        self.git("commit", "-q", "-m", "feat: add a")
        self.checks = hygiene_scan.build_checks(Path(SYN_ROOT), HOME, USER, [])

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_staged_added_lines_only(self) -> None:
        (self.repo / "a.txt").write_text(f"one\ntwo\nthree {HOME}/x\n")
        (self.repo / "b.txt").write_text("fine\nalso fine\n")
        self.git("add", "a.txt", "b.txt")
        hits = hygiene_scan.scan_staged(self.checks, cwd=self.repo)
        self.assertEqual({(p, n) for p, n, _ in hits}, {("a.txt", 3)})

    def test_staged_clean(self) -> None:
        (self.repo / "b.txt").write_text("nothing to see\n")
        self.git("add", "b.txt")
        self.assertEqual(hygiene_scan.scan_staged(self.checks, cwd=self.repo), [])

    def test_diff_range(self) -> None:
        (self.repo / "d.txt").write_text(f"ok\nsee projects/demo\n")
        self.git("add", "d.txt")
        self.git("commit", "-q", "-m", "feat: add d")
        hits = hygiene_scan.scan_diff(self.checks, ["HEAD~1..HEAD"], cwd=self.repo)
        self.assertEqual({(p, n) for p, n, _ in hits}, {("d.txt", 2)})

    def _merge_setup(self) -> str:
        """Branch `side` adds a flagged line; the default branch moves on cleanly. Returns the
        default branch name. Commits here bypass hooks (core.hooksPath is /dev/null)."""
        base = self.git("rev-parse", "--abbrev-ref", "HEAD").stdout.decode().strip()
        self.git("switch", "-q", "-c", "side")
        (self.repo / "s.txt").write_text(f"side\nold {HOME}/x\n")
        self.git("add", "s.txt")
        self.git("commit", "-q", "-m", "feat: add s")
        self.git("switch", "-q", base)
        (self.repo / "m.txt").write_text("main\n")
        self.git("add", "m.txt")
        self.git("commit", "-q", "-m", "feat: add m")
        return base

    def test_staged_during_merge_skips_merged_branch_content(self) -> None:
        self._merge_setup()
        self.git("merge", "-q", "--no-ff", "--no-commit", "side")
        self.assertTrue(hygiene_scan.merge_in_progress(cwd=self.repo))
        self.assertEqual(hygiene_scan.scan_staged(self.checks, cwd=self.repo), [])  # s.txt is on side
        (self.repo / "m.txt").write_text(f"main\nnew {HOME}/y\n")
        self.git("add", "m.txt")
        hits = hygiene_scan.scan_staged(self.checks, cwd=self.repo)
        self.assertEqual({(p, n) for p, n, _ in hits}, {("m.txt", 2)})

    def test_pre_commit_hook_on_merge(self) -> None:
        """End to end with the real pre-commit script (pointed at this repo's scanner, so checks
        come from the current environment; the hit used is an email): committing a merge passes
        when the only hit is already on the merged branch, and is blocked by a new hit."""
        self._merge_setup()
        email = "someone" + "@" + "example.org"
        self.git("switch", "-q", "side")
        (self.repo / "s2.txt").write_text(f"{email}\n")
        self.git("add", "s2.txt")
        self.git("commit", "-q", "-m", "feat: add s2")
        self.git("switch", "-q", "-")
        hooks = self.repo / ".hooks"
        hooks.mkdir()
        src = (ROOT / "tools" / "hooks" / "pre-commit").read_text()
        (hooks / "pre-commit").write_text(src.replace('"$(git rev-parse --show-toplevel)/tools/hygiene_scan.py"',
                                                      f'"{ROOT}/tools/hygiene_scan.py"'))
        (hooks / "pre-commit").chmod(0o755)
        self.git("config", "core.hooksPath", str(hooks))
        self.git("merge", "-q", "--no-ff", "--no-commit", "side")
        self.git("commit", "-q", "-m", "Merge branch 'side'")  # raises if the hook blocks
        self.git("reset", "-q", "--hard", "HEAD~1")
        self.git("merge", "-q", "--no-ff", "--no-commit", "side")
        (self.repo / "m.txt").write_text(f"main\n{email}\n")
        self.git("add", "m.txt")
        with self.assertRaises(subprocess.CalledProcessError) as cm:
            self.git("commit", "-q", "-m", "Merge branch 'side'")
        self.assertIn(b"m.txt:2: email", cm.exception.stdout + cm.exception.stderr)

    def test_messages(self) -> None:
        (self.repo / "c.txt").write_text("c\n")
        self.git("add", "c.txt")
        self.git("commit", "-q", "-m", f"chore: move {TMP}/x into the repo")
        hits = hygiene_scan.scan_messages("HEAD", self.checks, cwd=self.repo)
        self.assertTrue(hits)
        self.assertTrue(all(where.startswith("commit ") for where, _, _ in hits))
        self.assertEqual({n for _, n, _ in hits}, {1})


if __name__ == "__main__":
    unittest.main()
