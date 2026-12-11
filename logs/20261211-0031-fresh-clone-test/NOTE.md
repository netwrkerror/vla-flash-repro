# Fresh-clone test of the README "Re-run it" steps (2026-12-11)

`git clone` of `main` (cfa6336) into an empty temporary folder, then the README steps run exactly
as written. Console output of each step is kept here (`fresh-step*.out/.err`; the clone's path is
shown as `<fresh-clone>`). Costs from Modal's billing ledger.

| Step | Command as written | Outcome | Wall | Cost |
|---|---|---|---|---|
| 0 | `uv sync` | OK | < 1 s (warm uv cache) | – |
| 1 | `uv run modal run modal_app.py::smoke` | **Failed**: "Stopping app - local client disconnected" during the compiled backend's compilation; the Triton episode had succeeded. Run kept: `logs/20261211-0031-smoke`. | ≈ 25 min | $0.62 |
| 1 (fixed) | `caffeinate -i uv run modal run --detach modal_app.py::smoke` | OK: both backends served a full episode (Triton 90 steps, compiled 85, both success); tokenizer check identical; EGL rendering. Run: `logs/20261211-0057-smoke`. | 17.5 min | $0.67 |
| 2 | `uv run run.py --mode pilot --budget-usd 4` | OK: 4/4 shards done, no failures, all methods through the D-013 launcher. Run: `logs/20261211-0446-pilot`. | 8.6 min | $1.46 |

Fixes made to the README (branch `docs/fresh-clone-fixes`):
- Step 1 now runs detached under `caffeinate -i`, with instructions to pull outputs if the local
  connection drops, and a note that detached mode keeps only the function running at the moment of
  the disconnect alive (rerun with `--skip-prepare` if it drops during preparation).
- Step 2's budget is `--budget-usd 4`; the table shows the fresh-clone cost and wall time, and marks
  the older pilot/reduced figures as measured under the documented launch.
- run.py now redacts the repo root as well as the home directory in its logs (the pilot's logs
  contained the clone's path; see `logs/20261211-0446-pilot/REDACTED.md`).

Side effect: the smoke saves its compile caches back to the checkpoint volume
(`torchinductor_cache_dir-<backend>.tgz`, `triton_cache_dir-<backend>.tgz`), so both fresh smokes
replaced the cache archives that later runs restore. Diagnostic 3 found the cache does not change
compiled speed.

Sample videos (decision D-008, samples only): one FLASH+Triton-π0 episode per suite from this pilot,
uploaded to `causalerror/vla-flash-repro-runs` under `samples/20261211-0446-pilot/` with a sha256
manifest.
