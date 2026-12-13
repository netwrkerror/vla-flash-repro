# Results keys in the explainer

Every measured number on the page comes from `results.js`. A `null` value renders as a dashed
**TBD** chip; hovering any value shows its `{{KEY}}`. Paper numbers (Table 1, p. 8) and config
constants are the only numbers written into `index.html`, and `check_page.py` enforces that
(`python3 -I explainer/check_page.py --allow-filled`).

**Filled 2026-12-10** from the reproduction repo's full run `20261210-1809-full`:
`results/full/20261210-1809-full/explainer.json` and `report.md`. Headline numbers match
`VERDICT.md` and the README's "Results (full run)" exactly; precision follows the source.

"Same-GPU" = paired shards (one container per suite runs all four methods; tasks 0 and 5 × 50
trials; 400 episodes per method). "Per-method containers" = main shards (10 tasks × 50 trials per
suite; 2,000 episodes per method).

| Keys | Meaning | Source |
|---|---|---|
| `RUN_ID`, `RUN_MODE`, `HARDWARE`, `SOFTWARE`, `SUITES_RUN` | run context | VERDICT.md, README |
| `N_EPISODES_SR`, `N_EPISODES_LATENCY` | episodes per method behind success rates / latency | VERDICT.md |
| `SR_<M>`, `SR_<M>_CI` | success %, per-method containers, Wilson 95% CI | report.md "Success rates" |
| `LAT_MS_<M>`, `SPEEDUP_<M>` | upstream analyzer `effective_infer_latency_mean_ms`, 3 warmup eps/task, same-GPU; speedup vs our Torch-π0 | README Table 1 side by side |
| `ROUND_MS_<M>`, `ROUND_P99_MS_<M>`, `ROUND_P50_MS_<M>` | frozen rule, per replanning round, same-GPU | report.md "Pooled warm latency by method" (paired) |
| `REQ_MS_<M>`, `ACT_MS_<M>` | frozen rule, per request / ms per executed action, same-GPU | explainer.json |
| `PAIR_A_*`, `PAIR_B_*`, `RATIO2_*` (`_FROZEN`, `_PERTASK`, `_UPSTREAM`, `_CI`) | ratios the verdict uses | VERDICT.md, README "pairs the verdict uses" |
| `PAIR_B_DOC_LAUNCH`, `_CI` | pair B with upstream's documented launch (reduced run, same-GPU) | VERDICT.md |
| `SR_DROP_A_PP`, `SR_DROP_B_PP`, `_CI`, `SR_MDE80_PP` | success-rate drop baseline − FLASH; 80%-power detectable drop | VERDICT.md, README |
| `REJECT_PCT_FLASH`, `REJECT_K_FLASH`, `DRAFT_N_FLASH` | FLASH-π0 drafts with L = 0 (tail-latency finding) | README Finding 2 |
| `SETUP_*` | Triton per-task setup: first request of each new task, n = 40 per method | `per_task_setup.md`, README Finding 3 |
| `COST_FULL_MS_<B>`, `COST_FLASH_MS_<B>` | warm full / draft request mean (`sample_actions_ms`), same-GPU | explainer.json `route_costs_ms` |
| `ACCEPT_RATE_<B>` | P(L > 0) over all draft requests | explainer.json `acceptance.P_L_gt_0` |
| `MEAN_L_<B>` | mean of min(L, 12) over drafts with **L > 0** | computed from explainer.json `acceptance.L_hist` (not `mean_L`, which includes L = 0) |
| `N_REQ_<B>` | warm requests behind the route costs (draft + full) | explainer.json `route_costs_ms.*.n` |
| `ROUNDS_N_<B>`, `FORCED_K_<B>`, `FORCED_START_<B>`, `FORCED_PERIODIC_<B>`, `FORCED_OTHER_<B>` | rounds and rounds forced onto the full route (episode start, periodic refresh, other), same-GPU, all 400 episodes | `python3 -I explainer/forced_share.py <run>/remote/<run>/shards` |
| `FULL_N_<M>`, `FULL_SETUP_K`, `FULL_MS_NOSETUP_<M>` | warm full requests on the Triton-π0 / FLASH+Triton-π0 servers: count, per-task setup requests among them (per server), mean `sample_actions_ms` without those, same-GPU | `python3 -I explainer/full_cost_gap.py <run>/remote/<run>/shards` |
| `ROUND_PT_MS_<M>` | per-task view (warmup cut per process and task), per-round mean, same-GPU | README "Latency by method" |
| `VERDICT_*` | labels and reason | VERDICT.md |
| `SAMPLES_*` | sample videos: pilot run `20261211-0446-pilot`, FLASH+Triton-π0, one success per suite | dataset `causalerror/vla-flash-repro-runs@0309935` |
| `REPRO_SPACE_URL`, `REPO_URL` | public links (set 2026-12-11; not yet checked as live) | the reproduction Space and repository |

`<M>` ∈ `TORCH`, `TRITON`, `FLASH`, `FLASH_TRITON`. `<B>` ∈ `TRITON` (FLASH+Triton-π0 row) and
`COMPILED` (FLASH-π0 row).

In step 5 the page shows values derived by arithmetic from these keys, labelled "frozen" and
"per-task": 12 × `ACT_MS_*` (ms per 12 executed actions), and baseline ÷ FLASH for each metric.
The per-round ones equal the verdict's pair A: frozen 35.79 / 21.21 = 1.687, per-task
31.86 / 16.47 = 1.934. The model's forced share is f = `FORCED_K_<B>` / `ROUNDS_N_<B>`.
