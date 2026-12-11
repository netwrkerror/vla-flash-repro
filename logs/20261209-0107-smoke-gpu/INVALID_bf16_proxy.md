# INVALID: bf16 synthetic-input proxy in this run

Files: `remote/20261209-0107-smoke/smoke/attempt-1/bf16_check.out` (the `"proxy"` block) and
the same block inside `remote/20261209-0107-smoke/smoke/attempt-1/summary.json`.

**Status:** invalid; kept unchanged as a record, not deleted. Do not quote these numbers.

**What it was:** the compiled-path draft head in its runtime dtype vs a bf16 copy of itself, fed
synthetic N(0,1) prefix embeddings, comparing action outputs against tau_radius = 0.15.

**Why invalid:** the outputs averaged 18.9–26.2 in absolute value (max abs diff 55–130), while
real normalized LIBERO actions are O(1). Random prefixes are far out of distribution, so the
differences say nothing about real draft behaviour or acceptance rates.

**Replaced by:** whole-model dtype counts (commit `98b56ca`, run `logs/20261209-0114-smoke-gpu`)
and, from the pilot on, measured acceptance rates per backend (fp32 draft on compiled vs bf16
on Triton).

The rest of this run's outputs (dtype facts, tokenizer check, server startup) are valid; the
render check and both clients failed for the reason in NOTES Session 2 (glibc 2.41 + torch 1.11).
