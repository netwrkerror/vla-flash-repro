# Diagnostic 3: launch path x compile cache (libero_spatial, L40S)

Warm requests; p50 of upstream server-side timers. `restored` = smoke cache archives, copied per
process (diag 3) or shared within the container (reduced run). Latency-only, never a row.

| source | method | condition | startup s | 1st req s | warm draft n | verify p50 ms | draft req p50 ms | full req p50 ms | new cache files | dynamo graphs |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261210-1442-diag3 | flash | launcher_wrapped | 96.05 | 80.2 | 34 | 4.95 | 17.06 | 41.81 | 0 | 5 |
| 20261210-1442-diag3 | flash | row_restored | 96.06 | 64.5 | 31 | 32.51 | 43.35 | 40.51 | 0 | None |
| 20261210-1442-diag3 | torch | launcher_logs | 90.05 | 76.6 | 0 | None | None | 41.84 | 0 | 3 |
| 20261210-1513-diag3b-2 | flash | launcher_logs | 100.07 | 79.3 | 34 | 4.89 | 15.63 | 41.97 | 0 | 5 |
| 20261210-1513-diag3b-2 | flash | row_empty | 96.05 | 831.7 | 30 | 32.54 | 43.54 | 40.6 | 12968 | None |
| 20261210-1513-diag3b-2 | torch | launcher_wrapped | 96.07 | 81.7 | 0 | None | None | 42.88 | 0 | 3 |
| 20261210-1513-diag3b-2 | torch | row_restored | 90.05 | 65.6 | 0 | None | None | 40.5 | 0 | None |
| 20261210-1623-diag3c | flash | launcher_nologs | 100.07 | 53.6 | 35 | 4.17 | 13.96 | 40.1 | 0 | None |
| 20261210-1623-diag3c | flash | row_torchlogs | 96.06 | 55.1 | 34 | 18.86 | 29.35 | 40.3 | 0 | None |
| 20261210-1623-diag3c | flash_triton | launcher_logs | 16.01 | 13.0 | 51 | 2.08 | 7.66 | 31.52 | 411 | 8 |
| 20261210-1623-diag3c | flash_triton | launcher_nologs | 16.01 | 13.0 | 30 | 2.07 | 7.62 | 31.71 | 411 | None |
| 20261210-1623-diag3c | flash_triton | row_restored | 20.01 | 13.4 | 6 | 2.07 | 7.64 | 31.73 | 411 | None |
| 20261210-1318-reduced-2 | flash | row_restored_shared (reduced) | 84.04 | 43.2 | 320 | 16.35 | 26.39 | 39.89 | 0 | None |
| 20261210-1318-reduced-2 | flash | row_restored_shared (reduced) | 84.04 | 42.6 | 1018 | 16.36 | 26.66 | 40.09 | 0 | None |
| 20261210-1318-reduced-2 | torch | row_restored_shared (reduced) | 84.05 | 43.1 | 0 | None | None | 40.12 | 0 | None |
| 20261210-1318-reduced-2 | torch | row_restored_shared (reduced) | 190.1 | 44.4 | 0 | None | None | 40.32 | 0 | None |
| 20261210-1318-reduced-2 | flash | launcher_wrapped_shared (diag 2) | 86.05 | 47.5 | 203 | 4.66 | 15.26 | 42.8 | 0 | 5 |
