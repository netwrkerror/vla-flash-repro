# Placeholders in the explainer

Every measured number on the page comes from `results.js`. A `null` value renders as a dashed
**TBD** chip; hovering it shows `{{KEY}}`. Paper numbers (Table 1, p. 8) and config constants
are the only numbers written into `index.html`, and `check_page.py` enforces that.

Fill `results.js` from the final `results/<mode>/report.json` of the reproduction repo. Field paths
below refer to `analysis/report.py` as of 2026-12-09 and need re-checking against the final report.
Then run `python3 -I explainer/check_page.py --allow-filled`.

Every value must come with its context: run id, mode, hardware, software versions, suites, n.

| Key | Meaning | Format | Source |
|---|---|---|---|
| `RUN_ID`, `RUN_MODE` | log folder name and `pilot`/`reduced`/`full` | text | `logs/<run>/` |
| `HARDWARE` | e.g. GPU model, as recorded | text | `env.json` |
| `SOFTWARE` | key versions (torch, triton, upstream sha) | text | `env.json` |
| `SUITES_RUN` | suites in the pooled numbers | text | run config |
| `N_EPISODES_PER_METHOD` | episodes per method behind the success rates | int | run config / report |
| `SR_<M>`, `SR_<M>_CI` | pooled success rate %, 95% Wilson CI, main shards | % / [lo, hi] | report |
| `REQ_MS_<M>` | warm per-request mean, successful episodes | ms | `per_request_ms.mean` |
| `ROUND_MS_<M>` | warm per-round mean, successful episodes | ms | `per_round_ms.mean` |
| `SPEEDUP_<M>`, `SPEEDUP_<M>_CI` | per-round speedup vs our Torch-π0, bootstrap CI | × / [lo, hi] | report ratios |
| `RATIO_FLASH_TRITON`, `_CI` | FLASH+Triton vs Triton, per round, paired shards (primary) | × / [lo, hi] | report ratios |
| `RATIO_FLASH_TRITON_REQ` | same, per request | × | report ratios |
| `RATIO_FLASH_TRITON_VS_TORCH`, `_CI` | FLASH+Triton vs Torch, per round | × / [lo, hi] | report ratios |
| `SR_DELTA_PP`, `_CI` | success FLASH+Triton minus Triton, percentage points | pp / [lo, hi] | report |
| `COST_FULL_MS_<B>` | mean warm full-route request, FLASH server | ms | `per_request_by_route.full.sample_actions_ms.mean` |
| `COST_FLASH_MS_<B>` | mean warm flash-route request (draft + verify) | ms | `per_request_by_route.draft.sample_actions_ms.mean` |
| `ACCEPT_RATE_<B>` | share of draft requests with L > 0 | 0–1 | `acceptance.accept_any` |
| `MEAN_L_<B>` | mean of min(L, 12) over drafts with **L > 0** | 1–12 | from `acceptance.L_hist` (not `mean_accepted_len`, which includes L = 0 and is uncapped) |
| `N_REQ_<B>` | draft + full requests behind the model inputs | int | report |
| `VERDICT_OVERALL`, `VERDICT_RATIO1`, `VERDICT_RATIO2`, `VERDICT_SR`, `VERDICT_REASON` | labels and one-line reason | text | `VERDICT.md` |
| `REPRO_SPACE_URL`, `REPO_URL` | public links | URL | when published |

`<M>` ∈ `TORCH`, `TRITON`, `FLASH`, `FLASH_TRITON`. `<B>` ∈ `TRITON` (FLASH+Triton row), `COMPILED`
(FLASH-π0 row). The step-5 "Triton run" / "compiled run" buttons stay disabled until all four
model inputs for that backend are set.
