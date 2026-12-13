#!/usr/bin/env python3
"""Publishing-hygiene scan (CLAUDE.md, "Publishing hygiene").

Checks: scrub_trace.py's patterns (tokens, emails, home path, username, SCRUB_EXTRA values,
workspace/scratch paths), absolute user and temp paths, and the folder-layout terms around this
repository (each pair of adjacent folder names above it, and its parent folder's name), all
built at runtime from the repo location, $HOME, $USER and $SCRUB_EXTRA.

Prints file:line and the check name, never the matched value. Exit 1 on any hit.

Usage:
  tools/hygiene_scan.py --staged              staged diff, added lines (pre-commit hook;
                                              while committing a merge, vs MERGE_HEAD)
  tools/hygiene_scan.py --diff A..B           added lines between two revisions
  tools/hygiene_scan.py --message-file FILE   a commit message (commit-msg hook)
  tools/hygiene_scan.py --tree                all tracked files in the working tree
  tools/hygiene_scan.py --messages REV        messages of every commit reachable from REV
"""

from __future__ import annotations

import argparse
import bisect
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pathnorm  # noqa: E402
import scrub_trace  # noqa: E402

Check = tuple[str, re.Pattern[str], object]  # (name, regex, replacement or None)


def layout_terms(root: Path, home: str | None) -> list[str]:
    work = Path(os.path.abspath(root)).parent
    rel = os.path.relpath(work, home) if home and str(work).startswith(home.rstrip("/") + "/") else str(work).lstrip("/")
    parts = [p for p in rel.split("/") if p and p != "."]
    terms = ["/".join(parts[i:i + 2]) for i in range(len(parts) - 1)]
    if parts:
        terms.append(parts[-1])
    return list(dict.fromkeys(terms))


def build_checks(root: Path | None = None, home: str | None = None, user: str | None = None,
                 extra: list[str] | None = None) -> list[Check]:
    root = Path(root or pathnorm.REPO_ROOT)
    home = home if home is not None else os.environ.get("HOME")
    user = user if user is not None else os.environ.get("USER")
    if extra is None:
        extra = [v.strip() for v in os.environ.get("SCRUB_EXTRA", "").split(",") if v.strip()]
    checks: list[Check] = [(n, rx, repl) for n, rx, repl in scrub_trace._build_patterns(home, user, extra, root)]
    checks.append(("abs_user_path", re.compile(re.escape("/" + "Users" + "/")), None))
    checks.append(("tmp_path", re.compile(re.escape("/" + "private" + "/tmp")), None))
    for i, term in enumerate(layout_terms(root, home)):
        checks.append((f"layout_{i}", re.compile(re.escape(term), re.I), None))
    return checks


def _is_hit(m: re.Match[str], repl) -> bool:
    if callable(repl):  # e.g. emails: noreply addresses map to themselves and are allowed
        return repl(m) != m.group(0)
    return True


def scan_text(text: str, checks: list[Check], first_line: int = 1) -> list[tuple[int, str]]:
    """(line number, check name) for every hit; line numbers count from `first_line`."""
    starts = [0] + [m.end() for m in re.finditer("\n", text)]
    hits = set()
    for name, rx, repl in checks:
        for m in rx.finditer(text):
            if _is_hit(m, repl):
                line = bisect.bisect_right(starts, m.start()) - 1
                hits.add((first_line + line, name))
    return sorted(hits)


def _git(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True,
                          encoding="utf-8", errors="replace").stdout


def merge_in_progress(cwd: Path | None = None) -> bool:
    return subprocess.run(["git", "rev-parse", "-q", "--verify", "MERGE_HEAD"], cwd=cwd,
                          capture_output=True).returncode == 0


def scan_staged(checks: list[Check], cwd: Path | None = None) -> list[tuple[str, int, str]]:
    """Staged added lines. During a merge, only what the merged branch does not already have
    (`git diff --cached MERGE_HEAD`): that branch's content was scanned when it was committed."""
    return scan_diff(checks, ["--cached", "MERGE_HEAD"] if merge_in_progress(cwd) else ["--cached"], cwd)


def scan_diff(checks: list[Check], diff_args: list[str], cwd: Path | None = None) -> list[tuple[str, int, str]]:
    """Added lines of `git diff <diff_args>` (e.g. ["--cached"] or ["main..branch"])."""
    diff = _git("diff", *diff_args, "-U0", "--no-color", "--no-ext-diff", "--diff-filter=ACMRT", cwd=cwd)
    out, path, line, block, block_start = [], None, 0, [], 0

    def flush():
        if path and block:
            out.extend((path, n, name) for n, name in scan_text("\n".join(block), checks, block_start))
        block.clear()

    for raw in diff.split("\n"):
        if raw.startswith("+++ "):
            flush()
            path = raw[6:] if raw.startswith("+++ b/") else None
        elif raw.startswith("@@"):
            flush()
            line = int(re.match(r"@@ -\S+ \+(\d+)", raw).group(1))
        elif raw.startswith("+") and path:
            if not block:
                block_start = line
            block.append(raw[1:])
            line += 1
        else:
            flush()
    flush()
    return out


def scan_tree(checks: list[Check], cwd: Path | None = None) -> list[tuple[str, int, str]]:
    top = Path(_git("rev-parse", "--show-toplevel", cwd=cwd).strip())
    out = []
    for rel in _git("ls-files", "-z", cwd=cwd).split("\0"):
        p = top / rel
        if not rel or not p.is_file():
            continue
        data = p.read_bytes()
        if b"\0" in data[:8000]:
            continue  # binary
        out.extend((rel, n, name) for n, name in scan_text(data.decode("utf-8", "replace"), checks))
    return out


def scan_messages(rev: str, checks: list[Check], cwd: Path | None = None) -> list[tuple[str, int, str]]:
    out = []
    for entry in _git("log", "--format=%h%x00%B%x01", rev, cwd=cwd).split("\x01"):
        if "\0" not in entry:
            continue
        sha, body = entry.strip("\n").split("\0", 1)
        out.extend((f"commit {sha}", n, name) for n, name in scan_text(body, checks))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--staged", action="store_true")
    g.add_argument("--diff", metavar="RANGE")
    g.add_argument("--message-file", type=Path)
    g.add_argument("--tree", action="store_true")
    g.add_argument("--messages", metavar="REV")
    args = ap.parse_args(argv)
    if not os.environ.get("SCRUB_EXTRA", "").strip():
        print("hygiene_scan: note: SCRUB_EXTRA is empty; extra values are not checked", file=sys.stderr)
    checks = build_checks()
    if args.staged:
        hits = scan_staged(checks)
    elif args.diff:
        hits = scan_diff(checks, [args.diff])
    elif args.message_file:
        hits = [("commit message", n, name) for n, name in scan_text(args.message_file.read_text(), checks)]
    elif args.tree:
        hits = scan_tree(checks)
    else:
        hits = scan_messages(args.messages, checks)
    for where, n, name in hits:
        print(f"{where}:{n}: {name}")
    mode = ("staged (merge: vs MERGE_HEAD)" if merge_in_progress() else "staged") if args.staged else "diff" if args.diff else "message" if args.message_file else "tree" if args.tree else "messages"
    if hits:
        print(f"hygiene_scan: {mode}: {len(hits)} hit(s); fix them (do not bypass the hook)", file=sys.stderr)
        return 1
    print(f"hygiene_scan: {mode}: clean ({len(checks)} checks)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
