# Patches to upstream `dexmal/realtime-vla-flash@da6cecc`

Applied in order with `git apply` inside the Modal image (`modal_app.py`). Upstream is never
edited in place.

| Patch | What | Why |
|---|---|---|
| `0001-vendor-openpi-convert_jax_model_to_pytorch.patch` | Adds `examples/convert_jax_model_to_pytorch.py`, byte-identical to openpi `e01d229` (file last changed in openpi `c7bb32e`, 2025-09-21). | `--backend compiled` (Torch-π0, FLASH-π0) needs a PyTorch pi0 checkpoint. openpi's README in this fork (`README_OPENPI.md:219`) points to this script, but the fork doesn't include it. `e01d229` is the latest of the openpi commits that share the most files with the fork (111 of 146 checked files identical); the script is the same in all of them. |
| `0002-client-episode-wall-time.patch` | Adds `episode_loop_s` (reset → loop end), `episode_io_s` (video + trace writing) and `episode_wall_s` (sum) to each record in the client's `episode_log.json`. 8 added lines, client only. | Upstream records no per-episode duration; seconds per episode is a required output and drives cost estimates. Touches no server, policy or timing code. |
