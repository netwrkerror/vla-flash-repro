# Verdict: Realtime-VLA FLASH (arXiv 2605.13778), Table 1, on an NVIDIA L40S

**Label (hackathon criterion): inconclusive. Nothing was falsified.**

Under upstream's own analyzer (`analyze_sweep.py`, 3 warmup episodes per task), the FLASH
speedups match the paper: **2.07x vs 2.08x** (FLASH+Triton-π0 vs Triton-π0) and **1.68x vs
1.66x** (FLASH-π0 vs Torch-π0), with no meaningful success-rate loss (0.5 and 0.4 points). The
label is inconclusive because of interval width (for pair A, the 95% CI on the success-rate drop
reaches 2.04 points, just above the 2-point threshold) and the per-task warmup accounting for
pair A (the frozen rule and the per-task view disagree, decision D-014).

Run: `logs/20261210-1809-full`, report `results/full/20261210-1809-full/report.md`. Modal L40S,
upstream `dexmal/realtime-vla-flash@da6cecc` plus the patches in `patches/` (none touch the server,
the policy or timing), released draft checkpoints `Dexmal/RealtimeVLA-Flash@77b9a6f`, all methods
started through the same launcher (D-013), seed 7, tau 0.15 and per-suite settings from upstream's
`main_exp.json`. Same-GPU shards (latency verdict): tasks 0 and 5 × 50 trials per suite, 400
episodes per method. Per-method containers (success rates): 10 tasks × 50 trials per suite, 2,000
episodes per method. Criteria: [VERDICT_CRITERIA.md](VERDICT_CRITERIA.md), frozen 2026-12-09
before any non-smoke run (D-012); one dated change after freeze (D-014).

## Hackathon criterion, per pair

The criterion, verbatim: *"Refuted if either holds, using the same pi0 checkpoint and GPU class:
(1) adding FLASH cuts average replanning latency by clearly less than ~1.5x relative to the same
backend without FLASH, e.g. FLASH-pi0 not clearly below ~40 ms when Torch-pi0 takes ~58 ms; or (2)
reaching that latency costs more than ~2 points of average LIBERO success rate relative to the
baseline."* Our reading of "clearly" and "~" is fixed in VERDICT_CRITERIA.md.

| | Pair A: FLASH+Triton-π0 vs Triton-π0 | Pair B: FLASH-π0 vs Torch-π0 |
|---|---|---|
| (1) latency, frozen rule (same-GPU, per replanning round) | 1.687x [1.306, 2.177]: **inconclusive** | 1.563x [1.506, 1.611]: **met** |
| (1) latency, per-task warmup view (sensitivity) | 1.934x [1.886, 1.984]: met | 1.563x [1.506, 1.611]: met |
| (2) success-rate drop (per-method containers, n = 2,000 each) | 0.5 pp [−1.04, 2.04]: **inconclusive** | 0.4 pp [−1.08, 1.88]: **met** |
| **Pair label** | **Inconclusive** (D-014: the two latency views disagree; criterion 2 just misses) | **Consistent with the claim (under the launcher)** |

**Overall label: inconclusive** (pair A). Falsified would need criterion (1) or (2) refuted for
either pair; verified would need both criteria met for both pairs.

**Pair B depends on how the server is started.** The headline above uses the launcher adopted in
D-013. With upstream's documented launch (`python scripts/spec/spec_serve_policy.py`), the reduced
run measured pair B at **0.94x [0.87, 0.99]** (same-GPU) and 0.93x [0.92, 0.94] (per-method
containers, n = 400 episodes per method) on the L40S: no speedup. In our environment the FLASH-π0
speedup appears only under the launcher; the mechanism is not identified (README, "Setup fix").

## Upstream's own analyzer (rule 5, for comparison with the paper's numbers)

`analyze_sweep.py @ da6cecc` formulas, reimplemented in `analysis/upstream_metrics.py`
(successful episodes only, warmup counted per task). Ratios of `effective_infer_latency_mean_ms`
(mean over suites):

| | warmup 0 eps/task | warmup 3 eps/task | paper |
|---|---|---|---|
| Pair A, same-GPU | 1.26 | **2.07** | 2.08 |
| Pair B, same-GPU | 1.11 | **1.68** | 1.66 |
| Ratio 2 (Torch-π0 / FLASH+Triton-π0), same-GPU | 2.41 | 2.61 | 3.04 |
| Pair A, per-method containers | – | 2.01 | 2.08 |
| Pair B, per-method containers | – | 1.63 | 1.66 |

Warmup 0 keeps each process's compile time and the Triton per-task setup cost in the averages;
warmup 3 drops the first three episodes of each task, as upstream's analyzer does by default when
run standalone.

## Our own criteria (alongside; do not set the label)

| | Result | Our label |
|---|---|---|
| Ratio 1 (= pair A), same-GPU, frozen rule | 1.687x [1.306, 2.177]: point in [1.66, 2.50], CI lower bound ≤ 1.5 | Inconclusive |
| Ratio 2 (Torch-π0 / FLASH+Triton-π0), same-GPU, frozen rule | 1.894x [1.503, 2.370]: below the verified band [2.43, 3.65], CI upper bound ≥ 2.0 | Inconclusive |
| Success rate, FLASH+Triton-π0 vs Triton-π0, pooled | drop 0.5 pp (≤ 2 pp) | Verified |
| **Overall (our criteria)** | ratio 1 inconclusive | **Partially reproduced / inconclusive** |

Ratio 2 is secondary: it mixes the FLASH effect with the gain of Triton kernels over our
Torch-π0, which is hardware- or baseline-dependent. Our Torch-π0 (torch.compile max-autotune,
40.37 ms under upstream's analyzer) may be a stronger baseline than the paper's undefined one
(58.0 ms on an RTX 4090D). Pair B is unaffected: both sides use the same compiled backend (README,
Finding 5).

## Scope and limits

- Hardware: Modal NVIDIA L40S (Ada, sm_89). Same GPU class as the paper's RTX 4090D is our
  reading. Absolute milliseconds are not compared.
- Torch-π0 is our definition (upstream's `--backend compiled --force-full-each-round`,
  torch.compile max-autotune, π0 in bf16); the paper does not define it.
- Released draft checkpoints; no retraining. Whether they are the exact weights behind Table 1 is
  unknown.
- The launcher (D-013) is a setup choice made after diagnosing a launch-path sensitivity; its
  mechanism is not identified. Both launches are reported.
- Pair A's frozen-rule result depends on how many trials each task gets, because the Triton
  backend pays a one-time setup on each new task (README finding).
