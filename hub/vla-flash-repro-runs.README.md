---
license: cc-by-4.0
pretty_name: vla-flash-repro per-episode run data
tags:
- robotics
- libero
- vision-language-action
- speculative-decoding
- reproducibility
---

# vla-flash-repro: per-episode run data

Raw per-episode outputs from our reproduction of **Realtime-VLA FLASH: Speculative Inference
Framework for Diffusion-based VLAs** (arXiv 2605.13778), Table 1: π0 on the four LIBERO suites,
served four ways (Torch-π0, Triton-π0, FLASH-π0, FLASH+Triton-π0) on Modal NVIDIA L40S GPUs.

Code, configs, verdict and analysis live in the project Space: **[Space link: added on publish]**.
Every number we report is computed from these files by the Space's `analysis/` code and written to
its `results/` folder. This dataset holds the bulky files that the Space and the GitHub repository
(github.com/netwrkerror/vla-flash-repro) leave out.

## Contents

One folder per run, `runs/<run_id>/`:

| Run | What it is | Status |
|---|---|---|
| `20261210-1809-full` | Full run: all four methods through the same launcher (decision D-013); same-GPU shards (tasks 0 and 5 × 50 trials per suite) and per-method containers (10 tasks × 50 trials per suite). | **Final**; source of the verdict |
| `20261210-1318-reduced-2` | Reduced run (10 trials per task per-method; 3 per task same-GPU), servers started with upstream's documented launch. | Kept. **Compiled rows (Torch-π0, FLASH-π0) superseded** by the full run (see the Space's `logs/20261210-1318-reduced-2/SUPERSEDED.md`); Triton rows still valid. |
| `20261210-1648-full` | First attempt at the full run, stopped early when the local client disconnected and Modal stopped the app. | **Failed attempt, partial**; kept as a record, not used for any result (see the Space's `logs/20261210-1648-full/FAILED.md`). |
| `20261211-0446-pilot` | Pilot re-run from a fresh clone of `main` (README "Re-run it", step 2): same-GPU shards, task 0 × 3 trials per suite, all methods through the D-013 launcher. | Verification run; source of the README's "Expected pilot output". |
| `20261211-0057-smoke` | Smoke test from the same fresh clone (step 1, detached): one libero_spatial episode per backend (triton, compiled). | Verification run. |
| `20261211-0031-smoke` | The same smoke test run attached, as first written; stopped when the local client disconnected. | **Failed attempt, partial** (see the Space's `logs/20261211-0031-fresh-clone-test/NOTE.md`). |
| `20261210-1623-diag3c` | Diagnostic 3c: FLASH-π0 and FLASH+Triton-π0 started through different launch paths, libero_spatial tasks 0–3 × 1 trial. | Diagnostic (latency only); never a Table 1 row. |
| `20261210-1513-diag3b-2` | Diagnostic 3, second container: launch path × compile cache for FLASH-π0 and Torch-π0. | Diagnostic (latency only). |
| `20261210-1442-diag3` | Diagnostic 3, first container; stopped early when the local client disconnected. | Diagnostic, **partial**. |
| `20261209-1449-pilot` | Original pilot: same-GPU shards, task 0 × 3 trials per suite, upstream's documented launch. | Pilot. Compiled rows measured under the documented launch. |
| `20261209-0114-smoke-gpu` | First GPU smoke test: one libero_spatial episode per backend, upstream's documented launch. | Smoke test. |

Each run folder has three files:
- `episode_traces.tar.gz`: every per-episode `infer.jsonl` and `trace.jsonl` the LIBERO client
  wrote, at their original paths relative to the run's log folder.
- `EPISODE_TRACES.sha256`: the sha256 of every file in the archive, in `sha256sum -c` format.
- `EPISODE_TRACES.json`: the archive's sha256, size, file count and the path pattern it collects.

Archive paths follow
`remote/<run_id>/shards/<shard>/attempt-<n>/<method>/client/<method>/episodes/task<TT>_ep<EEE>_<task description>_<success|failure>/{infer,trace}.jsonl`,
where `<shard>` is `paired__<suite>` (same-GPU) or `main__<method>__<suite>`, and `<method>` is
`torch`, `triton`, `flash` or `flash_triton`. Diagnostic runs use the same layout with method folders
named `<method>__<condition>`. Smoke runs use
`remote/<run_id>/smoke/attempt-<n>/<backend>/client/<backend>/episodes/...`, with `<backend>` `triton`
or `compiled`. Episode-level records (success, steps, timing per
episode) are in each process's `episode_log.json`, which lives in the Space's `logs/` (small enough
for git).

## Schema

Written by upstream's LIBERO client (`scripts/spec/spec_client_libero.py` at
`dexmal/realtime-vla-flash@da6cecc`, plus our client-only patch 0002 for episode duration).
One JSON object per line.

**`infer.jsonl`**: one record per policy request.
- Identity: `run_id`, `task_suite_name`, `task_id`, `episode_idx`, `infer_id`, `frame_idx`,
  `env_step`. Requests for the same replanning round share `env_step` (a rejected draft and its
  full fallback have different `frame_idx`).
- Route and acceptance: `route_type` (`full` or `draft`), `accepted_prefix_len` (L, 0–12),
  `accepted_prefix_len_mean`, `chunk_exec_len` (planned executed actions), `is_full_pipeline_round`,
  `used_full_fallback`, `scheduled_full_fallback`, `did_prefill`, `radius_dist_mean`,
  `gripper_verify_enabled`, `gripper_override_rate`, `verify_mode_random`.
- Server timing (ms): `sample_actions_ms` (the latency metric we report), `total_ms` (sum of staged
  timers), `encoder_ms`, `vlm_prefill_ms`, `draft_ms`, `action_verify_ms`, `full_fallback_ms`,
  `policy_time_ms`, `serve_time_ms`, `ws_pack_ms`, `ws_unpack_ms`.
- Client and wall clock: `client_roundtrip_ms`, `client_send_timestamp_s`,
  `client_recv_timestamp_s`, `server_recv_timestamp_s`, `server_response_timestamp_s`, `timestamp`.
- `chunk_actions`: the action chunk returned (list of 7-dim actions).

**`trace.jsonl`**: one record per environment step that executed a policy action.
- `executed_action`, `action_offset_in_chunk`, `infer_start_frame`, `reward`, `done_after_step`,
  plus the identity, route, acceptance and timing fields of the request that produced the action
  (`infer_id`, `route_type`, `accepted_prefix_len`, `chunk_exec_len`, `sample_actions_ms`,
  `total_ms`, ...).

## How it was produced

- `run.py --mode reduced|full` in the Space launches the shards on Modal (`modal_app.py::run_shard`):
  one L40S container per shard, one server process per method, upstream's LIBERO client on
  localhost. Exact server and client flags for every shard are in the run's `config.json`.
- Upstream `dexmal/realtime-vla-flash@da6cecc` with the patches listed in the Space's
  `patches/README.md`; π0 `pi0_libero` (openpi); draft checkpoints `Dexmal/RealtimeVLA-Flash@77b9a6f`;
  seed 7; per-suite settings from upstream's `main_exp.json`.
- `tools/publish_episodes.py` built each archive (deterministic: sorted, fixed timestamps) and its
  manifests, and uploaded them here. The same manifests are committed in the Space's `logs/<run>/`.

## Verify

```bash
hf download causalerror/vla-flash-repro-runs --repo-type dataset --include "runs/<run_id>/*" --local-dir .
cd runs/<run_id> && tar -xzf episode_traces.tar.gz && sha256sum -c EPISODE_TRACES.sha256
```
Extract into the Space's `logs/<run_id>/` to re-run `uv run run.py --analyze-only logs/<run_id>`.

## Limitations

- One GPU type (L40S), one seed (7), released draft checkpoints only; no retraining.
- Server-side latency (`sample_actions_ms`) is measured on the server's clock; client round trips
  include local websocket overhead and are not part of the reported metric.
- The reduced run's compiled-backend rows were measured under the documented launch and are
  superseded; use them only to study the launch-path difference.
- The failed attempt is partial: it holds only the episodes that finished before the app was
  stopped (the client writes an episode's files when the episode ends), so most processes cover
  only part of their planned episodes.
- Videos: **samples only** (decision D-008). A few episode videos from a pilot run are under
  `samples/` (one per suite); all other episode videos stay on the Modal volume.

## License

The traces are released under CC BY 4.0. They were produced with upstream code (see its license)
and π0 / PaliGemma-derived weights (see their licenses); the `chunk_actions` are model outputs.
