// The ONLY place our measured numbers enter the explainer page.
// Every value is null until it is filled from the reproduction's results/<mode>/report.json.
// null renders on the page as a visible "TBD" chip; hover shows the {{KEY}}.
// Key meanings and sources: PLACEHOLDERS.md. CI values are [low, high].
window.RESULTS = {
  // Run context: every number on the page carries these.
  RUN_ID: null,
  RUN_MODE: null,
  HARDWARE: null,
  SOFTWARE: null,
  SUITES_RUN: null,
  N_EPISODES_PER_METHOD: null,

  // Table 1 rows: pooled success rate (%) over the suites run, with 95% Wilson CI.
  SR_TORCH: null, SR_TORCH_CI: null,
  SR_TRITON: null, SR_TRITON_CI: null,
  SR_FLASH: null, SR_FLASH_CI: null,
  SR_FLASH_TRITON: null, SR_FLASH_TRITON_CI: null,

  // Table 1 rows: warm latency means (ms), successful episodes.
  REQ_MS_TORCH: null, ROUND_MS_TORCH: null,
  REQ_MS_TRITON: null, ROUND_MS_TRITON: null,
  REQ_MS_FLASH: null, ROUND_MS_FLASH: null,
  REQ_MS_FLASH_TRITON: null, ROUND_MS_FLASH_TRITON: null,

  // Speedup vs our Torch-pi0, per replanning round, with 95% bootstrap CI.
  SPEEDUP_TRITON: null, SPEEDUP_TRITON_CI: null,
  SPEEDUP_FLASH: null, SPEEDUP_FLASH_CI: null,
  SPEEDUP_FLASH_TRITON: null, SPEEDUP_FLASH_TRITON_CI: null,

  // Primary ratios (per round; paired shards).
  RATIO_FLASH_TRITON: null, RATIO_FLASH_TRITON_CI: null,                    // FLASH+Triton vs Triton (paper 2.08x)
  RATIO_FLASH_TRITON_REQ: null,                                             // same, per request
  RATIO_FLASH_TRITON_VS_TORCH: null, RATIO_FLASH_TRITON_VS_TORCH_CI: null,  // vs Torch (paper 3.04x)

  // Success-rate difference, FLASH+Triton minus Triton, percentage points.
  SR_DELTA_PP: null, SR_DELTA_PP_CI: null,

  // Inputs for the step-5 model, per backend (warm requests, all episodes).
  COST_FULL_MS_TRITON: null, COST_FLASH_MS_TRITON: null, ACCEPT_RATE_TRITON: null, MEAN_L_TRITON: null, N_REQ_TRITON: null,
  COST_FULL_MS_COMPILED: null, COST_FLASH_MS_COMPILED: null, ACCEPT_RATE_COMPILED: null, MEAN_L_COMPILED: null, N_REQ_COMPILED: null,

  // Verdict (from VERDICT.md).
  VERDICT_OVERALL: null,
  VERDICT_RATIO1: null,
  VERDICT_RATIO2: null,
  VERDICT_SR: null,
  VERDICT_REASON: null,

  // Links (filled when the Spaces/repo are public).
  REPRO_SPACE_URL: null,
  REPO_URL: null,
};
