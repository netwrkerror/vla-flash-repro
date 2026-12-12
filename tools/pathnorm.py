#!/usr/bin/env python3
"""Path normalisation for logs and traces. Every pattern is built at runtime from the repo's
location, $HOME and $USER; no machine-specific path is written in this file.

Tokens:
  .            the repository root (log mode only)
  <workspace>  anything outside the repository: its parent folder, the home folder
  <scratch>    agent temp folders (/tmp/claude-N/..., with or without the /private prefix)

Modes:
  log    root -> ".", parent -> "<workspace>", home -> "<workspace>", scratch -> "<scratch>"
  trace  parent -> "<workspace>", scratch -> "<scratch>" (home is left to scrub_trace)

Console tools wrap long paths across lines ("...vla-f\\n│   lash-repro/..."), so literal
paths also match with such a wrap between any two characters.

Usage (filter): tools/pathnorm.py [--root DIR] < in > out
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
# A console line wrap (real or JSON-escaped newline, box-drawing border, indent).
WRAP = r"(?:(?:\n|\\n)[│|]? *)?"
_SEG = r"(?:[^/\s\"'\\]|(?:\n|\\n)[│|]? *)+"  # one path segment, wrap-tolerant
_ID = r"(?:[0-9a-f-]|(?:\n|\\n)[│|]? *)+(?=[/\s\"'\\]|$)"  # session uuid or numeric id
# /tmp/claude-N[/<project dir>[/<session id>[/scratchpad]]]; the first segment only when it is a folder.
SCRATCH_RX = re.compile(r"(?:/private)?/tmp/claude-[0-9]+(?:/" + _SEG + r"(?=/)(?:/" + _ID + r"(?:/scratchpad)?)?)?")
_END = r"(?![A-Za-z0-9_.-])"


def _lit(s: str) -> str:
    """Regex for a literal string that may be wrapped across console lines."""
    return WRAP.join(re.escape(c) for c in s)


def _home_forms(home: str, user: str | None) -> list[str]:
    forms = {home, "$HOME", "${HOME}", "<HOME>", "<home>"}
    if user and user in home:
        forms |= {home.replace(user, v) for v in ("$USER", "${USER}", "<user>")}
    return sorted(forms, key=len, reverse=True)


def _path_forms(path: str, home: str | None, user: str | None, tilde: bool = True) -> list[str]:
    """`path` as absolute, $HOME-, ~- and <user>-forms, plain and with JSON-escaped slashes."""
    forms = {path}
    if home and home != "/" and (path == home or path.startswith(home + "/")):
        rest = path[len(home):]
        forms |= {h + rest for h in _home_forms(home, user)}
        if tilde:
            forms.add("~" + rest)
    forms |= {f.replace("/", "\\/") for f in list(forms)}
    return sorted(forms, key=len, reverse=True)


def _prefix_rx(s: str, min_len: int) -> str:
    """Regex for any prefix of `s` at least `min_len` long (e.g. a path cut off by "...")."""
    tail = ""
    for c in reversed(s[min_len:]):
        tail = f"(?:{re.escape(c)}{tail})?"
    return re.escape(s[:min_len]) + tail


def _slug_forms(path: str, user: str | None) -> list[str]:
    slug = path.replace("/", "-")
    forms = {slug}
    if user and user in slug:
        forms |= {slug.replace(user, v) for v in ("$USER", "${USER}", "<user>")}
    return sorted(forms, key=len, reverse=True)


def build(root: str | Path | None = None, home: str | None = None, user: str | None = None,
          mode: str = "log") -> list[tuple[str, re.Pattern[str], str]]:
    """(name, regex, replacement) in application order."""
    root = Path(os.path.abspath(root)) if root else REPO_ROOT  # abspath: no symlink resolution
    home = (home if home is not None else os.environ.get("HOME", "")).rstrip("/") or None
    user = user if user is not None else os.environ.get("USER")
    work = str(root.parent)
    pats: list[tuple[str, re.Pattern[str], str]] = [("scratch", SCRATCH_RX, "<scratch>")]
    if mode == "log":
        pats.append(("repo_root", re.compile("|".join(_lit(f) + _END for f in _path_forms(str(root), home, user))), "."))
    if work not in ("/", home):
        pats.append(("workspace", re.compile("|".join(_lit(f) + _END for f in _path_forms(work, home, user))), "<workspace>"))
        pats.append(("workspace_slug", re.compile("|".join(_lit(f) for f in _slug_forms(work, user))), "<workspace>"))
        if home and work.startswith(home + "/"):
            # Truncated forms ("~/<first folder>/<rest cut off>..."), at least one folder deep.
            rel = work[len(home) + 1:]
            starts = "|".join(re.escape(h) for h in ["~", *_home_forms(home, user)])
            pats.append(("workspace_prefix", re.compile(
                f"(?:{starts})/" + _prefix_rx(rel, rel.find("/") + 2 if "/" in rel else len(rel)) + r"(?![A-Za-z0-9_/-])"),
                "<workspace>"))
    if mode == "log" and home and home != "/":
        pats.append(("home", re.compile("|".join(_lit(f) + _END for f in _path_forms(home, home, user, tilde=False))), "<workspace>"))
        pats.append(("home_tilde", re.compile(r"(?<![\w.~/$-])~(?=/)"), "<workspace>"))
    return pats


def normalize(text: str, root: str | Path | None = None, home: str | None = None, user: str | None = None,
              mode: str = "log") -> tuple[str, dict[str, int]]:
    counts: dict[str, int] = {}
    for name, rx, repl in build(root, home, user, mode):
        text, counts[name] = rx.subn(repl, text)
    return text, counts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="repository root (default: this file's repo)")
    ap.add_argument("--mode", choices=("log", "trace"), default="log")
    args = ap.parse_args(argv)
    out, _ = normalize(sys.stdin.read(), args.root, mode=args.mode)
    sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
