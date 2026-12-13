---
title: Realtime-VLA FLASH reproduction
emoji: ⚡
colorFrom: indigo
colorTo: gray
sdk: static
app_file: index.html
pinned: false
license: apache-2.0
short_description: Reproducing FLASH speculative VLA inference (pi0, LIBERO)
datasets:
- causalerror/vla-flash-repro-runs
- causalerror/vla-flash-repro-traces
models:
- Dexmal/RealtimeVLA-Flash
tags:
- robotics
- vla
- libero
- speculative-decoding
- reproducibility
---

# Reproducing Realtime-VLA FLASH (arXiv 2605.13778), Table 1

The Hugging Face Space [causalerror/vla-flash-repro](https://huggingface.co/spaces/causalerror/vla-flash-repro) holds the files of `main`; the full git history is on GitHub: [netwrkerror/vla-flash-repro](https://github.com/netwrkerror/vla-flash-repro).

## Re-run it

**Prerequisites**
- [uv](https://docs.astral.sh/uv/) ≥ 0.12 (it installs the pinned Python 3.12.13 itself).
- A [Modal](https://modal.com) account with a payment method (Modal requires one for L40S
  functions), logged in: `uv run modal setup`. Runs use up to 10 L40S GPUs at once.
- Hugging Face login (`hf auth login`) only if you want the official-tokenizer check (accept the
  license of `google/paligemma-3b-pt-224` first) or to download our per-episode traces. All
  checkpoints are public.
- Contributors: enable the repo's git hooks once per clone with
  `git config core.hooksPath tools/hooks` (`tools/hygiene_scan.py` checks staged changes and
  commit messages).

**Commands** (from the repo root; costs and times are what our recorded runs took, at Modal's
Dec 2026 prices, L40S $1.99/h). Steps 0–2 were re-run from a fresh clone of `main` on 2026-12-11
exactly as written here.

| Step | Command | Cost | Wall time |
|---|---|---|---|
| 0. Install | `uv sync` | – | 1 min |
| 1. Image, checkpoints, smoke test | `caffeinate -i uv run modal run --detach modal_app.py::smoke` | ≈ $1 first time; $0.67 from the fresh clone | ≈ 45 min first time (image build, checkpoint download and conversion, one episode per backend); 17.5 min from the fresh clone (image and checkpoints already cached) |
| 2. Pilot | `uv run run.py --mode pilot --budget-usd 4` | $1.46 (fresh clone) | 8.6 min (fresh clone) |
| 3. Reduced | `uv run run.py --mode reduced --budget-usd 15` | $11.14* | 31 min* |
| 4. Full | `caffeinate -i uv run run.py --mode full --budget-usd 55` | $35.32 | 107 min |

\* Measured under upstream's documented server launch, before decision D-013 (and including
diagnostic 2). Every mode now starts all methods through the same launcher (Finding 1); our
original pilot under the documented launch took $1.71 and 16 min.

- Step 1 runs detached (`--detach`): if your machine loses its connection to Modal, the smoke keeps
  running remotely. When it has finished, copy its outputs with
  `uv run modal volume get vla-flash-runs /<run_id> logs/<run_id>/remote` (the `run_id` is the first
  line it prints). Without `--detach`, a dropped connection stops the app. Detached mode keeps only
  the function running at the moment of the disconnect alive: if the connection drops during the
  CPU preparation stage, rerun with `--skip-prepare` once it has finished (checkpoints are kept).
- `--budget-usd` is a hard guard: `run.py` cancels all shards once projected spend passes it.
- Apps run detached. If your machine disconnects, re-attach with
  `uv run run.py --resume logs/<run>` (do not relaunch). `caffeinate -i` (macOS) keeps the
  machine awake.
- Re-analyse a run without any GPU: `uv run run.py --analyze-only logs/<run>`. Per-episode traces
  are in the Hub dataset `causalerror/vla-flash-repro-runs`; extract a run's
  `episode_traces.tar.gz` into `logs/<run>/` and check it with `sha256sum -c EPISODE_TRACES.sha256`.

**Expected pilot output.** From the fresh-clone run (`logs/20261211-0446-pilot`, report
`results/pilot/20261211-0446-pilot/report.md`): 4 L40S containers, one per suite, each running all
four methods on task 0 × 3 trials (n = 12 episodes per method, 3 per suite), all through the
launcher. One run; yours will vary around these values.
- All 4 shards end `done`, with no `FAILED` line; 11–12 of 12 episodes succeed per method (no
  success-rate claim at this n).
- Server startup: 14–22 s on the Triton backend, 80–94 s on the compiled backend; the compiled
  backend's first request takes 44.6–46.6 s (compilation from the restored cache).
- Warm mean per replanning round, pooled: Torch-π0 41.08 ms, Triton-π0 32.28, FLASH-π0 26.75,
  FLASH+Triton-π0 17.27 (per suite: 40.70–41.20, 32.11–32.38, 20.32–31.89, 10.48–22.04).
- Pairs, per round, 95% CI: pair A 1.87 [1.79, 1.96], pair B 1.54 [1.46, 1.61], ratio 2 2.38
  [2.28, 2.50]. **If pair B comes out near or below 1.0, FLASH-π0 is on the slow launch path**
  (Finding 1).
- Acceptance P(L > 0): 0.79 for both FLASH methods.
- Upstream analyzer metrics at warmup 3 print `None`: the pilot has only 3 episodes per task.

**Where outputs land**
- `logs/<UTC YYYYMMDD-HHMM>-<mode>/`: `command.txt`, `config.json` (every shard's exact server and
  client flags), `env.json`, `stdout.txt`/`stderr.txt`, `calls.json`, `manifest.json`, billing
  snapshots, and `remote/` (each container's logs, server/client output, episode records).
- `results/<mode>/<run>/`: `report.md` and `report.json` (all tables below), `explainer.json`,
  and `per_task_setup.md` (`uv run analysis/per_task_setup.py logs/<run>`).
- `results/diag3/`: launch-path diagnostics (`uv run analysis/diag3.py`).
- `results.json`: machine-readable claims (reported vs measured, CIs, tolerances), entrypoint,
  runtimes, verdict and expected pilot ranges, generated by `analysis/build_results_json.py`
  from the full-run and fresh-clone pilot reports (`--check` verifies it is current).

## Verdict

**Inconclusive. Nothing was falsified.** Under upstream's own analyzer the FLASH speedups match
the paper (2.07x vs 2.08x for FLASH+Triton-π0 vs Triton-π0; 1.68x vs 1.66x for FLASH-π0 vs
Torch-π0) with no meaningful success-rate loss. The label is inconclusive because of interval
width (pair A's success-rate drop has a 95% CI upper bound of 2.04 points) and the per-task warmup
accounting for pair A. Details, per pair, with our own criteria alongside: [VERDICT.md](VERDICT.md).
Rules: [VERDICT_CRITERIA.md](VERDICT_CRITERIA.md), frozen before any non-smoke run.

## Takeaway

> The claim mostly holds if you measure the way the paper does: the main speedup comes out almost exactly as reported (2.07× vs 2.08×), and success rates match. Under the stricter rules I fixed before running, the verdict is inconclusive. Nothing was falsified, but the speedup is smaller and less certain. The full 3× gain over plain PyTorch also fell short (2.61×), mainly because the Triton kernels alone sped things up less for us than in the paper (1.26× vs 1.46×). I can't tell whether that's the different GPU or a stronger PyTorch baseline than the paper's. I ran the paper's full protocol, all four suites at 50 trials per task, but on an L40S instead of their RTX 4090D, so I compare speedup ratios, not milliseconds.

> What surprised me: the same FLASH-π0 code was faster or slower than Torch-π0 depending on how the server was launched. With upstream's documented launch command it measured 0.94×, so no speedup. With the launcher all four methods now share, it measured 1.56×, and I haven't found out why.

> Before trusting these numbers: the speedup depends on what you count. A rejected guess triggers a second request on the same frame, so time per request, per replanning round and per executed action each give a different ratio. Which episodes count changes it again: on the same logs, FLASH+Triton over Triton is 1.69×, 1.93× or 2.07×.

## Results (full run)

Run `logs/20261210-1809-full`; report `results/full/20261210-1809-full/report.md`. Modal NVIDIA
L40S; upstream `dexmal/realtime-vla-flash@da6cecc` plus `patches/`; released drafts
`Dexmal/RealtimeVLA-Flash@77b9a6f`; all methods started through the same launcher (D-013); seed 7;
tau 0.15 and per-suite settings from upstream's `main_exp.json`.
- **Same-GPU shards** (latency verdict): one container per suite runs all four methods in turn on
  tasks 0 and 5 × 50 trials (400 episodes per method).
- **Per-method containers** (success rates): 10 tasks × 50 trials per suite (2,000 episodes per method).

**Table 1, side by side.** Paper: RTX 4090D. Ours: L40S, same-GPU shards, upstream's analyzer
(`effective_infer_latency_mean_ms`, 3 warmup episodes per task, successful episodes). Success
rates from the per-method containers (n = 2,000 each, Wilson 95% CI in the report).

| Method | Paper SR % | Our SR % | Paper Lat ms | Our Lat ms | Paper /Act ms | Our ms/action | Paper speedup | Our speedup |
|---|---|---|---|---|---|---|---|---|
| Torch-π0 | 94.1 | 94.1 | 58.0 | 40.37 | 5.0 | 3.51 | 1.00x | 1.00x |
| Triton-π0 | 94.2 | 93.6 | 39.7 | 32.00 | 3.5 | 2.78 | 1.46x | 1.26x |
| FLASH-π0 | 93.4 | 93.7 | 34.9 | 24.09 | 3.0 | 2.49 | 1.66x | 1.68x |
| FLASH+Triton-π0 | 93.8 | 93.1 | 19.1 | 15.46 | 1.9 | 1.60 | 3.04x | 2.61x |

Milliseconds differ by GPU and are not compared; ratios are.

**The pairs the verdict uses** (baseline ÷ FLASH, per replanning round, same-GPU shards, 95% CI
from resampling episodes within each suite):

| | Frozen rule (warmup cut once per server process) | Per-task view (sensitivity) | Upstream analyzer, warmup 3 | Paper |
|---|---|---|---|---|
| Pair A: Triton-π0 / FLASH+Triton-π0 | 1.687 [1.306, 2.177] | 1.934 [1.886, 1.984] | 2.07 | 2.08 |
| Pair B: Torch-π0 / FLASH-π0 | 1.563 [1.506, 1.611] | 1.563 [1.506, 1.611] | 1.68 | 1.66 |
| Ratio 2: Torch-π0 / FLASH+Triton-π0 (secondary) | 1.894 [1.503, 2.370] | 2.438 [2.377, 2.501] | 2.61 | 3.04 |

**Success-rate drop** (baseline − FLASH, per-method containers): pair A 0.5 pp [−1.04, 2.04], pair
B 0.4 pp [−1.08, 1.88]. The smallest drop detectable with 80% power at this n is about 2.1 pp.

**Latency by method** (same-GPU shards, warm requests, server-side `sample_actions_ms`, frozen rule):

| | Torch-π0 | Triton-π0 | FLASH-π0 | FLASH+Triton-π0 |
|---|---|---|---|---|
| Per replanning round, mean (ms) | 40.17 | 35.79 | 25.70 | 21.21 |
| Per replanning round, p99 (ms) | 41.99 | 32.51 | 56.31 | 40.06 |
| Per request, mean (ms) | 40.17 | 35.79 | 22.29 | 18.66 |
| Per executed action (ms) | 3.461 | 3.089 | 2.702 | 2.265 |
| Per round, per-task view, mean (ms) | 40.17 | 31.86 | 25.70 | 16.47 |

**Acceptance and flash-path rate** (same-GPU shards): P(accepted prefix L > 0) is 0.813 for
FLASH-π0 (fp32 draft) and 0.832 for FLASH+Triton-π0 (bf16 draft); mean L is 7.08 and 7.10. Under
upstream's analyzer definitions (below), FLASH+Triton-π0's flash-path rate is 66.6% (paper 66.8%)
and its acceptance 68.8% (paper 69.7%).

## Findings

### 1. Setup fix (D-013): launch-path sensitivity in our environment

How upstream's server process is started changes FLASH-π0's latency in our environment. Upstream's
code is unchanged in both cases.

| FLASH-π0 compiled verification, libero_spatial, L40S | verify p50 | draft request p50 |
|---|---|---|
| Documented launch, `python scripts/spec/spec_serve_policy.py` (reduced run and diag 3) | 16.4–32.5 ms | 26.4–43.5 ms |
| Same script via our bare launcher (diag 3c) | 4.2 ms | 14.0 ms |

- The compile cache is not the cause: a process compiled from an empty cache was as slow.
- PyTorch logging is not the cause: the documented launch with `TORCH_LOGS` set stayed slow.
- The bare launcher imports `torch` and upstream's runtime module from the repo root, then runs
  the unmodified server script with `runpy` (`remote/diag_verify_server.py` with `DIAG_WRAP=0
  DIAG_LOGS=0 DIAG_DUMP=0`). It does not change Triton latency (within 0.2 ms) and adds about
  1–2 ms to Torch-π0's full round (diag 3).
- Mechanism not identified. Untested hypothesis: upstream's script imports `jax` (whose CUDA
  wheels ship their own CUDA libraries) before `torch`, while the launcher imports `torch` first.
- **Pair B under each launch.** With the launcher (full run, same-GPU): **1.563x [1.506, 1.611]**.
  With the documented launch (reduced run): **0.94x [0.87, 0.99]** same-GPU and 0.93x [0.92, 0.94]
  per-method containers (n = 400 episodes per method), i.e. no speedup. In our environment the
  FLASH-π0 speedup appears only under the launcher. The reduced run's compiled rows are marked
  superseded and kept (`logs/20261210-1318-reduced-2/SUPERSEDED.md`).

### 2. Tail latency: a rejected draft pays for two requests

FLASH-π0's per-round p99 is **56.3 ms**, against **42.0 ms** for Torch-π0 (same-GPU, frozen rule);
FLASH+Triton-π0's is 40.1 ms against Triton-π0's 32.5 ms. When verification rejects a draft
(L = 0; 18.7% of FLASH-π0's draft requests, 1,047 of 5,612), the round pays the draft request and
then a full request on the same step. FLASH lowers the mean but raises the tail; the median FLASH
round is a cheap draft (p50 15.4 ms for FLASH-π0, 7.7 ms for FLASH+Triton-π0).

### 3. Triton per-task setup cost

On upstream's Triton backend (Triton-π0 and FLASH+Triton-π0), the **first request of each new
LIBERO task** in a server process takes seconds. Full run, n = 40 new tasks per method (excluding
each process's first task, which is warmup); `results/full/20261210-1809-full/per_task_setup.md`:

| | p50 | p99 | max | upstream staged `total_ms` p50 |
|---|---|---|---|---|
| Triton-π0, first request per new task | 6.25 s | 9.70 s | 10.13 s | 32.3 ms |
| FLASH+Triton-π0, first request per new task | 6.32 s | 9.61 s | 9.63 s | 32.0 ms |
| FLASH+Triton-π0, first draft per new task | 0.71 s | – | 3.07 s | – |
| Torch-π0 / FLASH-π0 (compiled), first request per new task | 41.0 / 41.7 ms | 42.4 / 43.4 ms | – | – |

The staged timers stay normal, so the cost sits outside them (session setup for a new prompt is
our reading; not traced further). The reduced run shows the same pattern (n = 72 per method;
`results/reduced/20261210-1318-reduced-2/per_task_setup.md`). Later episodes of the same task run
at normal latency. How much this weighs in an average depends on trials per task, which is why
pair A's frozen-rule ratio differs from the per-task view and from upstream's analyzer (which
skips the first episodes of each task).

### 4. Flash-path rate and acceptance: definitions matter (upstream issue #4)

Upstream's analyzer reports flash-path rate **action-level** (actions executed from draft rounds /
all executed actions, over successful episodes; `analyze_sweep.py:312`, `:426-430`) and acceptance
as the mean accepted prefix per draft request averaged over successful episodes, then tasks, then
suites, ÷ 12 (`:105-112`, `:309-311`; client `spec_client_libero.py:207-209`, `:320-323`). Under
these definitions (full run, per-method containers / same-GPU):

| | FR, ours | FR, paper | Acc, ours | Acc, paper |
|---|---|---|---|---|
| FLASH+Triton-π0 | 66.6% / 66.6% | 66.8% | 69.6% / 68.8% | 69.7% |
| FLASH-π0 | 66.8% / 66.0% | 66.3% | 70.1% / 67.8% | 79.4% |

A first pass pooled acceptance over all requests and gave about 59%; that was a definition
mismatch, not a discrepancy. FLASH-π0's acceptance stays below the paper's under the paper's own
definition (by suite: lower on spatial, goal and libero_10, higher on object). Per-suite FR both
ways (round- and action-level) is in the report, next to Table 2 and issue #4's numbers.

### 5. Ratio 2 is secondary, and hardware- or baseline-dependent

Ratio 2 (Torch-π0 / FLASH+Triton-π0) combines the FLASH effect with the gain of Triton kernels over
our Torch-π0. That kernel gain alone, Triton-π0 vs Torch-π0, is **1.26x** on the L40S (same-GPU,
per-task view 1.261 [1.259, 1.262]; upstream analyzer 1.26) against 1.46x in the paper on an RTX
4090D. The gap may come from the hardware or from the baseline: our Torch-π0 (torch.compile
max-autotune, 40.37 ms under upstream's analyzer) may be a stronger baseline than the paper's
Torch-π0, which the paper does not define (58.0 ms on a 4090D). Our ratio 2 (2.61 under upstream's
analyzer, paper 3.04) inherits that gap, so we treat it as secondary. Pair B is unaffected: both of
its sides use the same compiled backend.

## Open questions

- **FLASH-π0 acceptance is below the paper's.** Under upstream's own Acc definition, FLASH-π0
  accepts 70.1% of the replan window (per-method containers; 67.8% same-GPU) against the paper's
  79.4%, while FLASH+Triton-π0 matches (69.6% vs 69.7%). By suite it is lower on spatial, goal and
  libero_10 and higher on object. Not investigated further. Candidate factors we have not tested:
  the compiled path's fp32 draft vs the paper's setup, and whether the released drafts are the
  weights behind Table 1.
- **Draft checkpoint provenance.** In `Dexmal/RealtimeVLA-Flash@77b9a6f`, the goal checkpoint's
  internal archive name (`draft_v2_vlm1_4x4090_10`) matches libero_10's, but the files differ (LFS
  sha256 `33724426…` vs `371d8097…`), and only spatial's meta has `draft_history_len = 6`.

## Scale and deviations

- **GPU:** Modal NVIDIA L40S (Ada, sm_89, ~864 GB/s) instead of the paper's RTX 4090D (Ada, sm_89,
  ~1008 GB/s). The hackathon criterion asks for the "same GPU class"; treating L40S and 4090D as the
  same class (same Ada architecture and compute capability) is our reading. Absolute milliseconds
  are not compared; ratios are.
- **Trials:** per-method containers run the paper's 10 tasks × 50 trials per suite. The same-GPU
  shards that carry the latency verdict run 2 tasks (0 and 5) × 50 trials per suite, to keep the
  paper's 50 trials per task at a cost we could afford.
- **Upstream:** `dexmal/realtime-vla-flash@da6cecc`, with the patches listed in
  [patches/README.md](patches/README.md). None touch the server, the policy or the timing code.
- **Launch (D-013):** every method starts through the same thin launcher (Finding 1). The pilot
  and reduced runs used the documented launch; their compiled rows are superseded and kept.
- **Torch-π0:** the paper doesn't define it. Ours is upstream's `--backend compiled
  --force-full-each-round` (torch.compile max-autotune, π0 in bf16).
- **Precision:** upstream's compiled FLASH path runs the draft head in fp32, while the Triton path
  runs it in bf16. Each row keeps upstream's behaviour.
- **Tokenizer:** `--tokenizer-source local` on every run; it gives identical token IDs to the
  official PaliGemma tokenizer on three LIBERO prompts (smoke run, `logs/20261209-0114-smoke-gpu`).
- **Draft checkpoints:** the released `Dexmal/RealtimeVLA-Flash@77b9a6f` drafts. Whether these are
  the exact weights behind Table 1 is unknown.
- **Image base:** Ubuntu 22.04, like upstream's LIBERO Dockerfile. Debian trixie could not load
  the LIBERO client's torch 1.11.
- **Failed runs are kept:** the first full attempt (`logs/20261210-1648-full/FAILED.md`) was
  stopped by a local client disconnect; so was the first diagnostic-3 container.

## Upstream issues and sources consulted

- **dexmal/realtime-vla-flash#4** ("Question about Flash Rate (FR) calculation in LIBERO
  evaluation", opened 2026-10-01, open, no replies when we read it on 2026-12-10). It reports FR
  computed round-level and action-level and finds that the action-level values match the paper's
  Table 2. We read it, report our FR both ways per suite next to Table 2 and the issue's numbers,
  and found in upstream's analyzer code that the reported FR is action-level (Finding 4).
  Snapshot: `logs/*-upstream-issue4/`.
- Paper values (Tables 1 and 2) were read from the arXiv PDF of 2605.13778 (sha256
  `7f69c62457d39d7e4308d0446db179a578c751248e31d886266f6c792a486b50`, fetched 2026-12-10).
  Table 1's "/Act" column is per-action latency; we report per-executed-action latency for it.

## License

Code in this repository is released under the [Apache License 2.0](LICENSE), the same license as
upstream `dexmal/realtime-vla-flash` (patch 0001 vendors an Apache-2.0 file from openpi). The data
in `logs/` and `results/` (run logs, reports, tables) is released under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), like the per-episode traces in the
`causalerror/vla-flash-repro-runs` dataset. Model weights are not redistributed here; their own
licenses apply (π0 / PaliGemma, released FLASH drafts).

## Disclosure

Before the hackathon (Nov 19–25) I read the upstream code, inspected one released draft
checkpoint on CPU, and prototyped paper-agnostic timing/statistics utilities and draft
verdict criteria in a private sandbox. Those utilities were copied in at commit 367990c and
are marked as such. No GPU runs or LIBERO episodes happened before Dec 8. All
FLASH-specific code and all results here were produced Dec 8–13.

AI assistance, all of it disclosed:
- **Claude Code** wrote and ran the code, runs and analysis in this repo (main session), and the
  explainer (a separate docs session), with Modal's agent skill (`.agents/skills/modal`, kept out of
  the repo).
- **ML Intern** audited the paper (claims, settings, Table 1/2 numbers).
- **A separate chat assistant (Claude)** reviewed plans and drafts between sessions.

Agent traces (scrubbed of local paths, usernames, emails and tokens) go to
`causalerror/vla-flash-repro-traces`.
