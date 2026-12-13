// The ONLY place our measured numbers enter the explainer page.
// Filled 2026-12-10 from the reproduction repo: results/full/20261210-1809-full/{explainer.json,report.md},
// headline numbers exactly as in VERDICT.md / README.md. null renders as a visible "TBD" chip.
// Key meanings and sources: PLACEHOLDERS.md. CI values are [low, high]. Precision follows the source.
window.RESULTS = {
  // Run context
  RUN_ID: "20261210-1809-full",
  RUN_MODE: "full",
  HARDWARE: "Modal NVIDIA L40S",
  SOFTWARE: "upstream dexmal/realtime-vla-flash@da6cecc + patches/ (none touch the server, policy or timing), released drafts Dexmal/RealtimeVLA-Flash@77b9a6f, one launcher for all methods (D-013), seed 7, tau 0.15",
  SUITES_RUN: "spatial, object, goal, libero_10",
  N_EPISODES_SR: 2000,        // per method: 10 tasks x 50 trials per suite (per-method containers)
  N_EPISODES_LATENCY: 400,    // per method: tasks 0 and 5 x 50 trials per suite (same-GPU shards)

  // Success rate %, per-method containers, n = 2,000 each, Wilson 95% CI (report.md "Success rates")
  SR_TORCH: 94.1, SR_TORCH_CI: [92.98, 95.05],
  SR_TRITON: 93.6, SR_TRITON_CI: [92.44, 94.59],
  SR_FLASH: 93.7, SR_FLASH_CI: [92.55, 94.68],
  SR_FLASH_TRITON: 93.1, SR_FLASH_TRITON_CI: [91.90, 94.13],

  // Upstream analyzer (effective_infer_latency_mean_ms, 3 warmup episodes per task, successful
  // episodes), same-GPU shards: the paper-comparable latency and speedup vs our Torch-pi0 (README Table 1)
  LAT_MS_TORCH: 40.37, LAT_MS_TRITON: 32.00, LAT_MS_FLASH: 24.09, LAT_MS_FLASH_TRITON: 15.46,
  SPEEDUP_TRITON: 1.26, SPEEDUP_FLASH: 1.68, SPEEDUP_FLASH_TRITON: 2.61,

  // Frozen rule (warm requests, warmup cut once per server process), same-GPU shards, per replanning round
  ROUND_MS_TORCH: 40.17, ROUND_MS_TRITON: 35.79, ROUND_MS_FLASH: 25.70, ROUND_MS_FLASH_TRITON: 21.21,
  ROUND_P99_MS_TORCH: 41.99, ROUND_P99_MS_TRITON: 32.51, ROUND_P99_MS_FLASH: 56.31, ROUND_P99_MS_FLASH_TRITON: 40.06,
  ROUND_P50_MS_FLASH: 15.37, ROUND_P50_MS_FLASH_TRITON: 7.68,
  REQ_MS_FLASH: 22.29, REQ_MS_FLASH_TRITON: 18.66,
  ACT_MS_TORCH: 3.461, ACT_MS_TRITON: 3.089, ACT_MS_FLASH: 2.702, ACT_MS_FLASH_TRITON: 2.265,  // ms per executed action

  // Ratios the verdict uses (baseline / FLASH, per round, same-GPU, 95% CI by episode bootstrap within suite)
  PAIR_A_FROZEN: 1.687, PAIR_A_FROZEN_CI: [1.306, 2.177],
  PAIR_A_PERTASK: 1.934, PAIR_A_PERTASK_CI: [1.886, 1.984],
  PAIR_A_UPSTREAM: 2.07,
  PAIR_B_FROZEN: 1.563, PAIR_B_FROZEN_CI: [1.506, 1.611],
  PAIR_B_PERTASK: 1.563, PAIR_B_PERTASK_CI: [1.506, 1.611],
  PAIR_B_UPSTREAM: 1.68,
  RATIO2_FROZEN: 1.894, RATIO2_FROZEN_CI: [1.503, 2.370],
  RATIO2_PERTASK: 2.438, RATIO2_PERTASK_CI: [2.377, 2.501],
  RATIO2_UPSTREAM: 2.61,
  // Pair B with upstream's documented launch (reduced run, same-GPU; VERDICT.md)
  PAIR_B_DOC_LAUNCH: 0.94, PAIR_B_DOC_LAUNCH_CI: [0.87, 0.99],

  // Success-rate drop, baseline minus FLASH, percentage points (per-method containers)
  SR_DROP_A_PP: 0.5, SR_DROP_A_PP_CI: [-1.04, 2.04],
  SR_DROP_B_PP: 0.4, SR_DROP_B_PP_CI: [-1.08, 1.88],
  SR_MDE80_PP: 2.1,

  // Finding: tail latency (README Finding 2), FLASH-pi0, same-GPU
  REJECT_PCT_FLASH: 18.7, REJECT_K_FLASH: 1047, DRAFT_N_FLASH: 5612,

  // Finding: Triton per-task setup cost (per_task_setup.md; first request of each new task, n = 40 per method)
  SETUP_N: 40,
  SETUP_P50_S_TRITON: 6.25, SETUP_P99_S_TRITON: 9.70, SETUP_MAX_S_TRITON: 10.13,
  SETUP_P50_S_FLASH_TRITON: 6.32,
  SETUP_STAGED_P50_MS_TRITON: 32.3,
  SETUP_P50_MS_TORCH: 41.0,

  // Step-5 model inputs, same-GPU shards (explainer.json): warm full / draft request means,
  // P(L > 0) over all draft requests, mean of min(L, 12) over drafts with L > 0 (from L_hist)
  COST_FULL_MS_TRITON: 43.126, COST_FLASH_MS_TRITON: 8.921, ACCEPT_RATE_TRITON: 0.832, MEAN_L_TRITON: 8.531, N_REQ_TRITON: 8035,
  COST_FULL_MS_COMPILED: 41.068, COST_FLASH_MS_COMPILED: 14.597, ACCEPT_RATE_COMPILED: 0.8134, MEAN_L_COMPILED: 8.699, N_REQ_COMPILED: 7897,
  // Rounds forced onto the full route (episode start + periodic refresh + other), same-GPU shards,
  // all 400 episodes: explainer/forced_share.py over logs/20261210-1809-full (read-only).
  ROUNDS_N_TRITON: 7077, FORCED_K_TRITON: 1326, FORCED_START_TRITON: 400, FORCED_PERIODIC_TRITON: 925, FORCED_OTHER_TRITON: 1,
  ROUNDS_N_COMPILED: 6868, FORCED_K_COMPILED: 1256, FORCED_START_COMPILED: 400, FORCED_PERIODIC_COMPILED: 853, FORCED_OTHER_COMPILED: 3,
  // Warm full requests, Triton-pi0 vs FLASH+Triton-pi0 servers, same-GPU shards: count, and mean
  // sample_actions_ms without the per-task setup requests that fall after the warmup cut-off
  // (4 per server): explainer/full_cost_gap.py over logs/20261210-1809-full (read-only).
  FULL_N_TRITON: 5493, FULL_N_FLASH_TRITON: 2288, FULL_SETUP_K: 4,
  FULL_MS_NOSETUP_TRITON: 31.86, FULL_MS_NOSETUP_FLASH_TRITON: 31.75,

  // Per-task view (warmup cut per server process and task), same-GPU, per round mean (README "Latency by method")
  ROUND_PT_MS_TORCH: 40.17, ROUND_PT_MS_TRITON: 31.86, ROUND_PT_MS_FLASH: 25.70, ROUND_PT_MS_FLASH_TRITON: 16.47,

  // Verdict (VERDICT.md)
  VERDICT_OVERALL: "Inconclusive",
  VERDICT_SUB: "Nothing was falsified.",
  VERDICT_REASON: "Under upstream's own analyzer the FLASH speedups match the paper (2.07x vs 2.08x for FLASH+Triton-π0 vs Triton-π0; 1.68x vs 1.66x for FLASH-π0 vs Torch-π0) with no meaningful success-rate loss. The label is inconclusive because of interval width (pair A's success-rate drop has a 95% CI upper bound of 2.04 points) and the per-task warmup accounting for pair A.",
  VERDICT_PAIR_A: "Inconclusive (the two latency views disagree; the success-rate criterion just misses)",
  VERDICT_PAIR_B: "Consistent with the claim (under the launcher)",
  VERDICT_RATIO2: "Secondary; inconclusive under our own criteria",

  // Sample episodes (pilot run, FLASH+Triton-pi0, one successful episode per suite)
  SAMPLES_RUN_ID: "20261211-0446-pilot",
  SAMPLES_BASE_URL: "https://huggingface.co/datasets/causalerror/vla-flash-repro-runs/resolve/0309935aa12c3e3111c714bccfd0f56ece23f215/samples/20261211-0446-pilot/",
  SAMPLES_FILES: [
    ["libero_spatial", "libero_spatial__flash_triton__task00_ep000_success.mp4"],
    ["libero_object", "libero_object__flash_triton__task00_ep000_success.mp4"],
    ["libero_goal", "libero_goal__flash_triton__task00_ep000_success.mp4"],
    ["libero_10", "libero_10__flash_triton__task00_ep000_success.mp4"],
  ],
  SAMPLES_FOLDER_URL: "https://huggingface.co/datasets/causalerror/vla-flash-repro-runs/tree/0309935aa12c3e3111c714bccfd0f56ece23f215/samples/20261211-0446-pilot",

  // Links
  REPRO_SPACE_URL: "https://huggingface.co/spaces/causalerror/vla-flash-repro",
  REPO_URL: "https://github.com/netwrkerror/vla-flash-repro",
};
