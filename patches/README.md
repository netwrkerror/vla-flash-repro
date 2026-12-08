# Patches to upstream `dexmal/realtime-vla-flash@da6cecc`

Applied in order with `git apply` inside the Modal image (`modal_app.py`). Upstream is never
edited in place.

| Patch | What | Why |
|---|---|---|
| `0001-vendor-openpi-convert_jax_model_to_pytorch.patch` | Adds `examples/convert_jax_model_to_pytorch.py`, byte-identical to openpi `e01d229` (file last changed in openpi `c7bb32e`, 2025-09-21). | `--backend compiled` (Torch-π0, FLASH-π0) needs a PyTorch pi0 checkpoint. openpi's README in this fork (`README_OPENPI.md:219`) points to this script, but the fork doesn't include it. `e01d229` is the latest of the openpi commits that share the most files with the fork (111 of 146 checked files identical); the script is the same in all of them. |
