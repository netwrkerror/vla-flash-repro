#!/usr/bin/env python3
"""Write a scrubbed copy of a JSON/JSONL trace. The original is never modified.

Replaces, in this order:
  images          with --strip-images: base64 image/document blocks in JSON(L), and
                  data:image/...;base64 strings  ->  "[image omitted by scrub_trace]";
                  any "base64" field and any 2000+ char pure-base64 string
                  ->  "[binary data omitted by scrub_trace]"
  token patterns  hf_..., gh[pousr]_..., Modal ak-/as- keys, and generic 32+ char secrets
                  that follow a "token" or "key" field/flag name  ->  <redacted:NAME>
  email           any email address except GitHub noreply, noreply@ and anthropic.com
                  addresses  ->  <redacted:email>
  home path       $HOME (and its JSON-escaped form)              ->  ~
  extra           each comma-separated value of $SCRUB_EXTRA, case-insensitive  ->  <redacted:extra>
  username        $USER as a whole word                           ->  <user>
Home path, username and extras come from the environment at runtime; nothing is hardcoded.

Prints a count per pattern and up to 3 example redactions. Examples show the scrubbed
context only, never the original value.

Usage: tools/scrub_trace.py IN [-o OUT] [--strip-images]
       (default OUT: IN with ".scrubbed" before the suffix)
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
# Starts after a non-address character or a \\n/\\r/\\t escape, never inside an escape (so
# "\\n@dataclasses.dataclass" in JSON-escaped code is not an email),
# and a 2-6 letter top-level domain (so "@app.function" decorators are not either).
EMAIL_RX = re.compile(
    r"(?:(?<=\\[nrt])|(?<![\\A-Za-z0-9._%+-]))[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,6}(?![A-Za-z0-9_])")
IMAGE_PLACEHOLDER = "[image omitted by scrub_trace]"
BLOB_PLACEHOLDER = "[binary data omitted by scrub_trace]"
BASE64_BLOB_RX = re.compile(r"[A-Za-z0-9+/=]{2000,}")  # long, pure base64 alphabet, no spaces (not prose)
N_EXAMPLES = 3


def _email_repl(m: re.Match[str]) -> str:
    e = m.group(0).lower()
    if e.endswith("users.noreply.github.com") or e.startswith("noreply@") or e.endswith("@anthropic.com"):
        return m.group(0)  # kept: not personal
    return "<redacted:email>"


def _strip(obj, n: list[int]):
    if isinstance(obj, dict):
        src = obj.get("source")
        if obj.get("type") in ("image", "document") and isinstance(src, dict) and src.get("type") == "base64":
            n[0] += 1
            return {"type": "text", "text": IMAGE_PLACEHOLDER}
        out = {}
        for k, v in obj.items():
            if k == "base64" and isinstance(v, str) and len(v) >= 100:  # e.g. toolUseResult.file.base64
                n[0] += 1
                out[k] = BLOB_PLACEHOLDER
            else:
                out[k] = _strip(v, n)
        return out
    if isinstance(obj, list):
        return [_strip(v, n) for v in obj]
    if isinstance(obj, str) and obj.startswith("data:image/") and ";base64," in obj[:64]:
        n[0] += 1
        return IMAGE_PLACEHOLDER
    if isinstance(obj, str) and len(obj) >= 2000 and BASE64_BLOB_RX.fullmatch(obj):
        n[0] += 1
        return BLOB_PLACEHOLDER
    return obj


def strip_images(text: str) -> tuple[str, int]:
    """Replace embedded base64 images/documents in a JSON document or JSONL text."""
    n = [0]
    try:
        return json.dumps(_strip(json.loads(text), n), ensure_ascii=False), n[0]
    except json.JSONDecodeError:
        pass
    out = []
    for line in text.split("\n"):
        try:
            out.append(json.dumps(_strip(json.loads(line), n), ensure_ascii=False) if line.strip() else line)
        except json.JSONDecodeError:
            out.append(line)
    return "\n".join(out), n[0]
CONTEXT = 30


def _build_patterns(home: str | None, user: str | None, extra: list[str] | None = None) -> list[tuple]:
    """(name, regex, replacement). Replacement is a template (may use \\1) or a callable."""
    pats: list[tuple] = []
    for name, rx in TOKEN_PATTERNS:
        repl = r"\1<redacted:generic_secret>" if name == "generic_secret" else f"<redacted:{name}>"
        pats.append((name, rx, repl))
    pats.append(("email", EMAIL_RX, _email_repl))
    home = (home or "").rstrip("/")
    if home and home != "/":
        variants = sorted({home, home.replace("/", "\\/")}, key=len, reverse=True)
        pats.append(("home_path", re.compile("|".join(re.escape(v) for v in variants)), "~"))
    for i, value in enumerate(v for v in (extra or []) if len(v) >= 3):
        pats.append((f"extra_{i}", re.compile(re.escape(value), re.I), "<redacted:extra>"))
    if user:
        pats.append(("username", re.compile(rf"(?<![A-Za-z0-9_]){re.escape(user)}(?![A-Za-z0-9_])"), "<user>"))
    return pats


def scrub_text(text: str, home: str | None, user: str | None,
               extra: list[str] | None = None) -> tuple[str, dict[str, int], list[str]]:
    counts: dict[str, int] = {}
    examples: list[str] = []
    for name, rx, repl in _build_patterns(home, user, extra):
        n = 0

        def _sub(m: re.Match[str], rx=rx, repl=repl) -> str:
            nonlocal n
            out = repl(m) if callable(repl) else m.expand(repl)
            if out != m.group(0):
                n += 1
            return out

        text = rx.sub(_sub, text)
        counts[name] = n
    # Examples come from the fully scrubbed text, so no snippet can hold a not-yet-replaced value.
    for name, n in counts.items():
        if not n or len(examples) >= N_EXAMPLES:
            continue
        marker = "~" if name == "home_path" else ("<user>" if name == "username" else (
            "<redacted:extra>" if name.startswith("extra_") else f"<redacted:{name}>"))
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
    ap.add_argument("--strip-images", action="store_true", help="replace embedded base64 images/documents")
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

    n_images = 0
    if args.strip_images:
        text, n_images = strip_images(text)
    extra = [v.strip() for v in os.environ.get("SCRUB_EXTRA", "").split(",") if v.strip()]
    scrubbed, counts, examples = scrub_text(text, home, user, extra)
    if args.strip_images:
        counts = {"images_stripped": n_images, **counts}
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
