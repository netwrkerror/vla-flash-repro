# Reproducing Realtime-VLA FLASH (arXiv 2605.13778), Table 1

**Verdict:** pending. The pilot is running. No reduced or full results exist yet.

Claim tested: on LIBERO with π0, FLASH speculative inference cuts per-replanning-round
latency (FLASH+Triton-π0 vs Triton-π0, FLASH-π0 vs Torch-π0) without losing more than ~2
points of success rate. Verdict rules: [VERDICT_CRITERIA.md](VERDICT_CRITERIA.md), frozen
2026-12-09 before any non-smoke run.

## Scale and deviations

- **GPU:** Modal NVIDIA L40S (Ada, sm_89, ~864 GB/s) instead of the paper's RTX 4090D
  (Ada, sm_89, ~1008 GB/s). The hackathon criterion asks for the "same GPU class"; treating
  L40S and 4090D as the same class (same Ada architecture and compute capability) is our
  reading. Absolute milliseconds are not compared; ratios are.
- **Upstream:** `dexmal/realtime-vla-flash@da6cecc`, with the patches listed in
  [patches/README.md](patches/README.md). None touch the server, the policy or the timing
  code.
- **Torch-π0:** the paper doesn't define it. Ours is upstream's `--backend compiled
  --force-full-each-round` (torch.compile max-autotune, π0 in bf16).
- **Precision:** upstream's compiled FLASH path runs the draft head in fp32, while the
  Triton path runs it in bf16. Each row keeps upstream's behaviour.
- **Draft checkpoints:** the released `Dexmal/RealtimeVLA-Flash@77b9a6f` drafts. Whether
  these are the exact weights behind Table 1 is unknown.
- **Image base:** Ubuntu 22.04, like upstream's LIBERO Dockerfile. Debian trixie could not
  load the LIBERO client's torch 1.11.

## Finding: Triton per-task setup cost (separate from the verdict)

On upstream's Triton backend (Triton-π0 and FLASH+Triton-π0), the **first request of each new
LIBERO task** in a server process takes seconds. In the reduced run (L40S, upstream da6cecc,
n = 72 new tasks per method, excluding each process's first task, which is warmup):

| | p50 | p99 | max | upstream staged `total_ms` p50 |
|---|---|---|---|---|
| Triton-π0, first request per new task | 5.76 s | 9.49 s | 9.53 s | 32.1 ms |
| FLASH+Triton-π0, first request per new task | 5.55 s | 9.26 s | 9.64 s | 32.2 ms |
| FLASH+Triton-π0, first draft per new task | 0.76 s | – | 2.97 s | – |

The staged timers stay normal, so the cost sits outside them (session setup for a new
prompt is our reading; not traced further). 68 of 72 new tasks pay it on each Triton
method; the 4 that don't are all in libero_10 (2 per process). The compiled backend shows no
such cost (first request per new task p50 40.3–40.4 ms). Later episodes of the same task run
at normal latency. How much this weighs in an average depends on trials per task (3 in our
same-GPU shards, 10 in reduced, 50 in the paper's protocol); the frozen verdict rule keeps
these requests in, and a per-task sensitivity view is reported alongside
([VERDICT_CRITERIA.md](VERDICT_CRITERIA.md) rule 5; `analysis/per_task_setup.py`,
`results/reduced/20261210-1318-reduced-2/per_task_setup.md`).

## Upstream issues and sources consulted

- **dexmal/realtime-vla-flash#4** ("Question about Flash Rate (FR) calculation in LIBERO
  evaluation", opened 2026-10-01, open, no replies when we read it on 2026-12-10). It
  reports FR computed round-level (draft rounds / inference calls) and action-level
  (actions executed from draft rounds / all executed actions), and finds that the
  action-level values match the paper's Table 2. We read it and report our FR both ways,
  per suite, next to Table 2 and the issue's numbers (`analysis/summarize_run.py`,
  snapshot in `logs/*-upstream-issue4/`).
- Paper values (Tables 1 and 2) were read from the arXiv PDF of 2605.13778 (sha256
  `7f69c62457d39d7e4308d0446db179a578c751248e31d886266f6c792a486b50`, fetched 2026-12-10).
  Table 1's "/Act" column is per-action latency; we report per-executed-action latency
  for it.

## Disclosure

Before the hackathon (Nov 19–25) I read the upstream code, inspected one released draft
checkpoint on CPU, and prototyped paper-agnostic timing/statistics utilities and draft
verdict criteria in a private sandbox. Those utilities were copied in at commit 367990c and
are marked as such. No GPU runs or LIBERO episodes happened before Dec 8. All
FLASH-specific code and all results here were produced Dec 8–13.

Development used Claude Code with Modal's agent skill (`.agents/skills/modal`, kept out of
the repo). Agent traces go to `causalerror/vla-flash-repro-traces`.
