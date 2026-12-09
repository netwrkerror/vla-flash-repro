# Run report: 20261209-1449-pilot

Server-side `sample_actions_ms`, warm requests only (cut-off rule in report.json `definitions`).
Pilot numbers carry no verdict.

## Per server process

| suite | method | order | startup s | 1st req ms | cut-off (req) | warmup ms | warm req | req mean | req p50 | req p90 | req p99 | rounds | round mean | round p50 | round p90 | round p99 | ms/action | slow after | eps ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libero_10 | flash_triton | 0 | 40.0 | 10311.4 | 2 | 17248.1 | 136 | 17.08 | 7.74 | 31.44 | 31.52 | 106 | 21.91 | 31.27 | 39.09 | 39.22 | 2.272 | 0 | 2/3 |
| libero_10 | torch | 1 | 136.1 | 52147.2 | 2 | 54838.4 | 67 | 39.74 | 39.68 | 40.52 | 43.58 | 67 | 39.74 | 39.68 | 40.52 | 43.58 | 3.401 | 0 | 3/3 |
| libero_10 | triton | 2 | 18.0 | 2999.9 | 1 | 2999.9 | 71 | 31.32 | 31.29 | 31.43 | 31.52 | 71 | 31.32 | 31.29 | 31.43 | 31.52 | 2.679 | 0 | 3/3 |
| libero_10 | flash | 3 | 96.1 | 50805.1 | 4 | 60469.6 | 89 | 34.35 | 31.44 | 40.83 | 41.75 | 73 | 41.88 | 32.21 | 71.43 | 73.01 | 4.076 | 0 | 3/3 |
| libero_goal | flash | 0 | 100.1 | 64629.7 | 6 | 74346.2 | 30 | 41.93 | 40.65 | 45.74 | 46.24 | 29 | 43.38 | 41.44 | 45.82 | 69.14 | 4.221 | 0 | 3/3 |
| libero_goal | flash_triton | 1 | 20.0 | 12764.2 | 2 | 20150.6 | 36 | 13.12 | 7.92 | 31.38 | 31.64 | 34 | 13.89 | 7.93 | 31.40 | 39.31 | 1.418 | 0 | 3/3 |
| libero_goal | torch | 2 | 94.0 | 61068.7 | 2 | 64232.4 | 43 | 40.48 | 40.38 | 40.82 | 42.99 | 43 | 40.48 | 40.38 | 40.82 | 42.99 | 3.393 | 0 | 2/3 |
| libero_goal | triton | 3 | 20.0 | 5407.2 | 1 | 5407.2 | 48 | 31.48 | 31.47 | 31.58 | 31.65 | 48 | 31.48 | 31.47 | 31.58 | 31.65 | 2.723 | 0 | 2/3 |
| libero_object | triton | 0 | 22.0 | 13526.7 | 1 | 13526.7 | 40 | 31.18 | 31.17 | 31.25 | 31.36 | 40 | 31.18 | 31.17 | 31.25 | 31.36 | 2.670 | 0 | 3/3 |
| libero_object | flash | 1 | 98.0 | 65793.3 | 8 | 159985.3 | 32 | 42.60 | 41.90 | 45.65 | 47.30 | 30 | 45.44 | 42.37 | 46.75 | 84.27 | 4.021 | 0 | 3/3 |
| libero_object | flash_triton | 2 | 20.0 | 5883.5 | 2 | 13621.7 | 40 | 10.76 | 7.85 | 31.09 | 31.18 | 37 | 11.63 | 7.85 | 31.17 | 38.95 | 1.121 | 0 | 3/3 |
| libero_object | torch | 3 | 96.1 | 67545.1 | 2 | 70955.4 | 34 | 41.08 | 40.83 | 41.51 | 44.58 | 34 | 41.08 | 40.83 | 41.51 | 44.58 | 3.500 | 0 | 3/3 |
| libero_spatial | torch | 0 | 102.1 | 52394.2 | 2 | 55202.3 | 18 | 40.31 | 40.07 | 40.61 | 43.73 | 18 | 40.31 | 40.07 | 40.61 | 43.73 | 3.610 | 0 | 3/3 |
| libero_spatial | triton | 1 | 20.0 | 12984.6 | 1 | 12984.6 | 20 | 31.41 | 31.42 | 31.48 | 31.50 | 20 | 31.41 | 31.42 | 31.48 | 31.50 | 2.817 | 0 | 3/3 |
| libero_spatial | flash | 2 | 98.1 | 51078.8 | 5 | 59768.1 | 24 | 32.93 | 30.02 | 40.38 | 40.54 | 19 | 41.60 | 30.55 | 70.23 | 70.26 | 4.295 | 0 | 3/3 |
| libero_spatial | flash_triton | 3 | 20.0 | 6966.5 | 2 | 13843.0 | 26 | 14.06 | 7.74 | 31.29 | 31.32 | 21 | 17.40 | 7.76 | 38.91 | 39.01 | 1.749 | 0 | 3/3 |

## Pooled warm latency by method (all suites)

| method | req n | req mean | req p50 | req p90 | req p99 | round n | round mean | round p50 | round p90 | round p99 | ms / executed action (actions) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| torch | 162 | 40.28 | 40.26 | 41.07 | 44.76 | 162 | 40.28 | 40.26 | 41.07 | 44.76 | 3.442 (1896) |
| triton | 179 | 31.34 | 31.36 | 31.50 | 31.64 | 179 | 31.34 | 31.36 | 31.50 | 31.64 | 2.704 (2075) |
| flash | 175 | 36.96 | 39.97 | 43.64 | 46.47 | 151 | 42.84 | 40.53 | 70.23 | 79.28 | 4.117 (1571) |
| flash_triton | 238 | 15.09 | 7.83 | 31.39 | 31.51 | 198 | 18.13 | 7.88 | 39.05 | 39.23 | 1.843 (1948) |

## Acceptance (all draft requests)

| method | draft | n | P(L>0) | P(L=12) | mean L | L histogram |
|---|---|---|---|---|---|---|
| flash | compiled (fp32 draft) | 138 | 0.8116 | 0.5942 | 8.377 | {'0': 26, '1': 4, '2': 1, '3': 5, '4': 2, '6': 4, '7': 4, '8': 4, '9': 3, '10': 1, '11': 2, '12': 82} |
| flash_triton | triton (bf16 draft) | 168 | 0.7619 | 0.4405 | 6.839 | {'0': 40, '1': 10, '2': 5, '3': 3, '4': 4, '5': 7, '6': 13, '7': 4, '8': 2, '9': 3, '10': 1, '11': 2, '12': 74} |

## Draft / full latency ratio (warm, pooled)

| method | n draft | n full | ratio (sample_actions_ms) | 95% CI (request-level) | ratio (total_ms) | n >= 20 both |
|---|---|---|---|---|---|---|
| flash | 123 | 52 | 0.8762 | [0.8489, 0.9039] | 0.875 | True |
| flash_triton | 164 | 74 | 0.2469 | [0.2463, 0.2475] | 0.2335 | True |

## Where the time goes: warm mean per upstream stage timer (ms)

| method | route | n | encoder | prefill | draft | verify | full | total_ms | sample_actions_ms |
|---|---|---|---|---|---|---|---|---|---|
| flash_triton | draft | 164 | 4.17 | 0.0 | 0.979 | 2.085 | 0.0 | 7.234 | 7.743 |
| flash_triton | full | 74 | 4.103 | 14.092 | 0.0 | 0.0 | 12.79 | 30.985 | 31.359 |
| torch | full | 162 | 7.521 | 13.766 | 0.0 | 0.0 | 17.92 | 39.208 | 40.281 |
| triton | full | 179 | 4.117 | 14.118 | 0.0 | 0.0 | 12.68 | 30.914 | 31.342 |
| flash | draft | 123 | 7.718 | 0.0 | 2.087 | 24.674 | 0.0 | 34.479 | 35.473 |
| flash | full | 52 | 7.451 | 13.879 | 0.0 | 0.0 | 18.073 | 39.403 | 40.486 |

## Compile cache reuse (vs smoke cold, libero_spatial, no cache)

| suite | method | order | startup s | 1st req ms | warmup ms | warmup / smoke cold | new cache files |
|---|---|---|---|---|---|---|---|
| libero_10 | flash_triton | 0 | 40.0 | 10311.4 | 17248.1 | 0.7067 | {'/tmp/cache/inductor': 4, '/tmp/cache/triton': 140} |
| libero_10 | torch | 1 | 136.1 | 52147.2 | 54838.4 | 0.0699 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | triton | 2 | 18.0 | 2999.9 | 2999.9 | 0.1229 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | flash | 3 | 96.1 | 50805.1 | 60469.6 | 0.0771 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash | 0 | 100.1 | 64629.7 | 74346.2 | 0.0948 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash_triton | 1 | 20.0 | 12764.2 | 20150.6 | 0.8256 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 168} |
| libero_goal | torch | 2 | 94.0 | 61068.7 | 64232.4 | 0.0819 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | triton | 3 | 20.0 | 5407.2 | 5407.2 | 0.2215 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_object | triton | 0 | 22.0 | 13526.7 | 13526.7 | 0.5542 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 91} |
| libero_object | flash | 1 | 98.0 | 65793.3 | 159985.3 | 0.2041 | {'/tmp/cache/inductor': 94, '/tmp/cache/triton': 1172} |
| libero_object | flash_triton | 2 | 20.0 | 5883.5 | 13621.7 | 0.5581 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 84} |
| libero_object | torch | 3 | 96.1 | 67545.1 | 70955.4 | 0.0905 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | torch | 0 | 102.1 | 52394.2 | 55202.3 | 0.0704 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | triton | 1 | 20.0 | 12984.6 | 12984.6 | 0.532 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | flash | 2 | 98.1 | 51078.8 | 59768.1 | 0.0762 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | flash_triton | 3 | 20.0 | 6966.5 | 13843.0 | 0.5672 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |

## Frozen-criteria pairs, pooled per-round (pilot: indicative, no verdict)

| pair | ratio | 95% CI (episode bootstrap, stratified by suite) | episodes base/treat | rounds base/treat |
|---|---|---|---|---|
| pair_A_triton_over_flash_triton | 1.7284 | [1.5498, 1.9771] | 12/12 | 179/198 |
| pair_B_torch_over_flash | 0.9403 | [0.9231, 0.9582] | 12/12 | 162/151 |
| ratio2_torch_over_flash_triton | 2.2214 | [1.992, 2.543] | 12/12 | 162/198 |

## Paired per-round mean ratios (same container; indicative only)

- libero_10: triton/flash_triton = 1.43, torch/flash_triton = 1.814
- libero_goal: triton/flash_triton = 2.267, torch/flash_triton = 2.915
- libero_object: triton/flash_triton = 2.681, torch/flash_triton = 3.532
- libero_spatial: triton/flash_triton = 1.805, torch/flash_triton = 2.316

## Shards and cost

| shard | container s | est $ | error |
|---|---|---|---|
| paired__libero_spatial | 468.9 | 0.317 |  |
| paired__libero_object | 603.7 | 0.408 |  |
| paired__libero_goal | 498.1 | 0.337 |  |
| paired__libero_10 | 618.3 | 0.418 |  |

Estimated from container time: $1.48. Billing snapshots: billing_before.txt / billing_after.txt (billing can lag).
