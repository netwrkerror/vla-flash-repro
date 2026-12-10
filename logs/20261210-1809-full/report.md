# Run report: 20261210-1809-full

Server-side `sample_actions_ms`, warm requests only (cut-off rule in report.json `definitions`).
Not a verdict: VERDICT.md is written after the full run. Wording rule (2026-12-10): a pair
with criterion (1) not met is "not reproduced on the released code (L40S)", not "falsified".

## Frozen criteria (D-012) applied per pair

| pair | latency ratio (paired) | 95% CI | (1) latency | (1) per-task sensitivity | SR drop pp (main) | 95% CI pp | MDE80 pp | (2) success | status |
|---|---|---|---|---|---|---|---|---|---|
| A: FLASH+Triton vs Triton | 1.6872 | [1.3056, 2.1767] | inconclusive | met | 0.5 | [-1.04, 2.04] | 2.21 | inconclusive (underpowered) | inconclusive (D-014: frozen (1) inconclusive, per-task sensitivity (1) met) |
| B: FLASH-pi0 vs Torch-pi0 | 1.5631 | [1.5056, 1.611] | met | met | 0.4 | [-1.08, 1.88] | 2.12 | met | consistent with the claim |

## Success rates (source: main shards; Wilson 95% CI)

| method | pooled k/n | rate | Wilson 95% | per suite (rate) |
|---|---|---|---|---|
| flash | 1874/2000 | 0.937 | [0.9255, 0.9468] | 10 0.856, goal 0.922, object 0.99, spatial 0.98 |
| flash_triton | 1862/2000 | 0.931 | [0.919, 0.9413] | 10 0.842, goal 0.922, object 0.984, spatial 0.976 |
| torch | 1882/2000 | 0.941 | [0.9298, 0.9505] | 10 0.866, goal 0.95, object 0.982, spatial 0.966 |
| triton | 1872/2000 | 0.936 | [0.9244, 0.9459] | 10 0.874, goal 0.95, object 0.98, spatial 0.94 |

| pair | baseline SR | FLASH SR | drop pp | 95% CI pp | MDE (80% power) pp | MDE at p=0.94 pp |
|---|---|---|---|---|---|---|
| pair_A_triton_over_flash_triton | 0.936 | 0.931 | 0.5 | [-1.04, 2.04] | 2.21 | 2.1 |
| pair_B_torch_over_flash | 0.941 | 0.937 | 0.4 | [-1.08, 1.88] | 2.12 | 2.1 |
| ratio2_torch_over_flash_triton | 0.941 | 0.931 | 1.0 | [-0.52, 2.52] | 2.17 | 2.1 |
| secondary_torch_over_triton | 0.941 | 0.936 | 0.5 | [-0.99, 1.99] | 2.13 | 2.1 |

## Flash-path rate (FR) two ways and acceptance (Acc), vs paper Table 2 and upstream issue #4

FR round = draft requests / all requests; FR action = actions executed from draft requests / all executed
actions (issue #4: action-level matches Table 2). Acc = mean accepted L / 12 over draft requests (Table 2
definition); Acc>0 = same over accepted (L > 0) drafts only. All requests and episodes. Percent.

| method | suite | paper FR | issue #4 round | issue #4 action | block | ours FR round | ours FR action | paper Acc | ours Acc | ours Acc (L>0) | episodes | draft req |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flash_triton | libero_spatial | 68.9 | 75.6 | 69.1 | paired | 71.5 | 60.9 | 60.2 | 53.7 | 74.4 | 100 | 830 |
| flash_triton | libero_spatial | 68.9 | 75.6 | 69.1 | main | 75.8 | 67.4 | 60.2 | 57.5 | 74.2 | 500 | 5288 |
| flash_triton | libero_object | 86.4 | 88.1 | 86.2 | paired | 88.7 | 86.7 | 89.3 | 85.7 | 89.5 | 100 | 1185 |
| flash_triton | libero_object | 86.4 | 88.1 | 86.2 | main | 87.9 | 85.2 | 89.3 | 81.2 | 86.0 | 500 | 6132 |
| flash_triton | libero_goal | 62.4 | 70.7 | 63.2 | paired | 76.3 | 65.4 | 66.9 | 57.3 | 60.7 | 100 | 1655 |
| flash_triton | libero_goal | 62.4 | 70.7 | 63.2 | main | 70.8 | 59.4 | 66.9 | 57.9 | 72.2 | 500 | 5563 |
| flash_triton | libero_10 | 49.6 | 61.8 | 48.8 | paired | 61.6 | 43.2 | 62.5 | 47.7 | 66.7 | 100 | 2081 |
| flash_triton | libero_10 | 49.6 | 61.8 | 48.8 | main | 61.0 | 44.4 | 62.5 | 50.9 | 72.0 | 500 | 10983 |
| flash_triton | pooled | - | - | - | paired | 71.5 | 60.1 | - | 59.2 | 71.1 | 400 | 5751 |
| flash_triton | pooled | - | - | - | main | 70.2 | 59.2 | - | 60.2 | 76.1 | 2000 | 27966 |
| flash | libero_spatial | 71.6 | - | - | paired | 70.9 | 59.0 | 75.8 | 51.2 | 72.6 | 100 | 869 |
| flash | libero_spatial | 71.6 | - | - | main | 75.5 | 67.7 | 75.8 | 58.9 | 76.1 | 500 | 5117 |
| flash | libero_object | 72.4 | - | - | paired | 88.7 | 86.7 | 78.1 | 85.4 | 89.1 | 100 | 1174 |
| flash | libero_object | 72.4 | - | - | main | 87.8 | 85.4 | 78.1 | 83.5 | 88.4 | 500 | 5956 |
| flash | libero_goal | 63.7 | - | - | paired | 75.3 | 64.7 | 81.4 | 58.7 | 63.4 | 100 | 1551 |
| flash | libero_goal | 63.7 | - | - | main | 71.0 | 60.0 | 81.4 | 58.6 | 73.1 | 500 | 5504 |
| flash | libero_10 | 57.5 | - | - | paired | 61.0 | 42.3 | 82.4 | 47.1 | 68.4 | 100 | 2018 |
| flash | libero_10 | 57.5 | - | - | main | 61.3 | 45.7 | 82.4 | 52.9 | 73.3 | 500 | 10690 |
| flash | pooled | - | - | - | paired | 70.9 | 59.3 | - | 59.0 | 72.5 | 400 | 5612 |
| flash | pooled | - | - | - | main | 70.3 | 60.1 | - | 61.9 | 77.7 | 2000 | 27267 |

## SENSITIVITY (not the frozen metric): warmup cut-off per (process, task)

| block | pair | ratio | 95% CI | rounds base/treat |
|---|---|---|---|---|
| paired | pair_A_triton_over_flash_triton | 1.9341 | [1.8855, 1.9841] | 5489/7062 |
| paired | pair_B_torch_over_flash | 1.5631 | [1.5056, 1.611] | 5547/6851 |
| paired | ratio2_torch_over_flash_triton | 2.4381 | [2.3767, 2.501] | 5547/7062 |
| paired | secondary_torch_over_triton | 1.2606 | [1.2591, 1.2621] | 5547/5489 |
| main | pair_A_triton_over_flash_triton | 1.8334 | [1.8122, 1.855] | 28343/33899 |
| main | pair_B_torch_over_flash | 1.538 | [1.5233, 1.5527] | 28517/33193 |
| main | ratio2_torch_over_flash_triton | 2.3768 | [2.3492, 2.4048] | 28517/33899 |
| main | secondary_torch_over_triton | 1.2964 | [1.2955, 1.2975] | 28517/28343 |

| block | method | round mean | round p99 | req mean | req p99 | ms / executed action |
|---|---|---|---|---|---|---|
| paired | torch | 40.17 | 41.99 | 40.17 | 41.99 | 3.461 |
| paired | triton | 31.86 | 32.51 | 31.86 | 32.51 | 2.751 |
| paired | flash | 25.70 | 56.31 | 22.29 | 41.41 | 2.702 |
| paired | flash_triton | 16.47 | 40.05 | 14.49 | 32.39 | 1.760 |
| main | torch | 41.45 | 43.75 | 41.45 | 43.75 | 3.570 |
| main | triton | 31.97 | 32.52 | 31.97 | 32.52 | 2.753 |
| main | flash | 26.95 | 58.48 | 23.09 | 42.98 | 2.715 |
| main | flash_triton | 17.44 | 39.93 | 14.87 | 32.35 | 1.774 |

## Same-GPU (paired) shards: primary

### Per server process

| suite | method | order | startup s | 1st req ms | cut-off (req) | warmup ms | warm req | req mean | req p50 | req p90 | req p99 | rounds | round mean | round p50 | round p90 | round p99 | ms/action | slow after | eps ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libero_10 | flash_triton | 0 | 20.0 | 10468.8 | 2 | 17590.9 | 3375 | 19.61 | 7.72 | 31.47 | 31.59 | 2782 | 23.80 | 7.78 | 39.05 | 39.32 | 2.457 | 2 | 85/100 |
| libero_10 | torch | 1 | 102.1 | 53701.1 | 2 | 55988.6 | 2247 | 39.30 | 39.09 | 40.26 | 41.16 | 2247 | 39.30 | 39.09 | 40.26 | 41.16 | 3.342 | 0 | 88/100 |
| libero_10 | triton | 2 | 20.0 | 2670.2 | 1 | 2670.2 | 2143 | 32.67 | 31.38 | 31.45 | 31.54 | 2143 | 32.67 | 31.38 | 31.45 | 31.54 | 2.791 | 1 | 92/100 |
| libero_10 | flash | 3 | 98.1 | 51574.5 | 4 | 59400.7 | 3302 | 23.60 | 13.91 | 39.57 | 41.07 | 2674 | 29.14 | 15.12 | 52.38 | 55.21 | 2.956 | 0 | 86/100 |
| libero_goal | flash | 0 | 86.0 | 45866.8 | 6 | 53877.1 | 2055 | 21.57 | 15.30 | 40.99 | 41.84 | 1941 | 22.83 | 15.32 | 41.28 | 56.57 | 2.684 | 0 | 91/100 |
| libero_goal | flash_triton | 1 | 18.0 | 12408.7 | 2 | 18646.3 | 2167 | 18.69 | 7.68 | 32.11 | 32.25 | 2076 | 19.51 | 7.68 | 32.14 | 39.89 | 2.378 | 2 | 86/100 |
| libero_goal | torch | 2 | 82.0 | 45363.3 | 2 | 48292.2 | 1264 | 40.71 | 40.57 | 41.38 | 42.74 | 1264 | 40.71 | 40.57 | 41.38 | 42.74 | 3.522 | 0 | 93/100 |
| libero_goal | triton | 3 | 16.0 | 5754.9 | 1 | 5754.9 | 1253 | 36.64 | 32.02 | 32.16 | 32.26 | 1253 | 36.64 | 32.02 | 32.16 | 32.26 | 3.158 | 1 | 96/100 |
| libero_object | triton | 0 | 16.0 | 11566.8 | 1 | 11566.8 | 1261 | 34.48 | 32.23 | 32.30 | 32.37 | 1261 | 34.48 | 32.23 | 32.30 | 32.37 | 2.986 | 1 | 96/100 |
| libero_object | flash | 1 | 82.0 | 45315.2 | 3 | 110681.6 | 1320 | 20.15 | 15.49 | 40.13 | 41.13 | 1271 | 20.92 | 15.49 | 40.50 | 56.45 | 2.001 | 1 | 100/100 |
| libero_object | flash_triton | 2 | 14.0 | 5720.0 | 2 | 11940.1 | 1334 | 12.74 | 7.55 | 32.16 | 32.29 | 1283 | 13.25 | 7.56 | 32.21 | 39.77 | 1.262 | 1 | 100/100 |
| libero_object | torch | 3 | 82.0 | 45136.6 | 2 | 47724.1 | 1231 | 40.90 | 40.85 | 41.32 | 42.21 | 1231 | 40.90 | 40.85 | 41.32 | 42.21 | 3.534 | 0 | 96/100 |
| libero_spatial | torch | 0 | 84.1 | 45608.1 | 2 | 48388.8 | 805 | 40.62 | 40.48 | 40.97 | 41.73 | 805 | 40.62 | 40.48 | 40.97 | 41.73 | 3.596 | 1 | 96/100 |
| libero_spatial | triton | 1 | 16.0 | 10927.6 | 1 | 10927.6 | 836 | 44.48 | 32.39 | 32.48 | 32.63 | 836 | 44.48 | 32.39 | 32.48 | 32.63 | 3.937 | 1 | 96/100 |
| libero_spatial | flash | 2 | 126.1 | 45396.7 | 5 | 53716.6 | 1220 | 22.31 | 15.15 | 40.55 | 41.21 | 965 | 28.21 | 15.19 | 55.30 | 56.29 | 3.026 | 0 | 96/100 |
| libero_spatial | flash_triton | 3 | 164.1 | 15207.8 | 2 | 21311.5 | 1159 | 22.64 | 7.70 | 32.36 | 32.50 | 928 | 28.28 | 7.72 | 40.03 | 40.23 | 2.998 | 2 | 98/100 |

### Pooled warm latency by method (all suites)

| method | req n | req mean | req p50 | req p90 | req p99 | round n | round mean | round p50 | round p90 | round p99 | ms / executed action (actions) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| torch | 5547 | 40.17 | 40.37 | 41.15 | 41.99 | 5547 | 40.17 | 40.37 | 41.15 | 41.99 | 3.461 (64371) |
| triton | 5493 | 35.79 | 32.00 | 32.37 | 32.51 | 5493 | 35.79 | 32.00 | 32.37 | 32.51 | 3.089 (63629) |
| flash | 7897 | 22.29 | 15.28 | 40.48 | 41.41 | 6851 | 25.70 | 15.37 | 52.39 | 56.31 | 2.702 (65150) |
| flash_triton | 8035 | 18.66 | 7.67 | 32.05 | 32.39 | 7069 | 21.21 | 7.68 | 39.02 | 40.06 | 2.265 (66195) |

### Acceptance (all draft requests)

| method | draft | n | P(L>0) | P(L=12) | mean L | L histogram |
|---|---|---|---|---|---|---|
| flash | compiled (fp32 draft) | 5612 | 0.8134 | 0.4494 | 7.076 | {'0': 1047, '1': 321, '2': 395, '3': 185, '4': 144, '5': 190, '6': 278, '7': 131, '8': 143, '9': 109, '10': 72, '11': 75, '12': 2522} |
| flash_triton | triton (bf16 draft) | 5751 | 0.832 | 0.4427 | 7.098 | {'0': 966, '1': 358, '2': 419, '3': 264, '4': 136, '5': 223, '6': 254, '7': 136, '8': 155, '9': 124, '10': 79, '11': 91, '12': 2546} |

### Draft / full latency ratio (warm, pooled)

| method | n draft | n full | ratio (sample_actions_ms) | 95% CI (request-level) | ratio (total_ms) | n >= 20 both |
|---|---|---|---|---|---|---|
| flash | 5601 | 2296 | 0.3554 | [0.3374, 0.3655] | 0.3433 | True |
| flash_triton | 5747 | 2288 | 0.2069 | [0.1527, 0.2824] | 0.2691 | True |

### Where the time goes: warm mean per upstream stage timer (ms)

| method | route | n | encoder | prefill | draft | verify | full | total_ms | sample_actions_ms |
|---|---|---|---|---|---|---|---|---|---|
| flash_triton | draft | 5747 | 4.136 | 0.0 | 1.727 | 2.587 | 0.0 | 8.45 | 8.921 |
| flash_triton | full | 2288 | 4.077 | 14.551 | 0.0 | 0.0 | 12.773 | 31.4 | 43.126 |
| torch | full | 5547 | 7.183 | 13.723 | 0.0 | 0.0 | 18.358 | 39.264 | 40.167 |
| triton | full | 5493 | 4.08 | 14.751 | 0.0 | 0.0 | 12.69 | 31.521 | 35.786 |
| flash | draft | 5601 | 7.218 | 0.0 | 2.037 | 4.548 | 0.0 | 13.803 | 14.597 |
| flash | full | 2296 | 7.06 | 14.212 | 0.0 | 0.0 | 18.941 | 40.213 | 41.068 |

### Compile cache reuse (vs smoke cold, libero_spatial, no cache)

| suite | method | order | startup s | 1st req ms | warmup ms | warmup / smoke cold | new cache files |
|---|---|---|---|---|---|---|---|
| libero_10 | flash_triton | 0 | 20.0 | 10468.8 | 17590.9 | 0.7207 | {'/tmp/cache/inductor': 12, '/tmp/cache/triton': 309} |
| libero_10 | torch | 1 | 102.1 | 53701.1 | 55988.6 | 0.0714 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | triton | 2 | 20.0 | 2670.2 | 2670.2 | 0.1094 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | flash | 3 | 98.1 | 51574.5 | 59400.7 | 0.0758 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash | 0 | 86.0 | 45866.8 | 53877.1 | 0.0687 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash_triton | 1 | 18.0 | 12408.7 | 18646.3 | 0.764 | {'/tmp/cache/inductor': 12, '/tmp/cache/triton': 309} |
| libero_goal | torch | 2 | 82.0 | 45363.3 | 48292.2 | 0.0616 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | triton | 3 | 16.0 | 5754.9 | 5754.9 | 0.2358 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_object | triton | 0 | 16.0 | 11566.8 | 11566.8 | 0.4739 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 91} |
| libero_object | flash | 1 | 82.0 | 45315.2 | 110681.6 | 0.1412 | {'/tmp/cache/inductor': 92, '/tmp/cache/triton': 1200} |
| libero_object | flash_triton | 2 | 14.0 | 5720.0 | 11940.1 | 0.4892 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 84} |
| libero_object | torch | 3 | 82.0 | 45136.6 | 47724.1 | 0.0609 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | torch | 0 | 84.1 | 45608.1 | 48388.8 | 0.0617 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | triton | 1 | 16.0 | 10927.6 | 10927.6 | 0.4477 | {'/tmp/cache/inductor': 4, '/tmp/cache/triton': 64} |
| libero_spatial | flash | 2 | 126.1 | 45396.7 | 53716.6 | 0.0685 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | flash_triton | 3 | 164.1 | 15207.8 | 21311.5 | 0.8732 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 77} |

### Latency pairs, pooled per round

| pair | ratio | 95% CI (episode bootstrap, stratified by suite) | episodes base/treat | rounds base/treat |
|---|---|---|---|---|
| pair_A_triton_over_flash_triton | 1.6872 | [1.3056, 2.1767] | 400/400 | 5493/7069 |
| pair_B_torch_over_flash | 1.5631 | [1.5056, 1.611] | 400/400 | 5547/6851 |
| ratio2_torch_over_flash_triton | 1.8937 | [1.5032, 2.3696] | 400/400 | 5547/7069 |
| secondary_torch_over_triton | 1.1224 | [0.9808, 1.2419] | 400/400 | 5547/5493 |

### Upstream analyzer metrics (analyze_sweep.py @ da6cecc, reimplemented; successful episodes; warmup per task)

| method | warmup eps/task | SR mean | infer_latency_mean_ms | effective_infer_latency_mean_ms | ms/action | FR action | FR round | Acc % |
|---|---|---|---|---|---|---|---|---|
| flash_triton | 0 | 0.9225 | 33.16 | 35.87 | 3.734 | 0.666 | 0.748 | 68.8 |
| flash_triton | 3 | 0.9225 | 13.74 | 15.46 | 1.600 | 0.666 | 0.748 | 68.8 |
| torch | 0 | 0.9325 | 84.97 | 86.55 | 7.533 | 0.000 | 0.000 | 0.0 |
| torch | 3 | 0.9325 | 40.37 | 40.37 | 3.509 | 0.000 | 0.000 | 0.0 |
| triton | 0 | 0.9500 | 44.48 | 45.23 | 3.940 | 0.000 | 0.000 | 0.0 |
| triton | 3 | 0.9500 | 31.99 | 32.00 | 2.779 | 0.000 | 0.000 | 0.0 |
| flash | 0 | 0.9325 | 72.02 | 78.27 | 8.001 | 0.660 | 0.745 | 67.8 |
| flash | 3 | 0.9325 | 21.32 | 24.09 | 2.493 | 0.660 | 0.745 | 67.8 |

| pair | warmup eps/task | ratio of infer_latency_mean_ms | ratio of effective_infer_latency_mean_ms |
|---|---|---|---|
| pair_A_triton_over_flash_triton | 0 | 1.3417 | 1.2612 |
| pair_A_triton_over_flash_triton | 3 | 2.3286 | 2.0696 |
| pair_B_torch_over_flash | 0 | 1.1797 | 1.1058 |
| pair_B_torch_over_flash | 3 | 1.8934 | 1.6756 |
| ratio2_torch_over_flash_triton | 0 | 2.5627 | 2.413 |
| ratio2_torch_over_flash_triton | 3 | 2.9382 | 2.6114 |
| secondary_torch_over_triton | 0 | 1.9101 | 1.9133 |
| secondary_torch_over_triton | 3 | 1.2618 | 1.2618 |

### Per-suite per-round mean ratios

- libero_10: triton/flash_triton = 1.373, torch/flash_triton = 1.652
- libero_goal: triton/flash_triton = 1.878, torch/flash_triton = 2.087
- libero_object: triton/flash_triton = 2.602, torch/flash_triton = 3.087
- libero_spatial: triton/flash_triton = 1.573, torch/flash_triton = 1.436

## Per-method containers (main): secondary

### Per server process

| suite | method | order | startup s | 1st req ms | cut-off (req) | warmup ms | warm req | req mean | req p50 | req p90 | req p99 | rounds | round mean | round p50 | round p90 | round p99 | ms/action | slow after | eps ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libero_10 | flash | 0 | 96.1 | 71613.7 | 4 | 81885.0 | 17442 | 25.73 | 15.75 | 42.22 | 43.21 | 14469 | 31.02 | 16.05 | 57.27 | 58.68 | 3.069 | 1 | 428/500 |
| libero_goal | flash | 0 | 124.1 | 45029.7 | 6 | 52907.1 | 7751 | 21.99 | 14.66 | 40.21 | 41.04 | 6663 | 25.58 | 14.72 | 54.17 | 56.03 | 2.697 | 0 | 461/500 |
| libero_object | flash | 0 | 98.1 | 72081.7 | 9 | 157883.6 | 6776 | 18.74 | 15.67 | 41.24 | 42.44 | 6448 | 19.69 | 15.67 | 41.64 | 57.76 | 1.898 | 0 | 495/500 |
| libero_spatial | flash | 0 | 100.1 | 72938.7 | 5 | 83065.8 | 6773 | 21.90 | 15.55 | 41.78 | 43.15 | 5613 | 26.43 | 15.59 | 56.99 | 59.56 | 2.792 | 4 | 490/500 |
| libero_10 | flash_triton | 0 | 18.0 | 11749.3 | 2 | 19848.5 | 18016 | 20.10 | 7.93 | 31.70 | 31.99 | 14790 | 24.49 | 7.99 | 39.50 | 39.85 | 2.433 | 15 | 421/500 |
| libero_goal | flash_triton | 0 | 20.0 | 12533.9 | 2 | 19092.2 | 7855 | 24.82 | 7.60 | 32.29 | 32.48 | 6755 | 28.86 | 7.62 | 39.74 | 40.15 | 3.060 | 17 | 461/500 |
| libero_object | flash_triton | 0 | 20.0 | 13371.5 | 2 | 20415.1 | 6974 | 18.62 | 7.49 | 31.16 | 31.51 | 6630 | 19.59 | 7.49 | 31.24 | 38.86 | 1.925 | 13 | 492/500 |
| libero_spatial | flash_triton | 0 | 20.0 | 12677.0 | 2 | 20845.0 | 6978 | 23.98 | 7.90 | 31.81 | 31.99 | 5786 | 28.91 | 7.91 | 39.61 | 39.90 | 3.104 | 17 | 488/500 |
| libero_10 | torch | 0 | 96.1 | 73593.0 | 2 | 76697.4 | 12390 | 42.06 | 41.95 | 42.57 | 45.16 | 12390 | 42.06 | 41.95 | 42.57 | 45.16 | 3.574 | 0 | 433/500 |
| libero_goal | torch | 0 | 96.1 | 72101.2 | 2 | 75107.1 | 5304 | 41.72 | 41.69 | 42.30 | 43.19 | 5304 | 41.72 | 41.69 | 42.30 | 43.19 | 3.630 | 0 | 475/500 |
| libero_object | torch | 0 | 128.1 | 46672.2 | 2 | 49323.0 | 6003 | 40.66 | 40.68 | 41.15 | 41.95 | 6003 | 40.66 | 40.68 | 41.15 | 41.95 | 3.521 | 0 | 491/500 |
| libero_spatial | torch | 0 | 94.0 | 45966.6 | 2 | 48845.4 | 4820 | 40.56 | 40.53 | 40.84 | 41.50 | 4820 | 40.56 | 40.53 | 40.84 | 41.50 | 3.555 | 0 | 483/500 |
| libero_10 | triton | 0 | 18.0 | 12046.6 | 1 | 12046.6 | 12256 | 34.75 | 31.70 | 32.02 | 32.32 | 12256 | 34.75 | 31.70 | 32.02 | 32.32 | 2.954 | 7 | 437/500 |
| libero_goal | triton | 0 | 18.0 | 12748.5 | 1 | 12748.5 | 5198 | 44.42 | 32.24 | 32.36 | 32.44 | 5198 | 44.42 | 32.24 | 32.36 | 32.44 | 3.868 | 9 | 475/500 |
| libero_object | triton | 0 | 14.0 | 12181.7 | 1 | 12181.7 | 5997 | 39.17 | 31.86 | 32.07 | 32.16 | 5997 | 39.17 | 31.86 | 32.07 | 32.16 | 3.388 | 9 | 490/500 |
| libero_spatial | triton | 0 | 18.0 | 11574.9 | 1 | 11574.9 | 4926 | 44.88 | 32.42 | 32.50 | 32.57 | 4926 | 44.88 | 32.42 | 32.50 | 32.57 | 3.922 | 9 | 470/500 |

### Pooled warm latency by method (all suites)

| method | req n | req mean | req p50 | req p90 | req p99 | round n | round mean | round p50 | round p90 | round p99 | ms / executed action (actions) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| torch | 28517 | 41.45 | 41.52 | 42.32 | 43.75 | 28517 | 41.45 | 41.52 | 42.32 | 43.75 | 3.570 (331105) |
| triton | 28377 | 39.22 | 31.94 | 32.41 | 32.53 | 28377 | 39.22 | 31.94 | 32.41 | 32.53 | 3.376 (329622) |
| flash | 38742 | 23.09 | 15.63 | 41.94 | 42.98 | 33193 | 26.95 | 15.69 | 56.61 | 58.48 | 2.715 (329490) |
| flash_triton | 39823 | 21.45 | 7.87 | 31.82 | 32.36 | 33961 | 25.15 | 7.88 | 39.50 | 39.95 | 2.558 (333881) |

### Acceptance (all draft requests)

| method | draft | n | P(L>0) | P(L=12) | mean L | L histogram |
|---|---|---|---|---|---|---|
| flash | compiled (fp32 draft) | 27267 | 0.7964 | 0.5014 | 7.424 | {'0': 1047, '1': 321, '2': 395, '3': 185, '4': 144, '5': 190, '6': 278, '7': 131, '8': 143, '9': 109, '10': 72, '11': 75, '12': 2522} |
| flash_triton | triton (bf16 draft) | 27966 | 0.7904 | 0.4785 | 7.221 | {'0': 966, '1': 358, '2': 419, '3': 264, '4': 136, '5': 223, '6': 254, '7': 136, '8': 155, '9': 124, '10': 79, '11': 91, '12': 2546} |

### Draft / full latency ratio (warm, pooled)

| method | n draft | n full | ratio (sample_actions_ms) | 95% CI (request-level) | ratio (total_ms) | n >= 20 both |
|---|---|---|---|---|---|---|
| flash | 27251 | 11491 | 0.3689 | [0.3687, 0.3692] | 0.3554 | True |
| flash_triton | 27962 | 11861 | 0.1844 | [0.1593, 0.2144] | 0.2784 | True |

### Where the time goes: warm mean per upstream stage timer (ms)

| method | route | n | encoder | prefill | draft | verify | full | total_ms | sample_actions_ms |
|---|---|---|---|---|---|---|---|---|---|
| flash | draft | 27251 | 7.52 | 0.0 | 2.063 | 4.804 | 0.0 | 14.387 | 15.318 |
| flash | full | 11491 | 7.423 | 13.876 | 0.0 | 0.0 | 19.177 | 40.475 | 41.524 |
| flash_triton | draft | 27962 | 4.122 | 0.0 | 1.85 | 2.747 | 0.0 | 8.718 | 9.256 |
| flash_triton | full | 11861 | 4.069 | 14.497 | 0.0 | 0.0 | 12.75 | 31.316 | 50.201 |
| torch | full | 28517 | 7.513 | 13.861 | 0.0 | 0.0 | 18.998 | 40.372 | 41.45 |
| triton | full | 28377 | 4.117 | 14.686 | 0.0 | 0.0 | 12.733 | 31.536 | 39.216 |

### Compile cache reuse (vs smoke cold, libero_spatial, no cache)

| suite | method | order | startup s | 1st req ms | warmup ms | warmup / smoke cold | new cache files |
|---|---|---|---|---|---|---|---|
| libero_10 | flash | 0 | 96.1 | 71613.7 | 81885.0 | 0.1044 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash | 0 | 124.1 | 45029.7 | 52907.1 | 0.0675 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_object | flash | 0 | 98.1 | 72081.7 | 157883.6 | 0.2014 | {'/tmp/cache/inductor': 108, '/tmp/cache/triton': 1067} |
| libero_spatial | flash | 0 | 100.1 | 72938.7 | 83065.8 | 0.1059 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | flash_triton | 0 | 18.0 | 11749.3 | 19848.5 | 0.8132 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 680} |
| libero_goal | flash_triton | 0 | 20.0 | 12533.9 | 19092.2 | 0.7823 | {'/tmp/cache/inductor': 12, '/tmp/cache/triton': 708} |
| libero_object | flash_triton | 0 | 20.0 | 13371.5 | 20415.1 | 0.8365 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 308} |
| libero_spatial | flash_triton | 0 | 20.0 | 12677.0 | 20845.0 | 0.8541 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 266} |
| libero_10 | torch | 0 | 96.1 | 73593.0 | 76697.4 | 0.0978 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | torch | 0 | 96.1 | 72101.2 | 75107.1 | 0.0958 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_object | torch | 0 | 128.1 | 46672.2 | 49323.0 | 0.0629 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | torch | 0 | 94.0 | 45966.6 | 48845.4 | 0.0623 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | triton | 0 | 18.0 | 12046.6 | 12046.6 | 0.4936 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 295} |
| libero_goal | triton | 0 | 18.0 | 12748.5 | 12748.5 | 0.5223 | {'/tmp/cache/inductor': 12, '/tmp/cache/triton': 323} |
| libero_object | triton | 0 | 14.0 | 12181.7 | 12181.7 | 0.4991 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 147} |
| libero_spatial | triton | 0 | 18.0 | 11574.9 | 11574.9 | 0.4743 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 224} |

### Latency pairs, pooled per round

| pair | ratio | 95% CI (episode bootstrap, stratified by suite) | episodes base/treat | rounds base/treat |
|---|---|---|---|---|
| pair_A_triton_over_flash_triton | 1.5591 | [1.3813, 1.7665] | 2000/2000 | 28377/33961 |
| pair_B_torch_over_flash | 1.538 | [1.5233, 1.5527] | 2000/2000 | 28517/33193 |
| ratio2_torch_over_flash_triton | 1.6479 | [1.4833, 1.8342] | 2000/2000 | 28517/33961 |
| secondary_torch_over_triton | 1.057 | [0.9918, 1.1263] | 2000/2000 | 28517/28377 |

### Upstream analyzer metrics (analyze_sweep.py @ da6cecc, reimplemented; successful episodes; warmup per task)

| method | warmup eps/task | SR mean | infer_latency_mean_ms | effective_infer_latency_mean_ms | ms/action | FR action | FR round | Acc % |
|---|---|---|---|---|---|---|---|---|
| flash | 0 | 0.9370 | 35.55 | 40.07 | 3.955 | 0.668 | 0.738 | 70.1 |
| flash | 3 | 0.9370 | 22.09 | 25.27 | 2.504 | 0.668 | 0.738 | 70.1 |
| flash_triton | 0 | 0.9310 | 24.06 | 27.61 | 2.763 | 0.666 | 0.739 | 69.6 |
| flash_triton | 3 | 0.9310 | 13.94 | 15.97 | 1.593 | 0.666 | 0.739 | 69.6 |
| torch | 0 | 0.9410 | 50.09 | 52.12 | 4.523 | 0.000 | 0.000 | 0.0 |
| torch | 3 | 0.9410 | 41.25 | 41.25 | 3.578 | 0.000 | 0.000 | 0.0 |
| triton | 0 | 0.9360 | 44.67 | 44.13 | 3.830 | 0.000 | 0.000 | 0.0 |
| triton | 3 | 0.9360 | 32.05 | 32.06 | 2.779 | 0.000 | 0.000 | 0.0 |

| pair | warmup eps/task | ratio of infer_latency_mean_ms | ratio of effective_infer_latency_mean_ms |
|---|---|---|---|
| pair_A_triton_over_flash_triton | 0 | 1.8567 | 1.5985 |
| pair_A_triton_over_flash_triton | 3 | 2.2988 | 2.0074 |
| pair_B_torch_over_flash | 0 | 1.4089 | 1.3007 |
| pair_B_torch_over_flash | 3 | 1.8676 | 1.6325 |
| ratio2_torch_over_flash_triton | 0 | 2.0822 | 1.888 |
| ratio2_torch_over_flash_triton | 3 | 2.9588 | 2.5829 |
| secondary_torch_over_triton | 0 | 1.1215 | 1.1811 |
| secondary_torch_over_triton | 3 | 1.2871 | 1.2867 |

### Per-suite per-round mean ratios

- libero_10: triton/flash_triton = 1.419, torch/flash_triton = 1.718
- libero_goal: triton/flash_triton = 1.539, torch/flash_triton = 1.446
- libero_object: triton/flash_triton = 2.0, torch/flash_triton = 2.076
- libero_spatial: triton/flash_triton = 1.552, torch/flash_triton = 1.403

## Shards and cost

| shard | container s | est $ | error |
|---|---|---|---|
| paired__libero_spatial | 1927.2 | 1.304 |  |
| paired__libero_object | 1826.4 | 1.235 |  |
| paired__libero_goal | 1967.5 | 1.331 |  |
| paired__libero_10 | 3245.2 | 2.195 |  |
| main__torch__libero_10 | 4048.4 | 2.739 |  |
| main__triton__libero_10 | 3744.4 | 2.533 |  |
| main__flash__libero_10 | 4002.8 | 2.708 |  |
| main__flash_triton__libero_10 | 3757.5 | 2.542 |  |
| main__torch__libero_goal | 2193.3 | 1.484 |  |
| main__triton__libero_goal | 1705.2 | 1.154 |  |
| main__flash__libero_goal | 1870.4 | 1.265 |  |
| main__flash_triton__libero_goal | 1783.9 | 1.207 |  |
| main__torch__libero_object | 1985.1 | 1.343 |  |
| main__triton__libero_object | 1806.4 | 1.222 |  |
| main__flash__libero_object | 2202.4 | 1.490 |  |
| main__flash_triton__libero_object | 2079.0 | 1.406 |  |
| main__torch__libero_spatial | 2014.6 | 1.363 |  |
| main__triton__libero_spatial | 1978.2 | 1.338 |  |
| main__flash__libero_spatial | 2277.4 | 1.541 |  |
| main__flash_triton__libero_spatial | 2144.6 | 1.451 |  |

Estimated from container time: $32.851. Billing snapshots: billing_before.txt / billing_after.txt (billing can lag).
