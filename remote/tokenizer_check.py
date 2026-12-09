"""Token-ID check for `--tokenizer-source local` (runs in the server venv, cwd = upstream root).

Compares, on one task-0 prompt from each of three LIBERO suites:
  local      upstream `_prepare_language_embeds_local`: openpi PaligemmaTokenizer(max_len=48),
             i.e. big_vision SentencePiece, encode(text, add_bos) + encode("\n"), masked.
  hf_path    upstream `_prepare_language_embeds_hf` processing with the official HF PaliGemma
             tokenizer (google/paligemma-3b-pt-224): tokenizer([text + "\n"], max_length=48).
             Only if the gated tokenizer files are present in --hf-dir.
  sp_joint   diagnostic: big_vision SentencePiece on (text + "\n") in one call, add_bos.
Prints one JSON object on stdout.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "spec"), str(ROOT / "scripts" / "spec" / "triton"), str(ROOT / "src")]

import numpy as np  # noqa: E402

from openpi.models import tokenizer as _tokenizer  # noqa: E402
import spec_serve_policy as ssp  # noqa: E402

SUITES = ("libero_spatial", "libero_object", "libero_goal")


def local_ids(tok: _tokenizer.PaligemmaTokenizer, prompt: str) -> list[int]:
    tokens, mask = tok.tokenize(prompt)
    return np.asarray(tokens, dtype=np.int64)[np.asarray(mask, dtype=bool)].tolist()


def hf_path_ids(hf_tok, prompt: str) -> list[int]:
    text = [prompt.strip().replace("_", " ") + "\n"]
    return hf_tok(text, max_length=48, return_tensors="pt")["input_ids"].squeeze(0).tolist()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hf-dir", default=None, help="local dir with the official PaliGemma tokenizer files")
    args = ap.parse_args()

    prompts = {suite: ssp._suite_prompts(suite)[0] for suite in SUITES}  # noqa: SLF001
    tok = _tokenizer.PaligemmaTokenizer(max_len=48)
    sp = tok._tokenizer  # noqa: SLF001

    hf_tok, hf_status = None, "not run: no --hf-dir"
    if args.hf_dir:
        if Path(args.hf_dir, "tokenizer_config.json").exists():
            from transformers import AutoTokenizer

            hf_tok = AutoTokenizer.from_pretrained(args.hf_dir)
            hf_status = f"loaded {type(hf_tok).__name__} from hf_dir"
        else:
            hf_status = "not run: official tokenizer files missing (gated repo, access not granted)"

    rows = []
    for suite, prompt in prompts.items():
        cleaned = prompt.strip().replace("_", " ").replace("\n", " ")
        row = {
            "suite": suite,
            "prompt": prompt,
            "local": local_ids(tok, prompt),
            "sp_joint": sp.encode(cleaned + "\n", add_bos=True),
        }
        row["local_pieces"] = [sp.id_to_piece(i) for i in row["local"]]
        row["local_eq_sp_joint"] = row["local"] == row["sp_joint"]
        if hf_tok is not None:
            row["hf_path"] = hf_path_ids(hf_tok, prompt)
            row["local_eq_hf_path"] = row["local"] == row["hf_path"]
        rows.append(row)

    import hashlib  # noqa: PLC0415

    from openpi.shared import download  # noqa: PLC0415

    def sha(p) -> str | None:
        p = Path(p)
        return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None

    bv_path = download.maybe_download("gs://big_vision/paligemma_tokenizer.model", gs={"token": "anon"})
    out = {
        "sha256_big_vision_sp_model": sha(bv_path),
        "sha256_hf_tokenizer_model": sha(Path(args.hf_dir) / "tokenizer.model") if args.hf_dir else None,
        "hf_official": hf_status,
        "big_vision_sp_vocab": int(sp.get_piece_size()),
        "rows": rows,
        "all_local_eq_hf_path": all(r.get("local_eq_hf_path", False) for r in rows) if hf_tok else None,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
