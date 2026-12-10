# Failed attempt (kept as a record)

Modal stopped the app about 13 minutes in: "Stopping app - local client disconnected". run.py ran
the app attached to the local process, so all 10 running containers were terminated; run.py then
crashed spawning the next shard (`ConflictError: The app is stopped or disabled`). Cost ≈ $6.57
(billing 16.34 → 22.91). The same cause ended diagnostic 3's first container
(`logs/20261210-1442-diag3`).

Partial data: 4 same-GPU processes completed one method each (100 episodes); 6 main shards ran
72–183 episodes. Not used for any result: same-GPU ratios need all four methods on one GPU.

Fix: run.py now uses a detached app, records every call id in calls.json, retries transient
polling errors, and supports `run.py --resume logs/<run>`.
