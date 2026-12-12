#!/usr/bin/env python3
"""Static checks for the explainer page. No dependencies; run with `python3 -I explainer/check_page.py`.

1. Every data-r key in index.html is defined in results.js, and every results.js key is used.
2. Every number in the page's visible text (scripts and styles stripped) is on the allowlist below:
   paper numbers (Table 1, p. 8), config constants (main_exp.json / upstream defaults), structural
   counts, section/arXiv references. Measured results may only come from results.js at runtime.
3. No absolute or home-relative paths and no token-like strings in any explainer file.
   Personal identifiers and folder layout are checked by tools/hygiene_scan.py (pre-commit hook).

results.js is filled (2026-12-10), so run it as `python3 -I explainer/check_page.py --allow-filled`.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

ALLOWED = {
    # paper Table 1 (p. 8): success %, latency ms, speedups, plus the derived 2.08x
    "94.1", "94.2", "93.4", "93.8", "58.0", "39.7", "34.9", "19.1",
    "1.00", "1.46", "1.66", "3.04", "2.08",
    # arXiv id, paper sections, RTX 4090D, Gemma-2B, page
    "2605.13778", "4090", "2", "1", "3.2", "3.3", "3.5", "4.2", "8",
    # config constants: t_list, delta (paper/config and server default), K, H, actions per replan,
    # denoising steps, refresh periods, arm dims
    "0.1", "0.05", "0.15", "0.3", "50", "12", "10", "4", "6",
    # draft checkpoint size (released spatial checkpoint, inspected on CPU)
    "110",
    # warmup rule (D-010) uses 2x and 10, already listed; hackathon year; step numbers 3 and 5
    "2026", "3", "5",
    # success-rate power statement ("80% power")
    "80",
    # "L = 0" (rejected draft)
    "0",
}
ALLOWED_TOKENS = {"da6cecc", "π0", "x̂₀", "L40S", "fp32", "bf16", "95%", "0.30", "1–12",
                  "D-012", "D-013", "D-014", "libero_10", "p50", "p99"}

# Built at runtime so this file holds no literal path.
_ABS = "|".join(re.escape("/" + d + "/") for d in ("Users", "home", "private" + "/tmp"))
_HOME = os.environ.get("HOME", "").rstrip("/")
PATTERNS_FORBIDDEN = [
    (re.compile(_ABS + r"|(?<![\w.])~/" + ("|" + re.escape(_HOME) if _HOME else "")), "absolute or home path"),
    (re.compile(r"hf_[A-Za-z0-9]{20,}|ak-[A-Za-z0-9]{10,}|as-[A-Za-z0-9]{10,}"), "token-like string"),
]


def visible_text(html: str) -> str:
    html = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)
    html = re.sub(r"<pre\b.*?</pre>", " ", html, flags=re.S)  # code/commands, checked by eye
    html = re.sub(r"<[^>]+>", " ", html)
    html = re.sub(r"https?://\S+", " ", html)
    return html


def main() -> int:
    errors: list[str] = []
    html = (HERE / "index.html").read_text()
    js = (HERE / "results.js").read_text()

    defined = set(re.findall(r"\b([A-Z][A-Z0-9_]+)\s*:", js))
    used = set(re.findall(r'data-r="([A-Z0-9_]+)"', html))
    # keys read from script: by name (RUN_ID, HARDWARE) or by prefix + backend (model inputs)
    script_used = {k for k in defined if re.search(r"\b" + k + r"\b", html)}
    dyn = {k for k in defined if re.match(r"(COST_FULL_MS|COST_FLASH_MS|ACCEPT_RATE|MEAN_L|N_REQ|REQ_MS|ACT_MS|FORCED_K|FORCED_START|FORCED_PERIODIC|FORCED_OTHER|ROUNDS_N|ROUND_PT_MS)_", k)}
    for k in sorted(used - defined):
        errors.append(f"data-r key not in results.js: {k}")
    for k in sorted(defined - used - script_used - dyn):
        errors.append(f"results.js key never used on the page: {k}")
    nonnull = re.findall(r"\b([A-Z][A-Z0-9_]+)\s*:\s*(?!null\b)(?=\S)", js)
    if nonnull and "--allow-filled" not in sys.argv:
        errors.append(f"results.js has non-null values (pass --allow-filled once results are in): {nonnull}")

    text = visible_text(html)
    for tok in ALLOWED_TOKENS:
        text = text.replace(tok, " ")
    for num in re.findall(r"\d+(?:\.\d+)?", text):
        if num not in ALLOWED:
            errors.append(f"number not on allowlist in visible text: {num}")

    for f in sorted(HERE.iterdir()):
        if f.suffix not in {".html", ".js", ".md", ".py"}:
            continue
        body = f.read_text()
        for pat, what in PATTERNS_FORBIDDEN:
            if f.name == "check_page.py":
                continue
            for m in pat.finditer(body):
                line = body.count("\n", 0, m.start()) + 1
                errors.append(f"{f.name}:{line}: {what}")  # the matched value is not printed

    for e in errors:
        print("FAIL", e)
    print("OK" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
