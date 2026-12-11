#!/usr/bin/env python3
"""Write a scrubbed copy of a JSON/JSONL trace. The original is never modified.

Replaces, in this order:
  token patterns  hf_..., gh[pousr]_..., Modal ak-/as- keys, and generic 32+ char secrets
                  that follow a "token" or "key" field/flag name  ->  <redacted:NAME>
  home path       $HOME (and its JSON-escaped form)              ->  ~
  username        $USER as a whole word                           ->  <user>
Home path and username come from the environment at runtime; nothing is hardcoded.

Prints a count per pattern and up to 3 example redactions. Examples show the scrubbed
context only, never the original value.

Usage: tools/scrub_trace.py IN [-o OUT]   (default OUT: IN with ".scrubbed" before the suffix)
Exit codes: 0 ok, 2 bad arguments (e.g. OUT would overwrite IN), 3 output no longer parses.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys

TOKEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("hf", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("github", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("modal_ak", re.compile(r"\bak-[A-Za-z0-9]{16,}\b")),
    ("modal_as", re.compile(r"\bas-[A-Za-z0-9]{16,}\b")),
    # Field or flag name containing token/key, optional quote/colon/equals/space, then a
    # 32+ char secret. "/" and "." are excluded so paths and file names are not masked.
    ("generic_secret", re.compile(
        r"(?i)((?:token|key)[A-Za-z0-9_\-]*[\"']?\s*[:=]?\s*[\"']?)([A-Za-z0-9][A-Za-z0-9_\-+=]{31,})"
    )),
]
N_EXAMPLES = 3
CONTEXT = 30


def _build_patterns(home: str | None, user: str | None) -> list[tuple[str, re.Pattern[str], str]]:
    """(name, regex, replacement). Replacement may use \\1 for the generic pattern."""
    pats: list[tuple[str, re.Pattern[str], str]] = []
    for name, rx in TOKEN_PATTERNS:
        repl = r"\1<redacted:generic_secret>" if name == "generic_secret" else f"<redacted:{name}>"
        pats.append((name, rx, repl))
    home = (home or "").rstrip("/")
    if home and home != "/":
        variants = sorted({home, home.replace("/", "\\/")}, key=len, reverse=True)
        pats.append(("home_path", re.compile("|".join(re.escape(v) for v in variants)), "~"))
    if user:
        pats.append(("username", re.compile(rf"(?<![A-Za-z0-9_]){re.escape(user)}(?![A-Za-z0-9_])"), "<user>"))
    return pats


def scrub_text(text: str, home: str | None, user: str | None) -> tuple[str, dict[str, int], list[str]]:
    counts: dict[str, int] = {}
    examples: list[str] = []
    for name, rx, repl in _build_patterns(home, user):
        n = 0

        def _sub(m: re.Match[str], rx=rx, repl=repl) -> str:
            nonlocal n
            n += 1
            return m.expand(repl)

        text = rx.sub(_sub, text)
        counts[name] = n
    # Examples come from the fully scrubbed text, so no snippet can hold a not-yet-replaced value.
    for name, n in counts.items():
        if not n or len(examples) >= N_EXAMPLES:
            continue
        marker = "~" if name == "home_path" else ("<user>" if name == "username" else f"<redacted:{name}>")
        i = text.find(marker)
        if i >= 0:
            lo, hi = max(0, i - CONTEXT), min(len(text), i + len(marker) + CONTEXT)
            examples.append(f"[{name}] ...{text[lo:hi]}...".replace("\n", "\\n"))
    return text, counts, examples


def _parses(text: str) -> bool:
    try:
        json.loads(text)
        return True
    except json.JSONDecodeError:
        pass
    try:
        for line in text.splitlines():
            if line.strip():
                json.loads(line)
        return True
    except json.JSONDecodeError:
        return False


def default_output(src: Path) -> Path:
    return src.with_name(f"{src.stem}.scrubbed{src.suffix}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=None)
    args = ap.parse_args(argv)

    src = args.input
    dst = args.output or default_output(src)
    if not src.is_file():
        print(f"error: not a file: {src.name}", file=sys.stderr)
        return 2
    if dst.exists() and dst.resolve() == src.resolve():
        print("error: output would overwrite the input; refusing", file=sys.stderr)
        return 2

    text = src.read_text(encoding="utf-8")
    was_json = _parses(text)
    home = os.environ.get("HOME")
    user = os.environ.get("USER") or os.environ.get("LOGNAME")
    if user and len(user) < 3:
        print(f"warning: username is {len(user)} chars; whole-word replacement may over-match", file=sys.stderr)

    scrubbed, counts, examples = scrub_text(text, home, user)
    if was_json and not _parses(scrubbed):
        print("error: scrubbed output no longer parses as JSON/JSONL; not written", file=sys.stderr)
        return 3
    dst.write_text(scrubbed, encoding="utf-8")

    print(f"wrote {dst.name} ({'JSON/JSONL' if was_json else 'text'}; input unchanged)")
    for name, n in counts.items():
        print(f"  {name:16s} {n}")
    print(f"  {'total':16s} {sum(counts.values())}")
    if examples:
        print("examples (scrubbed context):")
        for ex in examples:
            print(f"  {ex}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
