# Run report: 20261210-1318-reduced-2

Server-side `sample_actions_ms`, warm requests only (cut-off rule in report.json `definitions`).
Not a verdict: VERDICT.md is written after the full run. Wording rule (2026-12-10): a pair
with criterion (1) not met is "not reproduced on the released code (L40S)", not "falsified".

## Frozen criteria (D-012) applied per pair

| pair | latency ratio (paired) | 95% CI | (1) latency | (1) per-task sensitivity | SR drop pp (main) | 95% CI pp | MDE80 pp | (2) success | status |
|---|---|---|---|---|---|---|---|---|---|
| A: FLASH+Triton vs Triton | 0.9109 | [0.6395, 1.3255] | not met | met | -1.5 | [-4.85, 1.85] | 4.79 | met | inconclusive (D-014: frozen (1) not met, per-task sensitivity (1) met) |
| B: FLASH-pi0 vs Torch-pi0 | 0.9391 | [0.8707, 0.9943] | not met | not met | -1.5 | [-4.37, 1.37] | 4.1 | met | not reproduced on the released code (L40S) |

## Success rates (source: main shards; Wilson 95% CI)

| method | pooled k/n | rate | Wilson 95% | per suite (rate) |
|---|---|---|---|---|
| flash | 385/400 | 0.9625 | [0.9391, 0.9771] | 10 0.94, goal 0.93, object 1.0, spatial 0.98 |
| flash_triton | 378/400 | 0.945 | [0.9181, 0.9634] | 10 0.85, goal 0.94, object 1.0, spatial 0.99 |
| torch | 379/400 | 0.9475 | [0.9211, 0.9654] | 10 0.85, goal 0.94, object 1.0, spatial 1.0 |
| triton | 372/400 | 0.93 | [0.9007, 0.9511] | 10 0.82, goal 0.97, object 0.99, spatial 0.94 |

| pair | baseline SR | FLASH SR | drop pp | 95% CI pp | MDE (80% power) pp | MDE at p=0.94 pp |
|---|---|---|---|---|---|---|
| pair_A_triton_over_flash_triton | 0.93 | 0.945 | -1.5 | [-4.85, 1.85] | 4.79 | 4.7 |
| pair_B_torch_over_flash | 0.9475 | 0.9625 | -1.5 | [-4.37, 1.37] | 4.1 | 4.7 |
| ratio2_torch_over_flash_triton | 0.9475 | 0.945 | 0.25 | [-2.88, 3.38] | 4.47 | 4.7 |
| secondary_torch_over_triton | 0.9475 | 0.93 | 1.75 | [-1.57, 5.07] | 4.74 | 4.7 |

## Flash-path rate (FR) two ways and acceptance (Acc), vs paper Table 2 and upstream issue #4

FR round = draft requests / all requests; FR action = actions executed from draft requests / all executed
actions (issue #4: action-level matches Table 2). Acc = mean accepted L / 12 over draft requests (Table 2
definition); Acc>0 = same over accepted (L > 0) drafts only. All requests and episodes. Percent.

| method | suite | paper FR | issue #4 round | issue #4 action | block | ours FR round | ours FR action | paper Acc | ours Acc | ours Acc (L>0) | episodes | draft req |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flash_triton | libero_spatial | 68.9 | 75.6 | 69.1 | paired | 75.1 | 67.7 | 60.2 | 59.5 | 77.7 | 30 | 304 |
| flash_triton | libero_spatial | 68.9 | 75.6 | 69.1 | main | 76.3 | 68.4 | 60.2 | 57.8 | 73.7 | 100 | 1057 |
| flash_triton | libero_object | 86.4 | 88.1 | 86.2 | paired | 89.8 | 88.4 | 89.3 | 88.3 | 90.9 | 30 | 351 |
| flash_triton | libero_object | 86.4 | 88.1 | 86.2 | main | 88.1 | 86.1 | 89.3 | 86.7 | 91.0 | 100 | 1137 |
| flash_triton | libero_goal | 62.4 | 70.7 | 63.2 | paired | 72.7 | 63.0 | 66.9 | 62.6 | 74.1 | 30 | 309 |
| flash_triton | libero_goal | 62.4 | 70.7 | 63.2 | main | 70.1 | 58.4 | 66.9 | 58.1 | 73.7 | 100 | 1076 |
| flash_triton | libero_10 | 49.6 | 61.8 | 48.8 | paired | 61.4 | 48.1 | 62.5 | 57.7 | 80.3 | 30 | 582 |
| flash_triton | libero_10 | 49.6 | 61.8 | 48.8 | main | 60.9 | 44.8 | 62.5 | 51.8 | 72.9 | 100 | 2135 |
| flash_triton | pooled | - | - | - | paired | 71.3 | 62.7 | - | 66.0 | 81.4 | 120 | 1546 |
| flash_triton | pooled | - | - | - | main | 70.0 | 59.5 | - | 61.6 | 77.8 | 400 | 5405 |
| flash | libero_spatial | 71.6 | - | - | paired | 74.6 | 65.6 | 75.8 | 57.4 | 76.3 | 30 | 323 |
| flash | libero_spatial | 71.6 | - | - | main | 75.6 | 68.6 | 75.8 | 60.1 | 77.5 | 100 | 1021 |
| flash | libero_object | 72.4 | - | - | paired | 89.1 | 87.6 | 78.1 | 90.2 | 93.3 | 30 | 335 |
| flash | libero_object | 72.4 | - | - | main | 88.0 | 86.3 | 78.1 | 88.7 | 93.0 | 100 | 1110 |
| flash | libero_goal | 63.7 | - | - | paired | 69.5 | 57.7 | 81.4 | 58.1 | 76.0 | 30 | 330 |
| flash | libero_goal | 63.7 | - | - | main | 71.2 | 60.1 | 81.4 | 58.2 | 71.5 | 100 | 1110 |
| flash | libero_10 | 57.5 | - | - | paired | 61.3 | 48.3 | 82.4 | 58.6 | 80.2 | 30 | 594 |
| flash | libero_10 | 57.5 | - | - | main | 61.8 | 48.1 | 82.4 | 57.1 | 76.0 | 100 | 1951 |
| flash | pooled | - | - | - | paired | 70.2 | 60.9 | - | 64.9 | 82.0 | 120 | 1582 |
| flash | pooled | - | - | - | main | 70.9 | 61.8 | - | 64.7 | 79.6 | 400 | 5192 |

## SENSITIVITY (not the frozen metric): warmup cut-off per (process, task)

| block | pair | ratio | 95% CI | rounds base/treat |
|---|---|---|---|---|
| paired | pair_A_triton_over_flash_triton | 1.9078 | [1.8372, 1.9792] | 1750/1807 |
| paired | pair_B_torch_over_flash | 0.9391 | [0.8707, 0.9943] | 1725/1907 |
| paired | ratio2_torch_over_flash_triton | 2.3949 | [2.3065, 2.4845] | 1725/1807 |
| paired | secondary_torch_over_triton | 1.2553 | [1.2531, 1.2575] | 1725/1750 |
| main | pair_A_triton_over_flash_triton | 1.7928 | [1.7493, 1.8385] | 5771/6520 |
| main | pair_B_torch_over_flash | 0.9303 | [0.9173, 0.9434] | 5697/6328 |
| main | ratio2_torch_over_flash_triton | 2.311 | [2.2549, 2.3694] | 5697/6520 |
| main | secondary_torch_over_triton | 1.2891 | [1.2866, 1.292] | 5697/5771 |

| block | method | round mean | round p99 | req mean | req p99 | ms / executed action |
|---|---|---|---|---|---|---|
| paired | torch | 40.34 | 41.28 | 40.34 | 41.28 | 3.477 |
| paired | triton | 32.14 | 32.97 | 32.14 | 32.97 | 2.769 |
| paired | flash | 42.96 | 87.52 | 36.66 | 58.52 | 4.179 |
| paired | flash_triton | 16.85 | 40.48 | 14.50 | 32.82 | 1.661 |
| main | torch | 40.71 | 44.14 | 40.71 | 44.14 | 3.501 |
| main | triton | 31.58 | 32.11 | 31.58 | 32.11 | 2.723 |
| main | flash | 43.76 | 87.69 | 37.94 | 48.49 | 4.359 |
| main | flash_triton | 17.62 | 40.19 | 15.02 | 32.24 | 1.773 |

## Same-GPU (paired) shards: primary

### Per server process

| suite | method | order | startup s | 1st req ms | cut-off (req) | warmup ms | warm req | req mean | req p50 | req p90 | req p99 | rounds | round mean | round p50 | round p90 | round p99 | ms/action | slow after | eps ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libero_10 | flash_triton | 0 | 20.0 | 11240.6 | 2 | 18944.1 | 946 | 70.97 | 7.96 | 31.81 | 2826.83 | 782 | 85.85 | 8.02 | 39.58 | 2880.55 | 8.124 | 14 | 28/30 |
| libero_10 | torch | 1 | 98.1 | 64679.9 | 2 | 67753.4 | 764 | 40.44 | 40.42 | 40.88 | 41.35 | 764 | 40.44 | 40.42 | 40.88 | 41.35 | 3.429 | 0 | 25/30 |
| libero_10 | triton | 2 | 22.0 | 3424.4 | 1 | 3424.4 | 842 | 57.99 | 31.64 | 32.00 | 33.38 | 842 | 57.99 | 31.64 | 32.00 | 33.38 | 4.918 | 7 | 22/30 |
| libero_10 | flash | 3 | 98.0 | 65431.6 | 4 | 75263.8 | 965 | 43.24 | 41.50 | 46.55 | 67.60 | 805 | 51.84 | 44.47 | 84.52 | 90.35 | 4.907 | 5 | 27/30 |
| libero_goal | flash | 0 | 86.0 | 44355.2 | 6 | 52531.9 | 469 | 31.25 | 27.89 | 40.52 | 40.90 | 391 | 37.49 | 28.12 | 67.82 | 69.36 | 3.810 | 0 | 29/30 |
| libero_goal | flash_triton | 1 | 16.0 | 11965.5 | 2 | 18171.4 | 423 | 185.04 | 7.62 | 32.40 | 6450.97 | 375 | 208.73 | 7.63 | 39.92 | 6804.28 | 22.037 | 17 | 29/30 |
| libero_goal | torch | 2 | 82.0 | 42973.6 | 2 | 46082.6 | 333 | 40.22 | 40.22 | 40.51 | 40.74 | 333 | 40.22 | 40.22 | 40.51 | 40.74 | 3.490 | 0 | 28/30 |
| libero_goal | triton | 3 | 16.0 | 5856.1 | 1 | 5856.1 | 298 | 206.53 | 32.30 | 32.41 | 6158.61 | 298 | 206.53 | 32.30 | 32.41 | 6158.61 | 18.102 | 9 | 30/30 |
| libero_object | triton | 0 | 18.0 | 12076.9 | 1 | 12076.9 | 359 | 145.48 | 32.57 | 32.70 | 4232.64 | 359 | 145.48 | 32.57 | 32.70 | 4232.64 | 12.585 | 9 | 30/30 |
| libero_object | flash | 1 | 84.0 | 43003.4 | 3 | 110003.3 | 373 | 34.23 | 26.38 | 39.73 | 40.59 | 362 | 35.27 | 26.38 | 40.12 | 66.46 | 3.259 | 1 | 30/30 |
| libero_object | flash_triton | 2 | 14.0 | 5247.2 | 2 | 11084.8 | 389 | 122.93 | 7.65 | 32.38 | 3398.37 | 379 | 126.17 | 7.65 | 32.44 | 3668.41 | 11.872 | 13 | 30/30 |
| libero_object | torch | 3 | 102.1 | 53277.7 | 2 | 55644.8 | 350 | 40.44 | 40.41 | 40.69 | 40.96 | 350 | 40.44 | 40.41 | 40.69 | 40.96 | 3.523 | 0 | 30/30 |
| libero_spatial | torch | 0 | 84.0 | 43102.2 | 2 | 46020.3 | 278 | 40.11 | 40.12 | 40.61 | 41.04 | 278 | 40.11 | 40.12 | 40.61 | 41.04 | 3.541 | 0 | 30/30 |
| libero_spatial | triton | 1 | 16.0 | 11230.7 | 1 | 11230.7 | 285 | 231.19 | 32.79 | 32.96 | 7465.24 | 285 | 231.19 | 32.79 | 32.96 | 7465.24 | 20.330 | 9 | 30/30 |
| libero_spatial | flash | 2 | 84.0 | 43243.1 | 5 | 51556.5 | 428 | 29.84 | 26.67 | 39.95 | 40.77 | 349 | 36.59 | 26.83 | 66.15 | 67.47 | 3.829 | 0 | 28/30 |
| libero_spatial | flash_triton | 3 | 18.0 | 5918.1 | 2 | 11776.1 | 403 | 172.23 | 7.69 | 32.80 | 6138.86 | 332 | 209.06 | 7.71 | 40.48 | 6231.00 | 21.813 | 17 | 30/30 |

### Pooled warm latency by method (all suites)

| method | req n | req mean | req p50 | req p90 | req p99 | round n | round mean | round p50 | round p90 | round p99 | ms / executed action (actions) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| torch | 1725 | 40.34 | 40.34 | 40.76 | 41.28 | 1725 | 40.34 | 40.34 | 40.76 | 41.28 | 3.477 (20015) |
| triton | 1784 | 128.08 | 32.17 | 32.79 | 5731.15 | 1784 | 128.08 | 32.17 | 32.79 | 5731.15 | 11.027 (20721) |
| flash | 2235 | 36.66 | 39.81 | 45.24 | 58.52 | 1907 | 42.96 | 40.17 | 68.30 | 87.52 | 4.179 (19605) |
| flash_triton | 2161 | 121.54 | 7.84 | 32.39 | 5504.10 | 1868 | 140.60 | 7.86 | 39.90 | 5834.70 | 13.804 (19026) |

### Acceptance (all draft requests)

| method | draft | n | P(L>0) | P(L=12) | mean L | L histogram |
|---|---|---|---|---|---|---|
| flash | compiled (fp32 draft) | 1582 | 0.792 | 0.543 | 7.793 | {'0': 329, '1': 55, '2': 47, '3': 30, '4': 33, '5': 39, '6': 82, '7': 24, '8': 21, '9': 25, '10': 17, '11': 21, '12': 859} |
| flash_triton | triton (bf16 draft) | 1546 | 0.8105 | 0.5505 | 7.918 | {'0': 293, '1': 71, '2': 52, '3': 22, '4': 29, '5': 39, '6': 69, '7': 21, '8': 38, '9': 24, '10': 11, '11': 26, '12': 851} |

### Draft / full latency ratio (warm, pooled)

| method | n draft | n full | ratio (sample_actions_ms) | 95% CI (request-level) | ratio (total_ms) | n >= 20 both |
|---|---|---|---|---|---|---|
| flash | 1571 | 664 | 0.7631 | [0.6499, 0.8404] | 0.7601 | True |
| flash_triton | 1542 | 619 | 0.1084 | [0.0674, 0.1707] | 1.1293 | True |

### Where the time goes: warm mean per upstream stage timer (ms)

| method | route | n | encoder | prefill | draft | verify | full | total_ms | sample_actions_ms |
|---|---|---|---|---|---|---|---|---|---|
| flash_triton | draft | 1542 | 4.152 | 0.0 | 16.908 | 14.614 | 0.0 | 35.673 | 36.207 |
| flash_triton | full | 619 | 4.08 | 14.731 | 0.0 | 0.0 | 12.779 | 31.59 | 334.102 |
| torch | full | 1725 | 7.512 | 13.936 | 0.0 | 0.0 | 17.91 | 39.358 | 40.344 |
| triton | full | 1784 | 4.096 | 14.874 | 0.0 | 0.0 | 12.73 | 31.699 | 128.079 |
| flash | draft | 1571 | 7.521 | 0.0 | 2.108 | 23.006 | 0.0 | 32.635 | 33.562 |
| flash | full | 664 | 7.485 | 15.644 | 0.0 | 0.0 | 19.807 | 42.936 | 43.981 |

### Compile cache reuse (vs smoke cold, libero_spatial, no cache)

| suite | method | order | startup s | 1st req ms | warmup ms | warmup / smoke cold | new cache files |
|---|---|---|---|---|---|---|---|
| libero_10 | flash_triton | 0 | 20.0 | 11240.6 | 18944.1 | 0.7762 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 680} |
| libero_10 | torch | 1 | 98.1 | 64679.9 | 67753.4 | 0.0864 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | triton | 2 | 22.0 | 3424.4 | 3424.4 | 0.1403 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | flash | 3 | 98.0 | 65431.6 | 75263.8 | 0.096 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash | 0 | 86.0 | 44355.2 | 52531.9 | 0.067 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash_triton | 1 | 16.0 | 11965.5 | 18171.4 | 0.7445 | {'/tmp/cache/inductor': 12, '/tmp/cache/triton': 708} |
| libero_goal | torch | 2 | 82.0 | 42973.6 | 46082.6 | 0.0588 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | triton | 3 | 16.0 | 5856.1 | 5856.1 | 0.2399 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_object | triton | 0 | 18.0 | 12076.9 | 12076.9 | 0.4948 | {'/tmp/cache/inductor': 12, '/tmp/cache/triton': 155} |
| libero_object | flash | 1 | 84.0 | 43003.4 | 110003.3 | 0.1403 | {'/tmp/cache/inductor': 94, '/tmp/cache/triton': 1186} |
| libero_object | flash_triton | 2 | 14.0 | 5247.2 | 11084.8 | 0.4542 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 161} |
| libero_object | torch | 3 | 102.1 | 53277.7 | 55644.8 | 0.071 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | torch | 0 | 84.0 | 43102.2 | 46020.3 | 0.0587 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | triton | 1 | 16.0 | 11230.7 | 11230.7 | 0.4602 | {'/tmp/cache/inductor': 4, '/tmp/cache/triton': 232} |
| libero_spatial | flash | 2 | 84.0 | 43243.1 | 51556.5 | 0.0658 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | flash_triton | 3 | 18.0 | 5918.1 | 11776.1 | 0.4825 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 308} |

### Latency pairs, pooled per round

| pair | ratio | 95% CI (episode bootstrap, stratified by suite) | episodes base/treat | rounds base/treat |
|---|---|---|---|---|
| pair_A_triton_over_flash_triton | 0.9109 | [0.6395, 1.3255] | 120/120 | 1784/1868 |
| pair_B_torch_over_flash | 0.9391 | [0.8707, 0.9943] | 120/120 | 1725/1907 |
| ratio2_torch_over_flash_triton | 0.2869 | [0.2228, 0.3844] | 120/120 | 1725/1868 |
| secondary_torch_over_triton | 0.315 | [0.2524, 0.4016] | 120/120 | 1725/1784 |

### Upstream analyzer metrics (analyze_sweep.py @ da6cecc, reimplemented; successful episodes; warmup per task)

| method | warmup eps/task | SR mean | infer_latency_mean_ms | effective_infer_latency_mean_ms | ms/action | FR action | FR round | Acc % |
|---|---|---|---|---|---|---|---|---|
| flash_triton | 0 | 0.9750 | 183.26 | 196.92 | 19.889 | 0.673 | 0.744 | 70.8 |
| flash_triton | 3 | 0.9750 | - | - | - | 0.673 | 0.744 | 70.8 |
| torch | 0 | 0.9417 | 194.49 | 192.13 | 16.714 | 0.000 | 0.000 | - |
| torch | 3 | 0.9417 | - | - | - | 0.000 | 0.000 | - |
| triton | 0 | 0.9333 | 187.22 | 184.63 | 16.104 | 0.000 | 0.000 | - |
| triton | 3 | 0.9333 | - | - | - | 0.000 | 0.000 | - |
| flash | 0 | 0.9500 | 201.16 | 221.70 | 21.454 | 0.671 | 0.742 | 71.7 |
| flash | 3 | 0.9500 | - | - | - | 0.671 | 0.742 | 71.7 |

| pair | warmup eps/task | ratio of infer_latency_mean_ms | ratio of effective_infer_latency_mean_ms |
|---|---|---|---|
| pair_A_triton_over_flash_triton | 0 | 1.0216 | 0.9376 |
| pair_A_triton_over_flash_triton | 3 | None | None |
| pair_B_torch_over_flash | 0 | 0.9669 | 0.8666 |
| pair_B_torch_over_flash | 3 | None | None |
| ratio2_torch_over_flash_triton | 0 | 1.0613 | 0.9757 |
| ratio2_torch_over_flash_triton | 3 | None | None |
| secondary_torch_over_triton | 0 | 1.0388 | 1.0406 |
| secondary_torch_over_triton | 3 | None | None |

### Per-suite per-round mean ratios

- libero_10: triton/flash_triton = 0.675, torch/flash_triton = 0.471
- libero_goal: triton/flash_triton = 0.989, torch/flash_triton = 0.193
- libero_object: triton/flash_triton = 1.153, torch/flash_triton = 0.321
- libero_spatial: triton/flash_triton = 1.106, torch/flash_triton = 0.192

## Per-method containers (main): secondary

### Per server process

| suite | method | order | startup s | 1st req ms | cut-off (req) | warmup ms | warm req | req mean | req p50 | req p90 | req p99 | rounds | round mean | round p50 | round p90 | round p99 | ms/action | slow after | eps ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libero_10 | flash | 0 | 96.1 | 62518.4 | 4 | 72038.1 | 3154 | 42.52 | 41.52 | 46.60 | 48.49 | 2668 | 50.27 | 43.27 | 82.88 | 87.75 | 4.920 | 0 | 94/100 |
| libero_goal | flash | 0 | 100.1 | 65621.6 | 6 | 75316.4 | 1552 | 43.31 | 42.63 | 46.94 | 49.52 | 1345 | 49.98 | 44.02 | 83.76 | 89.02 | 5.345 | 0 | 93/100 |
| libero_object | flash | 0 | 84.0 | 43419.4 | 13 | 114058.3 | 1248 | 28.23 | 26.91 | 39.55 | 40.38 | 1198 | 29.41 | 26.92 | 40.06 | 67.36 | 2.705 | 0 | 100/100 |
| libero_spatial | flash | 0 | 84.0 | 42563.6 | 5 | 49510.8 | 1345 | 29.98 | 26.95 | 40.15 | 40.83 | 1117 | 36.10 | 27.09 | 66.69 | 68.38 | 3.785 | 0 | 98/100 |
| libero_10 | flash_triton | 0 | 18.0 | 11197.2 | 2 | 18905.6 | 3503 | 31.57 | 7.96 | 31.84 | 32.09 | 2885 | 38.33 | 8.03 | 39.65 | 40.00 | 3.791 | 14 | 85/100 |
| libero_goal | flash_triton | 0 | 20.0 | 13180.8 | 2 | 20716.1 | 1534 | 65.22 | 7.95 | 32.07 | 755.75 | 1306 | 76.61 | 7.96 | 39.88 | 792.75 | 7.997 | 18 | 94/100 |
| libero_object | flash_triton | 0 | 16.0 | 13446.3 | 2 | 21279.0 | 1288 | 41.04 | 7.89 | 31.54 | 123.68 | 1235 | 42.81 | 7.89 | 31.61 | 499.42 | 4.025 | 13 | 100/100 |
| libero_spatial | flash_triton | 0 | 20.0 | 12013.1 | 2 | 19573.8 | 1383 | 60.77 | 7.98 | 32.05 | 744.39 | 1155 | 72.77 | 7.99 | 39.94 | 2273.14 | 7.879 | 17 | 99/100 |
| libero_10 | torch | 0 | 96.1 | 65109.2 | 2 | 68144.9 | 2504 | 40.88 | 40.63 | 41.70 | 45.28 | 2504 | 40.88 | 40.63 | 41.70 | 45.28 | 3.472 | 0 | 85/100 |
| libero_goal | torch | 0 | 104.1 | 63618.4 | 2 | 66753.4 | 1065 | 40.73 | 40.61 | 41.15 | 45.30 | 1065 | 40.73 | 40.61 | 41.15 | 45.30 | 3.529 | 0 | 94/100 |
| libero_object | torch | 0 | 98.1 | 63470.5 | 2 | 66571.7 | 1190 | 40.62 | 40.59 | 41.11 | 41.65 | 1190 | 40.62 | 40.59 | 41.11 | 41.65 | 3.519 | 0 | 100/100 |
| libero_spatial | torch | 0 | 190.1 | 44420.2 | 2 | 47343.2 | 938 | 40.36 | 40.32 | 40.62 | 40.92 | 938 | 40.36 | 40.32 | 40.62 | 40.92 | 3.524 | 0 | 100/100 |
| libero_10 | triton | 0 | 18.0 | 10874.7 | 1 | 10874.7 | 2582 | 44.54 | 31.33 | 31.63 | 31.84 | 2582 | 44.54 | 31.33 | 31.63 | 31.84 | 3.788 | 7 | 82/100 |
| libero_goal | triton | 0 | 20.0 | 13533.5 | 1 | 13533.5 | 1048 | 85.12 | 31.74 | 31.89 | 32.68 | 1048 | 85.12 | 31.74 | 31.89 | 32.68 | 7.429 | 9 | 97/100 |
| libero_object | triton | 0 | 22.0 | 9746.1 | 1 | 9746.1 | 1192 | 70.34 | 31.72 | 31.93 | 32.19 | 1192 | 70.34 | 31.72 | 31.93 | 32.19 | 6.101 | 9 | 99/100 |
| libero_spatial | triton | 0 | 20.0 | 12253.9 | 1 | 12253.9 | 983 | 96.78 | 31.90 | 32.04 | 32.37 | 983 | 96.78 | 31.90 | 32.04 | 32.37 | 8.469 | 9 | 94/100 |

### Pooled warm latency by method (all suites)

| method | req n | req mean | req p50 | req p90 | req p99 | round n | round mean | round p50 | round p90 | round p99 | ms / executed action (actions) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| torch | 5697 | 40.71 | 40.55 | 41.29 | 44.14 | 5697 | 40.71 | 40.55 | 41.29 | 44.14 | 3.501 (66251) |
| triton | 5805 | 66.01 | 31.57 | 31.94 | 32.16 | 5805 | 66.01 | 31.57 | 31.94 | 32.16 | 5.690 (67341) |
| flash | 7299 | 37.94 | 40.42 | 46.17 | 48.49 | 6328 | 43.76 | 41.01 | 80.63 | 87.69 | 4.359 (63518) |
| flash_triton | 7708 | 45.09 | 7.95 | 31.92 | 32.49 | 6581 | 52.81 | 7.96 | 39.67 | 41.13 | 5.307 (65485) |

### Acceptance (all draft requests)

| method | draft | n | P(L>0) | P(L=12) | mean L | L histogram |
|---|---|---|---|---|---|---|
| flash | compiled (fp32 draft) | 5192 | 0.8126 | 0.5349 | 7.761 | {'0': 973, '1': 246, '2': 184, '3': 108, '4': 135, '5': 154, '6': 247, '7': 63, '8': 98, '9': 103, '10': 55, '11': 49, '12': 2777} |
| flash_triton | triton (bf16 draft) | 5405 | 0.7915 | 0.4966 | 7.387 | {'0': 1127, '1': 247, '2': 228, '3': 148, '4': 134, '5': 149, '6': 274, '7': 83, '8': 111, '9': 89, '10': 66, '11': 65, '12': 2684} |

### Draft / full latency ratio (warm, pooled)

| method | n draft | n full | ratio (sample_actions_ms) | 95% CI (request-level) | ratio (total_ms) | n >= 20 both |
|---|---|---|---|---|---|---|
| flash | 5172 | 2127 | 0.9173 | [0.9114, 0.9235] | 0.9177 | True |
| flash_triton | 5401 | 2307 | 0.1524 | [0.1076, 0.2165] | 0.52 | True |

### Where the time goes: warm mean per upstream stage timer (ms)

| method | route | n | encoder | prefill | draft | verify | full | total_ms | sample_actions_ms |
|---|---|---|---|---|---|---|---|---|---|
| flash | draft | 5172 | 7.489 | 0.0 | 2.072 | 26.466 | 0.0 | 36.027 | 36.966 |
| flash | full | 2127 | 7.458 | 13.863 | 0.0 | 0.0 | 17.937 | 39.259 | 40.3 |
| flash_triton | draft | 5401 | 4.168 | 0.0 | 5.991 | 6.125 | 0.0 | 16.285 | 16.924 |
| flash_triton | full | 2307 | 4.091 | 14.448 | 0.0 | 0.0 | 12.776 | 31.315 | 111.023 |
| torch | full | 5697 | 7.615 | 13.932 | 0.0 | 0.0 | 18.02 | 39.567 | 40.711 |
| triton | full | 5805 | 4.133 | 14.202 | 0.0 | 0.0 | 12.728 | 31.063 | 66.009 |

### Compile cache reuse (vs smoke cold, libero_spatial, no cache)

| suite | method | order | startup s | 1st req ms | warmup ms | warmup / smoke cold | new cache files |
|---|---|---|---|---|---|---|---|
| libero_10 | flash | 0 | 96.1 | 62518.4 | 72038.1 | 0.0919 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | flash | 0 | 100.1 | 65621.6 | 75316.4 | 0.0961 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_object | flash | 0 | 84.0 | 43419.4 | 114058.3 | 0.1455 | {'/tmp/cache/inductor': 94, '/tmp/cache/triton': 1235} |
| libero_spatial | flash | 0 | 84.0 | 42563.6 | 49510.8 | 0.0631 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | flash_triton | 0 | 18.0 | 11197.2 | 18905.6 | 0.7746 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 680} |
| libero_goal | flash_triton | 0 | 20.0 | 13180.8 | 20716.1 | 0.8488 | {'/tmp/cache/inductor': 12, '/tmp/cache/triton': 708} |
| libero_object | flash_triton | 0 | 16.0 | 13446.3 | 21279.0 | 0.8719 | {'/tmp/cache/inductor': 12, '/tmp/cache/triton': 316} |
| libero_spatial | flash_triton | 0 | 20.0 | 12013.1 | 19573.8 | 0.802 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 532} |
| libero_10 | torch | 0 | 96.1 | 65109.2 | 68144.9 | 0.0869 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_goal | torch | 0 | 104.1 | 63618.4 | 66753.4 | 0.0851 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_object | torch | 0 | 98.1 | 63470.5 | 66571.7 | 0.0849 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_spatial | torch | 0 | 190.1 | 44420.2 | 47343.2 | 0.0604 | {'/tmp/cache/inductor': 0, '/tmp/cache/triton': 0} |
| libero_10 | triton | 0 | 18.0 | 10874.7 | 10874.7 | 0.4456 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 295} |
| libero_goal | triton | 0 | 20.0 | 13533.5 | 13533.5 | 0.5545 | {'/tmp/cache/inductor': 12, '/tmp/cache/triton': 323} |
| libero_object | triton | 0 | 22.0 | 9746.1 | 9746.1 | 0.3993 | {'/tmp/cache/inductor': 8, '/tmp/cache/triton': 147} |
| libero_spatial | triton | 0 | 20.0 | 12253.9 | 12253.9 | 0.5021 | {'/tmp/cache/inductor': 4, '/tmp/cache/triton': 232} |

### Latency pairs, pooled per round

| pair | ratio | 95% CI (episode bootstrap, stratified by suite) | episodes base/treat | rounds base/treat |
|---|---|---|---|---|
| pair_A_triton_over_flash_triton | 1.25 | [0.94, 1.7114] | 400/400 | 5805/6581 |
| pair_B_torch_over_flash | 0.9303 | [0.9173, 0.9434] | 400/399 | 5697/6328 |
| ratio2_torch_over_flash_triton | 0.7709 | [0.6152, 0.9956] | 400/400 | 5697/6581 |
| secondary_torch_over_triton | 0.6167 | [0.5192, 0.7425] | 400/400 | 5697/5805 |

### Upstream analyzer metrics (analyze_sweep.py @ da6cecc, reimplemented; successful episodes; warmup per task)

| method | warmup eps/task | SR mean | infer_latency_mean_ms | effective_infer_latency_mean_ms | ms/action | FR action | FR round | Acc % |
|---|---|---|---|---|---|---|---|---|
| flash | 0 | 0.9625 | 92.88 | 101.58 | 9.923 | 0.675 | 0.740 | 71.1 |
| flash | 3 | 0.9625 | 36.01 | 40.78 | 4.005 | 0.675 | 0.740 | 71.1 |
| flash_triton | 0 | 0.9450 | 68.31 | 73.69 | 7.484 | 0.666 | 0.740 | 69.5 |
| flash_triton | 3 | 0.9450 | 14.12 | 16.13 | 1.624 | 0.666 | 0.740 | 69.5 |
| torch | 0 | 0.9475 | 99.00 | 94.58 | 8.194 | 0.000 | 0.000 | - |
| torch | 3 | 0.9475 | 40.67 | 40.67 | 3.521 | 0.000 | 0.000 | - |
| triton | 0 | 0.9300 | 91.40 | 88.35 | 7.694 | 0.000 | 0.000 | - |
| triton | 3 | 0.9300 | 31.64 | 31.65 | 2.748 | 0.000 | 0.000 | - |

| pair | warmup eps/task | ratio of infer_latency_mean_ms | ratio of effective_infer_latency_mean_ms |
|---|---|---|---|
| pair_A_triton_over_flash_triton | 0 | 1.338 | 1.199 |
| pair_A_triton_over_flash_triton | 3 | 2.2404 | 1.9622 |
| pair_B_torch_over_flash | 0 | 1.0658 | 0.9311 |
| pair_B_torch_over_flash | 3 | 1.1294 | 0.9974 |
| ratio2_torch_over_flash_triton | 0 | 1.4492 | 1.2836 |
| ratio2_torch_over_flash_triton | 3 | 2.8799 | 2.5215 |
| secondary_torch_over_triton | 0 | 1.0831 | 1.0705 |
| secondary_torch_over_triton | 3 | 1.2854 | 1.285 |

### Per-suite per-round mean ratios

- libero_10: triton/flash_triton = 1.162, torch/flash_triton = 1.066
- libero_goal: triton/flash_triton = 1.111, torch/flash_triton = 0.532
- libero_object: triton/flash_triton = 1.643, torch/flash_triton = 0.949
- libero_spatial: triton/flash_triton = 1.33, torch/flash_triton = 0.555

## Diagnostic: diag_verify_profile (libero_spatial; latency-only, not a row)

```json
{
 "name": "diag_verify_profile",
 "suite": "libero_spatial",
 "present": true,
 "server_err_counts": {
  "graph_break": 0,
  "recompile": 0,
  "cudagraph_skip": 0,
  "cudagraph_record": 0
 },
 "server_err_examples": [],
 "logs_enabled": [
  "graph_breaks",
  "recompiles",
  "perf_hints",
  "cudagraphs",
  "cudagraph_static_inputs"
 ],
 "errors": [],
 "calls": {
  "verify": 160,
  "full": 48
 },
 "config": {
  "skip": 8,
  "n": 20
 },
 "dynamo": {
  "graph_break": null,
  "stats": {
   "calls_captured": 18687,
   "unique_graphs": 5
  },
  "inductor_cudagraph": {
   "cudagraph_recorded_non_static_inputs": 88
  },
  "recompiles": {}
 }
}
```

**verify**: `{"timed_n": 20, "timed_wall_ms_mean": 4.515, "timed_wall_ms_p50": 4.558, "profiled_n": 20, "kernels_per_call_mean": 376, "cuda_kernel_ms_per_call_mean": 2.233, "wall_ms_under_profiler_mean": 12.538, "runtime_api_counts_per_call": {"cudaLaunchKernel": 2.0, "cudaDeviceSynchronize": 4.0, "cudaMemcpyAsync": 41.0, "cudaGraphLaunch": 1.0}, "compiled_region_counts_per_call": {"Torch-Compiled Region: 4/0": 1.0, "cudaGraphLaunch": 1.0}}`

```
-------------------------------------------------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  
                                                   Name    Self CPU %      Self CPU   CPU total %     CPU total  CPU time avg     Self CUDA   Self CUDA %    CUDA total  CUDA time avg    # of Calls  
-------------------------------------------------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  
                                  cudaDeviceSynchronize        39.49%       2.122ms        39.49%       2.122ms     530.503us       0.000us         0.00%       0.000us       0.000us             4  
                             Torch-Compiled Region: 4/0        28.80%       1.548ms        39.99%       2.149ms       2.149ms       2.165ms        97.02%       2.227ms       2.227ms             1  
                                        cudaGraphLaunch         5.97%     320.618us         5.97%     320.618us     320.618us       0.000us         0.00%       0.000us       0.000us             1  
                               TorchDynamo Cache Lookup         5.91%     317.810us         5.91%     317.810us     317.810us       0.000us         0.00%       0.000us       0.000us             1  
                                       cudaLaunchKernel         5.46%     293.591us         5.46%     293.591us     146.796us       0.000us         0.00%       0.000us       0.000us             2  
                                           Unrecognized         5.25%     282.124us         5.25%     282.124us     282.124us       0.000us         0.00%       0.000us       0.000us             1  
                                        cudaMemcpyAsync         3.04%     163.554us         3.04%     163.554us       3.989us       0.000us         0.00%       0.000us       0.000us            41  
                                            aten::copy_         1.80%      96.511us        10.30%     553.656us      12.876us      66.562us         2.98%      66.562us       1.548us            43  
                                        aten::unsqueeze         1.28%      68.967us         1.64%      88.125us       1.207us       0.000us         0.00%       0.000us       0.000us            73  
                                           aten::select         0.84%      44.963us         1.00%      53.482us       1.486us       0.000us         0.00%       0.000us       0.000us            36  
                                   aten::_foreach_copy_         0.64%      34.586us         5.21%     280.057us     280.057us       0.000us         0.00%      62.018us      62.018us             1  
                                       aten::as_strided         0.54%      29.051us         0.54%      29.051us       0.262us       0.000us         0.00%       0.000us       0.000us           111  
-------------------------------------------------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  
Self CPU time total: 5.373ms
Self CUDA time total: 2.232ms

```

**full**: `{"timed_n": 20, "timed_wall_ms_mean": 41.19, "timed_wall_ms_p50": 40.949, "profiled_n": 20, "kernels_per_call_mean": 4634, "cuda_kernel_ms_per_call_mean": 36.932, "wall_ms_under_profiler_mean": 77.777, "runtime_api_counts_per_call": {"cudaDeviceSynchronize": 8.0, "cudaLaunchKernel": 9.0, "cudaMemcpyAsync": 117.0, "cudaGraphLaunch": 3.0}, "compiled_region_counts_per_call": {"Torch-Compiled Region: 0/0": 1.0, "CompiledFunction": 1.0, "cudaGraphLaunch": 3.0, "Torch-Compiled Region: 1/0": 1.0, "Torch-Compiled Region: 2/0": 1.0}}`

```
-------------------------------------------------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  
                                                   Name    Self CPU %      Self CPU   CPU total %     CPU total  CPU time avg     Self CUDA   Self CUDA %    CUDA total  CUDA time avg    # of Calls  
-------------------------------------------------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  
                                  cudaDeviceSynchronize        80.51%      35.708ms        80.51%      35.708ms       4.463ms       0.000us         0.00%       0.000us       0.000us             8  
                                        cudaGraphLaunch         8.77%       3.889ms         8.77%       3.889ms       1.296ms       0.000us         0.00%       0.000us       0.000us             3  
                               TorchDynamo Cache Lookup         2.01%     891.236us         2.01%     891.236us     297.079us       0.000us         0.00%       0.000us       0.000us             3  
                                       CompiledFunction         1.89%     839.216us         4.25%       1.884ms       1.884ms       6.007ms        16.15%       6.013ms       6.013ms             1  
                             Torch-Compiled Region: 2/0         1.16%     512.347us         7.66%       3.397ms       3.397ms      17.281ms        46.47%      17.324ms      17.324ms             1  
                                        cudaMemcpyAsync         1.13%     500.774us         1.13%     500.774us       4.280us       0.000us         0.00%       0.000us       0.000us           117  
                                       cudaLaunchKernel         0.82%     362.876us         0.82%     362.876us      40.320us       0.000us         0.00%       0.000us       0.000us             9  
                             Torch-Compiled Region: 0/0         0.80%     354.808us         5.05%       2.239ms       2.239ms       0.000us         0.00%       6.013ms       6.013ms             1  
                                           Unrecognized         0.65%     289.009us         0.65%     289.009us     289.009us       0.000us         0.00%       0.000us       0.000us             1  
                                            aten::copy_         0.60%     268.150us         2.49%       1.104ms       9.120us     164.035us         0.44%     164.035us       1.356us           121  
                                    aten::empty_strided         0.47%     208.752us         0.47%     208.752us       2.747us       0.000us         0.00%       0.000us       0.000us            76  
                             Torch-Compiled Region: 1/0         0.34%     149.808us         1.12%     497.697us     497.697us      13.710ms        36.87%      13.717ms      13.717ms             1  
-------------------------------------------------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  ------------  
Self CPU time total: 44.353ms
Self CUDA time total: 37.187ms

```

## Shards and cost

| shard | container s | est $ | error |
|---|---|---|---|
| paired__libero_spatial | 1200.4 | 0.812 |  |
| paired__libero_object | 1007.1 | 0.681 |  |
| paired__libero_goal | 928.8 | 0.628 |  |
| paired__libero_10 | 1508.0 | 1.020 |  |
| main__torch__libero_10 | 994.4 | 0.673 |  |
| main__triton__libero_10 | 859.2 | 0.581 |  |
| main__flash__libero_10 | 978.3 | 0.662 |  |
| main__flash_triton__libero_10 | 862.5 | 0.583 |  |
| main__torch__libero_goal | 629.1 | 0.426 |  |
| main__triton__libero_goal | 518.4 | 0.351 |  |
| main__flash__libero_goal | 656.8 | 0.444 |  |
| main__flash_triton__libero_goal | 553.9 | 0.375 |  |
| main__torch__libero_object | 618.3 | 0.418 |  |
| main__triton__libero_object | 535.3 | 0.362 |  |
| main__flash__libero_object | 572.4 | 0.387 |  |
| main__flash_triton__libero_object | 491.2 | 0.332 |  |
| main__torch__libero_spatial | 678.5 | 0.459 |  |
| main__triton__libero_spatial | 567.1 | 0.384 |  |
| main__flash__libero_spatial | 543.7 | 0.368 |  |
| main__flash_triton__libero_spatial | 567.9 | 0.384 |  |

Estimated from container time: $10.33. Billing snapshots: billing_before.txt / billing_after.txt (billing can lag).
