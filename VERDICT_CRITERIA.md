# Verdict criteria (FROZEN 2026-12-09, D-012)

**Status:** frozen 2026-12-09 (decision D-012), before the pilot. Drafted 2026-11-25,
revised 2026-12-09 for Modal L40S, decisions D-004/D-006/D-010, the smoke findings, and
the hackathon criterion. Once accepted, these criteria are frozen **before the first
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

1. **Ratios, not milliseconds.** Our hardware (NVIDIA L40S on Modal: Ada, sm_89, ~864 GB/s)
   is not the paper's (RTX 4090D, ~1008 GB/s), so absolute latency is not compared. Each
   speedup is measured as baseline ÷ treatment with the same software versions.
   **Verdict ratios come from paired shards** (D-006): one container, one GPU, all four
   methods run one after another (fresh server each), same suite, tasks, trials, seed and
   initial states; method order rotated across suites. Ratios from per-method containers
   (main shards, different physical GPUs) are reported as secondary; if they give a
   different verdict, the write-up says so. Every shard records GPU UUID, clocks and
   temperature.
2. **Every ratio has a 95% CI** from a percentile bootstrap (`harness/stats.py`,
   `bootstrap_ratio_ci`, 10,000 resamples, fixed seed). Resample **per-episode means** of
   warm per-round latency, not individual requests, because requests within one episode
   are correlated. Episodes are resampled within each suite and then pooled.
3. **Fixed server settings.** Every run passes `--tau-radius 0.15` explicitly (the paper
   §4.2 and `main_exp.json`; the server default is 0.3). We use `main_exp.json`'s
   per-suite settings unless a decision says otherwise.
4. **Latency metric.** The paper does not say which field "Lat" is, so we report two
   metrics:
   - **Per request:** the mean of server-side `sample_actions_ms` over warm requests, the
     same field upstream's `infer_latency_mean_ms` averages.
   - **Per replanning round:** all requests for the same `(task, episode, env_step)` are
     summed, so a rejected (L = 0) flash request plus its fallback full request count as one
     round. (They share `env_step` but not `frame_idx`; smoke 2026-12-09.) Same definition
     as upstream's `effective_infer_latency_mean_ms` (total time / requests that executed
     actions), apart from warmup handling.

   Both are computed over successful episodes after the stated warmup, and also reported
   over all episodes.

   **The verdict uses the per-round ratio**, because it charges rejected drafts to the
   round they delay. If the per-request ratio gives a different verdict, the write-up
   says so explicitly.
5. **Warmup (D-010).** Server startup, compilation and warmup are reported separately and
   excluded from latency. The cut-off is per server process, in requests, by the rule in
   `analysis/report.py`: a request is slow if it exceeds 2× the minimum latency of its route
   (full/draft) in that process; warmup ends at the first request after which the next 10
   requests are all not slow. Slow requests after the cut-off stay in and are counted.
   For comparability, upstream's `analyze_sweep.py` metrics are also reported with 0 and 3
   warmup episodes.
6. **Untested stays untested.** A row we can't run is reported as untested, never
   estimated from code or from other rows.
7. **Rows are upstream's behaviour.** Every Table 1 row runs upstream @ da6cecc with only
   the patches listed in the README (none touch the server or timing). In particular the
   FLASH-π0 row keeps upstream's fp32 draft on the compiled path (the Triton path drafts in
   bf16; smoke 2026-12-09). Any diagnostic variant (e.g. a bf16 compiled draft) is reported
   as a diagnostic that explains a gap, never as a Table 1 row.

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
- Our Torch-π0 (D-004): `--backend compiled --force-full-each-round`, i.e. upstream's
  `torch.compile(mode="max-autotune")` stages, π0 weights in bf16 (converted with openpi's
  converter, patch 0001). `--backend compiled` builds and serves on the L40S (smoke
  2026-12-09); if it fails in the official run, ratio 2 is **untested**.

## Secondary rows

FLASH-π0 (paper 1.66x vs Torch-π0) and Torch-π0 itself are run (the compiled backend
works on the L40S). They are reported with CIs and carry no verdict under our own criteria;
FLASH-π0 vs Torch-π0 is judged as pair B under the hackathon criterion (below).
Acceptance rates are reported per backend, since the two FLASH rows draft at different
precision (rule 7).

## Success rate: FLASH+Triton-π0 vs our own Triton-π0

Compare against our own baseline, with the same seeds and the same initial states.
Don't compare against the paper's absolute success rates. Success rates come from the main
shards (all episodes, warmup included); paired-shard episodes reuse the same initial states,
so they are reported separately, not pooled in.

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

This is our own label, reported alongside. The label in `VERDICT.md` follows the hackathon
criterion (section below, precedence accepted 2026-12-09).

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

## Hackathon falsification criteria (verbatim)

Source: `Neurips-2026-MLIntern-Repro/papers` (revision `8187c351`), row `arxiv_id = 2605.13778`,
fetched 2026-12-09 from the datasets-server filter endpoint; raw JSON in
`logs/20261209-1445-claim-row/stdout.txt`. Quoted without edits.

**metric**

> Two metrics: average task-level inference latency per replanning round in ms (lower is better), and average success rate over the four LIBERO suites in % (higher is better). Single run, 500 episodes per suite. No error bars or seeds reported.

**comparison**

> FLASH+Triton-pi0 vs. Triton-pi0, and FLASH-pi0 vs. Torch-pi0 (same policy, same hardware, same LIBERO protocol). Torch-pi0 is the 1.00x reference.

**falsification_criterion**

> Refuted if either holds, using the same pi0 checkpoint and GPU class: (1) adding FLASH cuts average replanning latency by clearly less than ~1.5x relative to the same backend without FLASH, e.g. FLASH-pi0 not clearly below ~40 ms when Torch-pi0 takes ~58 ms; or (2) reaching that latency costs more than ~2 points of average LIBERO success rate relative to the baseline.

### Precedence (accepted by the author, 2026-12-09)

The hackathon criterion decides the verified / falsified / inconclusive label in
`VERDICT.md`. Our criteria above are reported alongside it.

### How we apply it

- **Per pair, reported separately before any overall label** (the author, 2026-12-09):
  - **Pair A:** FLASH+Triton-π0 vs Triton-π0 (same backend: triton).
  - **Pair B:** FLASH-π0 vs Torch-π0 (same backend: compiled).
- **Latency** is the per-replanning-round metric (rule 4); the hackathon's `metric` field
  names it ("per replanning round"). Ratios use paired same-GPU shards (rule 1) with the
  rule-2 bootstrap.
- **Same pi0 checkpoint:** openpi `pi0_libero` for every method. **Same GPU class:** our
  reading is that the L40S (Ada, sm_89) and the paper's RTX 4090D (Ada, sm_89) are the
  same class; stated in the README.

Our reading of the approximate terms (proposed in this revision; changing it later needs a
new dated decision):

| Criterion, per pair | Refuted | Not refuted | Inconclusive |
|---|---|---|---|
| (1) latency: baseline ÷ FLASH, per round | 95% CI upper bound < 1.5x ("clearly less than ~1.5x") | 95% CI lower bound ≥ 1.5x | otherwise |
| (2) success: baseline SR − FLASH SR, pooled 4 suites, main shards | drop > 2 pp **and** 95% CI on the drop excludes 0 | 95% CI upper bound on the drop ≤ 2 pp | otherwise (incl. underpowered) |

For pair B, criterion (1)'s example ("FLASH-π0 not clearly below ~40 ms when Torch-π0 takes
~58 ms") is the same ~1.45–1.5x threshold expressed in the paper's milliseconds; we apply
it as the ratio, since absolute ms differ on our GPU (rule 1).

**Hackathon label in `VERDICT.md`:** *falsified* if criterion (1) or (2) is refuted for
either pair; *verified* if both criteria are "not refuted" for both pairs; *inconclusive*
otherwise, naming the pair and criterion. A pair that could not be run makes the label
inconclusive, never verified.

## Freeze

Frozen 2026-12-09 by the commit that introduced this paragraph (D-012), before the
pilot. Any later change needs a new dated decision and is reported in the write-up,
with the original and the changed text.

## Changes after freeze

### 2026-12-10 · D-014 · Pair A label when the frozen and per-task views disagree

Decided by the author after the reduced run (so this change is post hoc, and is reported as such).
Reason: on the Triton backend the first request of each new task costs seconds (README
"Triton per-task setup cost"). Rule 5 keeps those requests in; how much they weigh depends on
trials per task.

- The frozen rule 5 view stays the **headline**. A **sensitivity view** that applies the same
  warmup cut-off per (server process, task) is reported next to it.
- If the two views give **different labels for pair A** under the hackathon criterion (1),
  the `VERDICT.md` label for pair A is **inconclusive**, and both views are shown.
- Nothing else changes: pair B, criterion (2) and the overall-label rule are as frozen.

