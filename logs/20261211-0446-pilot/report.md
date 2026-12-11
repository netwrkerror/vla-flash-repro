# Run report: 20261211-0446-pilot

Server-side `sample_actions_ms`, warm requests only (cut-off rule in report.json `definitions`).
Not a verdict: VERDICT.md is written after the full run. Wording rule (2026-12-10): a pair
with criterion (1) not met is "not reproduced on the released code (L40S)", not "falsified".

## Frozen criteria (D-012) applied per pair

| pair | latency ratio (paired) | 95% CI | (1) latency | (1) per-task sensitivity | SR drop pp (paired) | 95% CI pp | MDE80 pp | (2) success | status |
|---|---|---|---|---|---|---|---|---|---|
| A: FLASH+Triton vs Triton | 1.8695 | [1.7881, 1.9614] | met | met | -8.33 | [-23.97, 7.3] | 22.34 | inconclusive (underpowered) | inconclusive |
| B: FLASH-pi0 vs Torch-pi0 | 1.5357 | [1.4595, 1.6149] | inconclusive | inconclusive | 0.0 | [0.0, 0.0] | 0.0 | met | inconclusive |

## Success rates (source: paired shards; Wilson 95% CI)

| method | pooled k/n | rate | Wilson 95% | per suite (rate) |
|---|---|---|---|---|
| flash_triton | 12/12 | 1.0 | [0.7575, 1.0] | 10 1.0, goal 1.0, object 1.0, spatial 1.0 |
| torch | 12/12 | 1.0 | [0.7575, 1.0] | 10 1.0, goal 1.0, object 1.0, spatial 1.0 |
| triton | 11/12 | 0.9167 | [0.6461, 0.9851] | 10 0.6667, goal 1.0, object 1.0, spatial 1.0 |
| flash | 12/12 | 1.0 | [0.7575, 1.0] | 10 1.0, goal 1.0, object 1.0, spatial 1.0 |

| pair | baseline SR | FLASH SR | drop pp | 95% CI pp | MDE (80% power) pp | MDE at p=0.94 pp |
|---|---|---|---|---|---|---|
| pair_A_triton_over_flash_triton | 0.9167 | 1.0 | -8.33 | [-23.97, 7.3] | 22.34 | 27.15 |
| pair_B_torch_over_flash | 1.0 | 1.0 | 0.0 | [0.0, 0.0] | 0.0 | 27.15 |
| ratio2_torch_over_flash_triton | 1.0 | 1.0 | 0.0 | [0.0, 0.0] | 0.0 | 27.15 |
| secondary_torch_over_triton | 1.0 | 0.9167 | 8.33 | [-7.3, 23.97] | 22.34 | 27.15 |

## Flash-path rate (FR) two ways and acceptance (Acc), vs paper Table 2 and upstream issue #4

FR round = draft requests / all requests; FR action = actions executed from draft requests / all executed
actions (issue #4: action-level matches Table 2). Acc = mean accepted L / 12 over draft requests (Table 2
definition); Acc>0 = same over accepted (L > 0) drafts only. All requests and episodes. Percent.

| method | suite | paper FR | issue #4 round | issue #4 action | block | ours FR round | ours FR action | paper Acc | ours Acc | ours Acc (L>0) | episodes | draft req |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flash_triton | libero_spatial | 68.9 | 75.6 | 69.1 | paired | 70.0 | 63.2 | 60.2 | 57.9 | 81.1 | 3 | 21 |
| flash_triton | libero_object | 86.4 | 88.1 | 86.2 | paired | 88.4 | 86.0 | 89.3 | 85.7 | 90.5 | 3 | 38 |
| flash_triton | libero_goal | 62.4 | 70.7 | 63.2 | paired | 77.4 | 74.6 | 66.9 | 89.2 | 93.1 | 3 | 24 |
| flash_triton | libero_10 | 49.6 | 61.8 | 48.8 | paired | 61.5 | 44.8 | 62.5 | 51.8 | 80.5 | 3 | 59 |
| flash_triton | pooled | - | - | - | paired | 71.0 | 62.6 | - | 68.1 | 86.4 | 12 | 142 |
| flash | libero_spatial | 71.6 | - | - | paired | 71.4 | 63.3 | 75.8 | 60.4 | 80.6 | 3 | 20 |
| flash | libero_object | 72.4 | - | - | paired | 85.4 | 83.6 | 78.1 | 88.1 | 96.4 | 3 | 35 |
| flash | libero_goal | 63.7 | - | - | paired | 79.4 | 75.1 | 81.4 | 82.1 | 85.3 | 3 | 27 |
| flash | libero_10 | 57.5 | - | - | paired | 60.2 | 42.6 | 82.4 | 50.6 | 78.5 | 3 | 59 |
| flash | pooled | - | - | - | paired | 70.1 | 61.2 | - | 67.3 | 85.5 | 12 | 141 |

## SENSITIVITY (not the frozen metric): warmup cut-off per (process, task)

| block | pair | ratio | 95% CI | rounds base/treat |
|---|---|---|---|---|
| paired | pair_A_triton_over_flash_triton | 1.8695 | [1.7881, 1.9614] | 181/162 |
| paired | pair_B_torch_over_flash | 1.5357 | [1.4595, 1.6149] | 153/149 |
| paired | ratio2_torch_over_flash_triton | 2.3789 | [2.2752, 2.4967] | 153/162 |
| paired | secondary_torch_over_triton | 1.2725 | [1.2689, 1.2765] | 153/181 |

| block | method | round mean | round p99 | req mean | req p99 | ms / executed action |
|---|---|---|---|---|---|---|
| paired | torch | 41.08 | 45.52 | 41.08 | 45.52 | 3.539 |
| paired | triton | 32.28 | 32.51 | 32.28 | 32.51 | 2.793 |
| paired | flash | 26.75 | 57.60 | 22.52 | 41.63 | 2.578 |
| paired | flash_triton | 17.27 | 40.15 | 14.57 | 32.43 | 1.646 |

## Same-GPU (paired) shards: primary

### Per server process

| suite | method | order | startup s | 1st req ms | cut-off (req) | warmup ms | warm req | req mean | req p50 | req p90 | req p99 | rounds | round mean | round p50 | round p90 | round p99 | ms/action | slow after | eps ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libero_10 | flash_triton | 0 | 20.0 | 9058.8 | 2 | 15249.0 | 94 | 17.12 | 7.70 | 32.40 | 32.43 | 73 | 22.04 | 7.78 | 40.07 | 40.16 | 2.084 | 0 | 3/3 |
| libero_10 | torch | 1 | 82.0 | 46058.2 | 2 | 48798.8 | 70 | 41.20 | 41.10 | 41.43 | 43.38 | 70 | 41.20 | 41.10 | 41.43 | 43.38 | 3.525 | 0 | 3/3 |
| libero_10 | triton | 2 | 14.0 | 2488.1 | 1 | 2488.1 | 91 | 32.38 | 32.38 | 32.44 | 32.51 | 91 | 32.38 | 32.38 | 32.44 | 32.51 | 2.744 | 0 | 2/3 |
| libero_10 | flash | 3 | 80.0 | 45665.1 | 4 | 53980.3 | 94 | 24.77 | 14.64 | 40.63 | 41.34 | 73 | 31.89 | 40.07 | 54.95 | 56.22 | 3.088 | 0 | 3/3 |
| libero_goal | flash | 0 | 94.0 | 46565.0 | 6 | 54918.7 | 28 | 19.79 | 15.24 | 40.72 | 41.51 | 27 | 20.52 | 15.21 | 40.76 | 52.90 | 2.059 | 0 | 3/3 |
| libero_goal | flash_triton | 1 | 18.0 | 12559.0 | 2 | 18735.4 | 29 | 12.72 | 7.68 | 32.08 | 32.16 | 28 | 13.18 | 7.68 | 32.14 | 37.69 | 1.171 | 0 | 3/3 |
| libero_goal | torch | 2 | 80.0 | 45179.5 | 2 | 47983.3 | 28 | 41.02 | 40.92 | 41.29 | 43.20 | 28 | 41.02 | 40.92 | 41.29 | 43.20 | 3.512 | 0 | 3/3 |
| libero_goal | triton | 3 | 16.0 | 5926.2 | 1 | 5926.2 | 29 | 32.11 | 32.10 | 32.18 | 32.20 | 29 | 32.11 | 32.10 | 32.18 | 32.20 | 2.822 | 0 | 3/3 |
| libero_object | triton | 0 | 22.0 | 12003.7 | 1 | 12003.7 | 40 | 32.21 | 32.21 | 32.27 | 32.30 | 40 | 32.21 | 32.21 | 32.27 | 32.30 | 2.832 | 0 | 3/3 |
| libero_object | flash | 1 | 82.0 | 46218.8 | 9 | 113825.6 | 32 | 19.05 | 15.63 | 38.22 | 48.25 | 30 | 20.32 | 15.63 | 40.58 | 64.03 | 1.783 | 0 | 3/3 |
| libero_object | flash_triton | 2 | 14.0 | 5521.8 | 2 | 11864.4 | 41 | 9.97 | 7.57 | 7.64 | 32.22 | 39 | 10.48 | 7.57 | 12.54 | 39.75 | 1.007 | 0 | 3/3 |
| libero_object | torch | 3 | 80.0 | 44638.8 | 2 | 47337.3 | 37 | 41.09 | 40.88 | 41.17 | 45.60 | 37 | 41.09 | 40.88 | 41.17 | 45.60 | 3.561 | 0 | 3/3 |
| libero_spatial | torch | 0 | 84.0 | 45237.9 | 2 | 48013.2 | 18 | 40.70 | 40.36 | 40.59 | 45.59 | 18 | 40.70 | 40.36 | 40.59 | 45.59 | 3.591 | 0 | 3/3 |
| libero_spatial | triton | 1 | 16.0 | 11354.9 | 1 | 11354.9 | 21 | 32.25 | 32.23 | 32.33 | 32.38 | 21 | 32.25 | 32.23 | 32.33 | 32.38 | 2.906 | 0 | 3/3 |
| libero_spatial | flash | 2 | 80.0 | 46173.0 | 5 | 53735.7 | 23 | 21.48 | 14.92 | 40.59 | 40.97 | 19 | 26.00 | 14.99 | 54.15 | 55.67 | 2.729 | 0 | 3/3 |
| libero_spatial | flash_triton | 3 | 14.0 | 5182.5 | 2 | 11272.6 | 28 | 14.67 | 7.68 | 32.17 | 32.24 | 22 | 18.66 | 7.70 | 39.82 | 39.87 | 1.984 | 0 | 3/3 |

### Pooled warm latency by method (all suites)

| method | req n | req mean | req p50 | req p90 | req p99 | round n | round mean | round p50 | round p90 | round p99 | ms / executed action (actions) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| torch | 153 | 41.08 | 40.98 | 41.38 | 45.52 | 153 | 41.08 | 40.98 | 41.38 | 45.52 | 3.539 (1776) |
| triton | 181 | 32.28 | 32.30 | 32.42 | 32.51 | 181 | 32.28 | 32.30 | 32.42 | 32.51 | 2.793 (2092) |
| flash | 177 | 22.52 | 15.30 | 40.62 | 41.63 | 149 | 26.75 | 15.53 | 54.83 | 57.60 | 2.578 (1546) |
| flash_triton | 192 | 14.57 | 7.68 | 32.35 | 32.43 | 162 | 17.27 | 7.68 | 39.97 | 40.15 | 1.646 (1700) |

### Acceptance (all draft requests)

| method | draft | n | P(L>0) | P(L=12) | mean L | L histogram |
|---|---|---|---|---|---|---|
| flash | compiled (fp32 draft) | 141 | 0.7872 | 0.5957 | 8.078 | {'0': 30, '1': 4, '2': 5, '3': 2, '4': 1, '5': 3, '6': 5, '8': 3, '9': 2, '10': 2, '12': 84} |
| flash_triton | triton (bf16 draft) | 142 | 0.7887 | 0.6197 | 8.176 | {'0': 30, '1': 6, '2': 1, '3': 3, '4': 3, '5': 2, '6': 5, '8': 1, '9': 2, '10': 1, '12': 88} |

### Draft / full latency ratio (warm, pooled)

| method | n draft | n full | ratio (sample_actions_ms) | 95% CI (request-level) | ratio (total_ms) | n >= 20 both |
|---|---|---|---|---|---|---|
| flash | 125 | 52 | 0.3663 | [0.3615, 0.3705] | 0.3556 | True |
| flash_triton | 138 | 54 | 0.2365 | [0.2361, 0.2369] | 0.2245 | True |

### Where the time goes: warm mean per upstream stage timer (ms)

| method | route | n | encoder | prefill | draft | verify | full | total_ms | sample_actions_ms |
|---|---|---|---|---|---|---|---|---|---|
| flash_triton | draft | 138 | 4.153 | 0.0 | 0.962 | 2.06 | 0.0 | 7.174 | 7.637 |
| flash_triton | full | 54 | 4.098 | 15.086 | 0.0 | 0.0 | 12.776 | 31.96 | 32.292 |
| torch | full | 153 | 7.384 | 14.09 | 0.0 | 0.0 | 18.685 | 40.159 | 41.081 |
| triton | full | 181 | 4.106 | 15.101 | 0.0 | 0.0 | 12.718 | 31.925 | 32.284 |
| flash | draft | 125 | 7.327 | 0.0 | 2.079 | 4.716 | 0.0 | 14.122 | 14.931 |
| flash | full | 52 | 7.049 | 14.056 | 0.0 | 0.0 | 18.605 | 39.71 | 40.758 |

### Compile cache reuse (vs smoke cold, libero_spatial, no cache)

| suite | method | order | startup s | 1st req ms | warmup ms | warmup / smoke cold | new cache files |
|---|---|---|---|---|---|---|---|
| libero_10 | flash_triton | 0 | 20.0 | 9058.8 | 15249.0 | 0.6248 | {'/tmp/cache/inductor': 4, '/tmp/cache/triton': 140} |
| libero_10 | torch | 1 | 82.0 | 46058.2 | 48798.8 | 0.0622 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | triton | 2 | 14.0 | 2488.1 | 2488.1 | 0.1019 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | flash | 3 | 80.0 | 45665.1 | 53980.3 | 0.0689 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash | 0 | 94.0 | 46565.0 | 54918.7 | 0.07 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash_triton | 1 | 18.0 | 12559.0 | 18735.4 | 0.7676 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 168} |
| libero_goal | torch | 2 | 80.0 | 45179.5 | 47983.3 | 0.0612 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | triton | 3 | 16.0 | 5926.2 | 5926.2 | 0.2428 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_object | triton | 0 | 22.0 | 12003.7 | 12003.7 | 0.4918 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 91} |
| libero_object | flash | 1 | 82.0 | 46218.8 | 113825.6 | 0.1452 | {'/tmp/cache/inductor': 132, '/tmp/cache/triton': 1333} |
| libero_object | flash_triton | 2 | 14.0 | 5521.8 | 11864.4 | 0.4861 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 84} |
| libero_object | torch | 3 | 80.0 | 44638.8 | 47337.3 | 0.0604 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | torch | 0 | 84.0 | 45237.9 | 48013.2 | 0.0612 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | triton | 1 | 16.0 | 11354.9 | 11354.9 | 0.4652 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | flash | 2 | 80.0 | 46173.0 | 53735.7 | 0.0685 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | flash_triton | 3 | 14.0 | 5182.5 | 11272.6 | 0.4619 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |

### Latency pairs, pooled per round

| pair | ratio | 95% CI (episode bootstrap, stratified by suite) | episodes base/treat | rounds base/treat |
|---|---|---|---|---|
| pair_A_triton_over_flash_triton | 1.8695 | [1.7881, 1.9614] | 12/12 | 181/162 |
| pair_B_torch_over_flash | 1.5357 | [1.4595, 1.6149] | 12/12 | 153/149 |
| ratio2_torch_over_flash_triton | 2.3789 | [2.2752, 2.4967] | 12/12 | 153/162 |
| secondary_torch_over_triton | 1.2725 | [1.2689, 1.2765] | 12/12 | 153/181 |

### Upstream analyzer metrics (analyze_sweep.py @ da6cecc, reimplemented; successful episodes; warmup per task)

| method | warmup eps/task | SR mean | infer_latency_mean_ms | effective_infer_latency_mean_ms | ms/action | FR action | FR round | Acc % |
|---|---|---|---|---|---|---|---|---|
| flash_triton | 0 | 1.0000 | 357.16 | 411.93 | 39.504 | 0.672 | 0.743 | 71.9 |
| flash_triton | 3 | 1.0000 | 0.00 | 0.00 | 0.000 | 0.672 | 0.743 | 71.9 |
| torch | 0 | 1.0000 | 1423.67 | 1511.40 | 130.872 | 0.000 | 0.000 | 0.0 |
| torch | 3 | 1.0000 | 0.00 | 0.00 | 0.000 | 0.000 | 0.000 | 0.0 |
| triton | 0 | 0.9167 | 291.84 | 295.81 | 26.177 | 0.000 | 0.000 | 0.0 |
| triton | 3 | 0.9167 | 0.00 | 0.00 | 0.000 | 0.000 | 0.000 | 0.0 |
| flash | 0 | 1.0000 | 1561.87 | 1945.38 | 183.224 | 0.661 | 0.741 | 70.9 |
| flash | 3 | 1.0000 | 0.00 | 0.00 | 0.000 | 0.661 | 0.741 | 70.9 |

| pair | warmup eps/task | ratio of infer_latency_mean_ms | ratio of effective_infer_latency_mean_ms |
|---|---|---|---|
| pair_A_triton_over_flash_triton | 0 | 0.8171 | 0.7181 |
| pair_A_triton_over_flash_triton | 3 | None | None |
| pair_B_torch_over_flash | 0 | 0.9115 | 0.7769 |
| pair_B_torch_over_flash | 3 | None | None |
| ratio2_torch_over_flash_triton | 0 | 3.9861 | 3.669 |
| ratio2_torch_over_flash_triton | 3 | None | None |
| secondary_torch_over_triton | 0 | 4.8782 | 5.1094 |
| secondary_torch_over_triton | 3 | None | None |

### Per-suite per-round mean ratios

- libero_10: triton/flash_triton = 1.469, torch/flash_triton = 1.869
- libero_goal: triton/flash_triton = 2.436, torch/flash_triton = 3.112
- libero_object: triton/flash_triton = 3.073, torch/flash_triton = 3.921
- libero_spatial: triton/flash_triton = 1.728, torch/flash_triton = 2.181

## Shards and cost

| shard | container s | est $ | error |
|---|---|---|---|
| paired__libero_spatial | 391.8 | 0.265 |  |
| paired__libero_object | 471.3 | 0.319 |  |
| paired__libero_goal | 413.7 | 0.280 |  |
| paired__libero_10 | 441.0 | 0.298 |  |

Estimated from container time: $1.162. Billing snapshots: billing_before.txt / billing_after.txt (billing can lag).
