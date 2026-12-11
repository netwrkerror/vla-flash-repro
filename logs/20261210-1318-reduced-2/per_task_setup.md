# Finding: Triton per-task setup cost (20261210-1318-reduced-2)

First request of each new task after the first task of each server process (the first task is
process warmup), all processes; server-side `sample_actions_ms`. `total_ms` is upstream's staged
timer for the same requests: when it stays ~normal, the cost sits outside the staged stages.

| method | backend | n | min | p50 | mean | p99 | max | total_ms p50 | first draft/task p50 | first draft/task max |
|---|---|---|---|---|---|---|---|---|---|---|
| flash | compiled | 72 | 39.8 | 40.3 | 40.36 | 41.12 | 41.5 | 39.4 | 27.66 | 48.31 |
| flash_triton | triton | 72 | 32.2 | 5548.13 | 5167.2 | 9257.12 | 9641.95 | 32.18 | 764.39 | 2971.38 |
| torch | compiled | 72 | 40.01 | 40.4 | 40.62 | 45.44 | 46.55 | 39.51 | - | - |
| triton | triton | 72 | 31.94 | 5758.74 | 5184.81 | 9494.0 | 9532.92 | 32.08 | - | - |

Per process: warm p99 with and without the first request / first draft of each task.

| kind | suite | method | tasks | warm p99 ms | warm p99 without first-per-task ms |
|---|---|---|---|---|---|
| main | libero_10 | flash | 10 | 48.49 | 48.49 |
| main | libero_goal | flash | 10 | 49.52 | 49.53 |
| main | libero_object | flash | 10 | 40.38 | 40.38 |
| main | libero_spatial | flash | 10 | 40.83 | 40.83 |
| main | libero_10 | flash_triton | 10 | 32.09 | 32.07 |
| main | libero_goal | flash_triton | 10 | 755.75 | 32.33 |
| main | libero_object | flash_triton | 10 | 123.68 | 31.89 |
| main | libero_spatial | flash_triton | 10 | 744.39 | 32.44 |
| main | libero_10 | torch | 10 | 45.28 | 45.29 |
| main | libero_goal | torch | 10 | 45.3 | 45.2 |
| main | libero_object | torch | 10 | 41.65 | 41.65 |
| main | libero_spatial | torch | 10 | 40.92 | 40.92 |
| main | libero_10 | triton | 10 | 31.84 | 31.81 |
| main | libero_goal | triton | 10 | 32.68 | 32.14 |
| main | libero_object | triton | 10 | 32.19 | 32.1 |
| main | libero_spatial | triton | 10 | 32.37 | 32.18 |
| paired | libero_10 | flash_triton | 10 | 2826.83 | 32.17 |
| paired | libero_10 | torch | 10 | 41.35 | 41.36 |
| paired | libero_10 | triton | 10 | 33.38 | 32.24 |
| paired | libero_10 | flash | 10 | 67.6 | 68.01 |
| paired | libero_goal | flash | 10 | 40.9 | 40.92 |
| paired | libero_goal | flash_triton | 10 | 6450.97 | 32.53 |
| paired | libero_goal | torch | 10 | 40.74 | 40.74 |
| paired | libero_goal | triton | 10 | 6158.61 | 32.62 |
| paired | libero_object | triton | 10 | 4232.64 | 32.79 |
| paired | libero_object | flash | 10 | 40.59 | 40.56 |
| paired | libero_object | flash_triton | 10 | 3398.37 | 32.62 |
| paired | libero_object | torch | 10 | 40.96 | 40.96 |
| paired | libero_spatial | torch | 10 | 41.04 | 41.05 |
| paired | libero_spatial | triton | 10 | 7465.24 | 33.03 |
| paired | libero_spatial | flash | 10 | 40.77 | 40.73 |
| paired | libero_spatial | flash_triton | 10 | 6138.86 | 32.96 |
