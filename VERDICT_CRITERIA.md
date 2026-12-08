# Verdict criteria (DRAFT, not yet accepted)

**Status:** draft, proposed 2026-11-25. Nothing here is binding until it is accepted and
logged as a dated decision. Once accepted, these criteria are frozen **before the first
real run**. Any later change needs a new dated decision that says why, and the write-up
reports both the original and the changed criteria.

The claim being tested is Table 1 of Realtime-VLA FLASH (arXiv 2605.13778): LIBERO, π0,
RTX 4090D.

| Method | Avg SR % | Avg latency ms | Speedup |
|---|---|---|---|
| Torch-π0 | 94.1 | 58.0 | 1.00x |
| Triton-π0 | 94.2 | 39.7 | 1.46x |
| FLASH-π0 | 93.4 | 34.9 | 1.66x |
| FLASH+Triton-π0 | 93.8 | 19.1 | 3.04x |

## General rules

1. **Ratios, not milliseconds.** Our hardware (NVIDIA L4) is not the paper's (RTX 4090D),
   so absolute latency is not compared. Each speedup is measured as baseline ÷ treatment,
   on the same machine, in the same session, with the same software versions.
2. **Every ratio has a 95% CI** from a percentile bootstrap (`harness/stats.py`,
   `bootstrap_ratio_ci`, 10,000 resamples, fixed seed). Resample **per-episode means**,
   not individual requests, because requests within one episode are correlated.
3. **Fixed server settings.** Every run passes `--tau-radius 0.15` explicitly (the paper
   §4.2 and `main_exp.json`; the server default is 0.3). We use `main_exp.json`'s
   per-suite settings unless a decision says otherwise.
4. **Latency metric.** The paper does not say which field "Lat" is, so we report two
   metrics:
   - **Per request:** the mean of `sample_actions_ms` over all requests, which matches
     upstream's `infer_latency_mean_ms`.
   - **Per replanning round:** all requests for one frame are summed, so a rejected
     (L = 0) flash request plus its fallback full round count as one round. This matches
     upstream's `effective_infer_latency_mean_ms`.

   Both are computed over successful episodes after the stated warmup, and also reported
   over all episodes.

   **The verdict uses the per-round ratio**, because it charges rejected drafts to the
   round they delay. If the per-request ratio gives a different verdict, the write-up
   says so explicitly.
5. **Warmup.** State the warmup episode count for every number. Proposed: 3 warmup
   episodes per suite, which is the analyzer's standalone default. Also report the
   0-warmup figure, because `run_sweep`'s default is 0.
6. **Untested stays untested.** A row we can't run is reported as untested, never
   estimated from code or from other rows.

## Ratio 1: FLASH+Triton-π0 vs Triton-π0 (primary, clean baseline)

The paper's ratio is 39.7 / 19.1 = **2.08x**. Both rows use `--backend triton`; the
baseline adds `--force-full-each-round`. Speculation is the only difference.

| Verdict | Condition |
|---|---|
| **Verified** | point estimate in [1.66x, 2.50x] (±20% of 2.08x) **and** CI lower bound > 1.5x |
| **Falsified** | CI upper bound < 1.4x |
| **Inconclusive** | anything else; say which condition failed |

## Ratio 2: FLASH+Triton-π0 vs Torch-π0 (primary, baseline undefined in the paper)

The paper's ratio is **3.04x**. The paper does not say how Torch-π0 was configured.

| Verdict | Condition |
|---|---|
| **Verified** | point estimate in [2.43x, 3.65x] (±20% of 3.04x) **and** CI lower bound > 2.0x |
| **Falsified** | CI upper bound < 2.0x |
| **Inconclusive** | anything else |

A verdict on ratio 2 also requires:

- Our Torch-π0 configuration is stated exactly: backend, compile mode, and flags. If it
  differs from what the authors used, or their configuration is unknown, the result is
  reported as "measured against our Torch-π0 baseline, which may differ from the paper's".
- If `--backend compiled` does not build or run on the L4, ratio 2 is **untested**, or is
  reported against whatever Torch baseline does run, labelled as such.

## Secondary rows

FLASH-π0 (paper 1.66x vs Torch-π0) and Torch-π0 itself are run only if
`--backend compiled` works on the L4. They are reported with CIs but carry no verdict
of their own.

## Success rate: FLASH+Triton-π0 vs our own Triton-π0

Compare against our own baseline, with the same seeds and the same initial states.
Don't compare against the paper's absolute success rates.

| Verdict | Condition |
|---|---|
| **Verified** | drop ≤ 2 pp, measured on the pooled result over all suites run |
| **Falsified** | drop > 5 pp **and** the 95% CI on the difference excludes 0 |
| **Inconclusive** | anything else, including any comparison that is underpowered |

**Power note** (computed here, not measured): at 50 trials × 10 tasks = 500 episodes per
suite and a success rate of about 0.94, the 95% CI on a difference of two success rates is
about ±2.9 pp per suite. This uses the unpaired normal approximation,
1.96 × √(2 × 0.94 × 0.06 / 500). Pooled over 4 suites (2,000 episodes per method) it is
about ±1.5 pp. So:

- A "≤ 2 pp" verdict is only resolvable on the pooled four-suite result.
- On a single suite, the honest answer is "inconclusive (underpowered)".
- If the official run cuts suites or trials, the success-rate verdict defaults to
  inconclusive, and the write-up says which cut caused it.

Per-suite success rates are still reported, each with a Wilson CI.

## What the overall verdict says

- **Reproduced:** ratio 1 verified **and** success rate verified or inconclusive only for
  power reasons.
- **Not reproduced:** ratio 1 falsified, **or** success rate falsified.
- **Partially reproduced / inconclusive:** anything else, with each component's verdict
  listed separately.

Ratio 2 is reported alongside, with its own verdict and caveats. It cannot on its own move
the overall verdict to "reproduced" or "not reproduced", because its baseline is undefined
in the paper.

The scope is always stated: hardware, suites, trials, and the released draft checkpoints
(no retraining).
