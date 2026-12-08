"""bf16 RMSNorm check for the released draft checkpoints (server venv, GPU, cwd = upstream root).

1. Raw dtypes in each draft_libero_<suite>.pt and in its Triton conversion (draft_triton.pkl).
2. Runtime dtypes on both backends, built with upstream's own code:
   - triton:   Pi0SpecInference draft dict (`pi0_spec_infer.py:1271`, compute_dtype on CUDA).
   - compiled: _build_compiled_spec_runtime(...)._spec_model._draft_head (torch.compile is lazy,
               nothing is compiled here).
3. Sensitivity proxy: compiled-path draft head in its runtime dtype vs a bf16 copy, on synthetic
   inputs (not real prefixes), action diff compared with tau_radius = 0.15. This is not the
   Triton kernel itself and says nothing about acceptance rates.
Prints one JSON object on stdout.
"""

from __future__ import annotations

import argparse
import collections
import copy
import json
import pickle
from pathlib import Path
import sys

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "spec"), str(ROOT / "scripts" / "spec" / "triton"), str(ROOT / "src")]

import torch  # noqa: E402

NORM_KEYS = ("_gemma_block.input_layernorm.weight", "_gemma_block.post_attention_layernorm.weight")
TRITON_NORM_KEYS = ("draft_input_layernorm_w", "draft_post_attention_layernorm_w")


def dtype_summary(tensors: dict) -> dict:
    counts = collections.Counter(str(v.dtype) for v in tensors.values() if torch.is_tensor(v))
    return dict(counts)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt-root", required=True)
    ap.add_argument("--suites", nargs="+", default=["libero_spatial", "libero_object", "libero_goal", "libero_10"])
    ap.add_argument("--runtime-suite", default="libero_spatial")
    args = ap.parse_args()
    root = Path(args.ckpt_root)
    out: dict = {"raw": {}, "runtime": {}, "proxy": None}

    for suite in args.suites:
        ckpt = torch.load(root / "drafts" / f"draft_{suite}.pt", map_location="cpu")
        sd = ckpt["draft_head"] if isinstance(ckpt, dict) and "draft_head" in ckpt else ckpt
        with open(root / "converted" / f"draft_{suite}" / "draft_triton.pkl", "rb") as f:
            art = pickle.load(f)
        out["raw"][suite] = {
            "pt_dtypes": dtype_summary(sd),
            "pt_norm_dtypes": {k: str(sd[k].dtype) for k in NORM_KEYS},
            "pkl_dtypes": dtype_summary(art),
            "pkl_norm_dtypes": {k: str(art[k].dtype) for k in TRITON_NORM_KEYS},
            "norm_abs_mean": {k: float(sd[k].float().abs().mean()) for k in NORM_KEYS},
        }

    # Triton runtime: build the draft side the way the server does.
    import pi0_spec_infer  # noqa: PLC0415

    suite = args.runtime_suite
    with open(root / "converted" / f"draft_{suite}" / "draft_triton.pkl", "rb") as f:
        draft_art = pickle.load(f)
    with open(root / "converted" / "base" / "base_weights.pkl", "rb") as f:
        base = pickle.load(f)
    if "language_embeds" not in base:
        base = dict(base)
        base["language_embeds"] = torch.zeros(8, 2048, dtype=torch.bfloat16)
    try:
        inf = pi0_spec_infer.Pi0SpecInference(checkpoint=base, draft_checkpoint=draft_art, num_views=2, chunk_size=50)
        out["runtime"]["triton"] = {
            "compute_dtype": str(inf.compute_dtype),
            "norm_dtypes": {k: str(inf._draft[k].dtype) for k in TRITON_NORM_KEYS},  # noqa: SLF001
            "qkv_scaled_dtype": str(inf._draft["draft_qkv_w_scaled"].dtype),  # noqa: SLF001
        }
    except Exception as exc:  # report, don't hide
        out["runtime"]["triton"] = {"error": f"{type(exc).__name__}: {exc}"}
    del base

    # Compiled runtime: upstream builder, no compilation happens until called.
    import spec_serve_policy as ssp  # noqa: PLC0415
    from openpi.training import config as _config  # noqa: PLC0415

    train_config = _config.get_config("pi0_libero")
    rt = ssp._build_compiled_spec_runtime(  # noqa: SLF001
        train_config=train_config,
        checkpoint_dir=str(root / "pi0_libero_pytorch"),
        draft_checkpoint=str(root / "drafts" / f"draft_{suite}.pt"),
        device="cuda",
        max_exec_steps=12,
        t_list=(0.1, 0.05),
        tau_radius=0.15,
        dist_dims=7,
        gripper_switch_threshold=0.0,
        enable_gripper_verify=True,
        enable_gripper_post_verify=True,
        gripper_full_window=1,
    )
    model = rt._spec_model  # noqa: SLF001
    head = model._draft_head  # noqa: SLF001
    first_param = next(model.parameters())
    out["runtime"]["compiled"] = {
        "base_first_param_dtype": str(first_param.dtype),
        "draft_param_dtypes": dtype_summary(dict(head.named_parameters())),
        "norm_dtypes": {k: str(dict(head.named_parameters())[k].dtype) for k in NORM_KEYS},
        "device": str(next(head.parameters()).device),
    }

    # Proxy: same head, runtime dtype vs all-bf16 copy, synthetic inputs.
    g = torch.Generator(device="cpu").manual_seed(0)
    dev = next(head.parameters()).device
    seq = 2 * 256 + 48
    rows = []
    head_bf16 = copy.deepcopy(head).to(torch.bfloat16)
    with torch.no_grad():
        for trial in range(5):
            prefix = torch.randn(1, seq, 2048, generator=g).to(dev)
            state = (0.5 * torch.randn(1, 32, generator=g)).to(dev)
            kw = dict(
                prefix_pad_masks=torch.ones(1, seq, dtype=torch.bool, device=dev),
                prefix_att_masks=torch.zeros(1, seq, dtype=torch.bool, device=dev),
                last_actions=None,
            )
            a_ref = head(prefix_embs=prefix, robot_state=state, **kw).float()
            a_bf = head_bf16(prefix_embs=prefix.bfloat16(), robot_state=state.bfloat16(), **kw).float()
            d = (a_ref - a_bf)[..., :7]
            rows.append({
                "trial": trial,
                "max_abs_diff": float(d.abs().max()),
                "max_l2_per_step": float(d.norm(dim=-1).max()),
                "ref_action_abs_mean": float(a_ref.abs().mean()),
            })
    out["proxy"] = {
        "note": "synthetic N(0,1) prefix, runtime-dtype head vs bf16 copy; tau_radius=0.15 for scale",
        "rows": rows,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
