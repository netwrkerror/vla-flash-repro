# Finding: Triton per-task setup cost (20261210-1809-full)

First request of each new task after the first task of each server process (the first task is
process warmup), all processes; server-side `sample_actions_ms`. `total_ms` is upstream's staged
timer for the same requests: when it stays ~normal, the cost sits outside the staged stages.

| method | backend | n | min | p50 | mean | p99 | max | total_ms p50 | first draft/task p50 | first draft/task max |
|---|---|---|---|---|---|---|---|---|---|---|
| flash | compiled | 40 | 40.09 | 41.67 | 41.48 | 43.39 | 43.74 | 40.61 | 15.44 | 16.46 |
| flash_triton | triton | 40 | 32.27 | 6319.57 | 6154.72 | 9611.94 | 9627.47 | 32.01 | 714.25 | 3070.86 |
| torch | compiled | 40 | 40.34 | 41.03 | 41.16 | 42.35 | 42.35 | 40.06 | - | - |
| triton | triton | 40 | 35.31 | 6252.89 | 5709.57 | 9698.23 | 10127.97 | 32.32 | - | - |

Per process: warm p99 with and without the first request / first draft of each task.

| kind | suite | method | tasks | warm p99 ms | warm p99 without first-per-task ms |
|---|---|---|---|---|---|
| main | libero_10 | flash | 10 | 43.21 | 43.21 |
| main | libero_goal | flash | 10 | 41.04 | 41.04 |
| main | libero_object | flash | 10 | 42.44 | 42.44 |
| main | libero_spatial | flash | 10 | 43.15 | 43.16 |
| main | libero_10 | flash_triton | 10 | 31.99 | 31.99 |
| main | libero_goal | flash_triton | 10 | 32.48 | 32.46 |
| main | libero_object | flash_triton | 10 | 31.51 | 31.51 |
| main | libero_spatial | flash_triton | 10 | 31.99 | 31.98 |
| main | libero_10 | torch | 10 | 45.16 | 45.17 |
| main | libero_goal | torch | 10 | 43.19 | 43.19 |
| main | libero_object | torch | 10 | 41.95 | 41.95 |
| main | libero_spatial | torch | 10 | 41.5 | 41.5 |
| main | libero_10 | triton | 10 | 32.32 | 32.3 |
| main | libero_goal | triton | 10 | 32.44 | 32.44 |
| main | libero_object | triton | 10 | 32.16 | 32.16 |
| main | libero_spatial | triton | 10 | 32.57 | 32.56 |
| paired | libero_10 | flash_triton | 2 | 31.59 | 31.59 |
| paired | libero_10 | torch | 2 | 41.16 | 41.16 |
| paired | libero_10 | triton | 2 | 31.54 | 31.54 |
| paired | libero_10 | flash | 2 | 41.07 | 41.07 |
| paired | libero_goal | flash | 2 | 41.84 | 41.84 |
| paired | libero_goal | flash_triton | 2 | 32.25 | 32.24 |
| paired | libero_goal | torch | 2 | 42.74 | 42.74 |
| paired | libero_goal | triton | 2 | 32.26 | 32.26 |
| paired | libero_object | triton | 2 | 32.37 | 32.37 |
| paired | libero_object | flash | 2 | 41.13 | 41.13 |
| paired | libero_object | flash_triton | 2 | 32.29 | 32.29 |
| paired | libero_object | torch | 2 | 42.21 | 42.21 |
| paired | libero_spatial | torch | 2 | 41.73 | 41.73 |
| paired | libero_spatial | triton | 2 | 32.63 | 32.62 |
| paired | libero_spatial | flash | 2 | 41.21 | 41.21 |
| paired | libero_spatial | flash_triton | 2 | 32.5 | 32.49 |
