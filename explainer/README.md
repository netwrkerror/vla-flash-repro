---
title: Guess, check, keep the prefix
emoji: 🤖
colorFrom: blue
colorTo: red
sdk: static
pinned: false
license: apache-2.0
short_description: How FLASH speeds up π0 without token likelihoods
tags:
  - explainer
  - robotics
  - vision-language-action
  - speculative-decoding
  - neurips-2026
  - arxiv:2605.13778
---

# Guess, check, keep the prefix: how FLASH speeds up π0

A one-page interactive explainer for **[Realtime-VLA FLASH: Speculative Inference Framework for
Diffusion-based VLAs](https://arxiv.org/abs/2605.13778)**, made for the
[NeurIPS 2026 ML Intern Reproductions](https://huggingface.co/Neurips-2026-MLIntern-Repro)
hackathon's *Best explainer* category. It sits next to our reproduction of the paper's Table 1:
every result on the page comes from our full run on an NVIDIA L40S (`20261210-1809-full`).
**Verdict: inconclusive; nothing was falsified.** Under upstream's own analyzer the FLASH speedups
match the paper (2.07× vs 2.08× for FLASH+Triton-π0 vs Triton-π0; 1.68× vs 1.66× for FLASH-π0 vs
Torch-π0) with no meaningful success-rate loss. The label is inconclusive because of interval width
and the per-task warmup accounting for pair A.

## Why I chose this concept

<!-- AUTHOR: write this section in your own words (required by the hackathon). Delete this comment. -->

**[TODO(author): why I chose this concept]**

## What confused me

<!-- AUTHOR: write this section in your own words (required by the hackathon). Delete this comment. -->

**[TODO(author): what confused me]**

## How the page explains it

<!-- AUTHOR: drafted from the page; the hackathon asks for this section in the author's words too.
     Review or rewrite before the Space goes public, then delete this comment. -->

The page is one scene: a diagram of a single replanning round (camera frame → vision encoder →
full route or flash route → action chunk → robot), with a pill of five steps. Each step lights up
part of the diagram and swaps the panel under it.

1. **The wait.** π0 plans 50 actions, the robot runs 12, then replans. A full round is a vision
   encoder, a VLM prefill and 10 flow-matching steps, and the robot waits for it. LLM speculative
   decoding checks drafted tokens against the big model's probabilities. A flow-matching policy
   outputs continuous actions from an ODE and has no such probabilities, so that check doesn't carry
   over (paper §1).
2. **Draft.** A small draft head (one transformer block) reads the current frame's encoder output,
   the instruction, the robot state and the last executed actions, and writes the whole chunk in
   one pass. It skips the VLM prefill and the 10 steps.
3. **Verify.** This step answers "how do you accept a guess without likelihoods?" One noise sample
   is blended with the draft at two nearly clean times (t = 0.1 and 0.05). The full model takes one
   batched denoising step from each blend, reusing the VLM KV cache from the last full round, and
   reconstructs the clean chunk. Where that reconstruction lands back on the draft (distance ≤ δ =
   0.15 on position and rotation), the action is a match. The accepted prefix **L** is the shortest
   leading run of matches across both times. The panel has a toy with random distances: you move δ,
   draw a new toy draft, and watch both prefixes and L change.
4. **Fallback.** If L = 0, nothing runs: the client asks again on the same frame and gets a full
   round, which is two requests for one replan. Full rounds are also forced every N flash rounds to
   refresh the KV cache (N per suite from upstream's `main_exp.json`). The panel replays a fixed,
   made-up sequence of draft outcomes under each suite's N. A measured callout gives the
   tail-latency finding from our run: 18.7% of FLASH-π0's drafts were rejected, and its per-round
   p99 is 56.3 ms against Torch-π0's 42.0 ms, while the median round is a 15.4 ms draft.
5. **The bill.** The client only runs `min(L, 12)` actions after a flash round, so a fast round that
   accepts few actions brings the next replan sooner. Sliders feed a small model that shows the
   FLASH speedup three ways: per request, per replanning round (our verdict metric), and per 12
   executed actions. The sliders are acceptance rate, mean accepted length, the share of rounds
   forced onto the full route, the two route costs, and the baseline's round cost. By default they
   hold the measured inputs of our FLASH+Triton-π0 row, and 18.7% of its rounds were forced full
   (400 episode starts, 925 refreshes and 1 other, of 7,077 rounds). Ticks show what the same run
   measured. With these inputs the model reproduces the frozen-rule ratio (1.69× per round).
   For pair A the per-round group shows both measured views: the frozen rule (1.69×), which keeps
   the Triton per-task setup, and the per-task view (1.93×), which excludes it. The model is 13%
   from the per-task view because its route costs are frozen-rule means, which include that setup,
   and the page says so. "Illustrative" resets the sliders to arbitrary positions in relative units.

Below the scene:
- **Where 3.04× comes from.** The paper's 1.46× from Triton kernels × 2.08× from speculation on the
  same backend. Ours under upstream's analyzer: 1.26× × 2.07× ≈ 2.61×.
- **Measuring it honestly**, including the Triton per-task setup finding: the first request of each
  new LIBERO task takes about 6.3 s (p50), outside upstream's staged timers. That is why pair A has
  three values.
- **Our results** next to the paper's for every Table 1 row, and the ratios the verdict uses.
- **The verdict**, including that pair B's speedup depends on how the server is started.
- **Sample episodes**: four short videos from a pilot run, one successful FLASH+Triton-π0 episode
  per suite.
- **The commands to reproduce.**

## The model in step 5

Each replanning round is forced onto the full route with probability f: an episode start, a
periodic refresh, or a gripper/phase fallback. Otherwise it drafts. The draft is accepted with
probability P and runs L̄ actions (L̄ = mean of min(L, 12) when L > 0), or it is rejected: a draft
request plus a full request on the same frame, running 12 actions.

```
E[round]       = f·C_full + (1 − f)·[P·C_draft + (1 − P)·(C_draft + C_full)]
requests/round = f + (1 − f)·(2 − P)
actions/round  = 12·f + (1 − f)·[P·L̄ + 12·(1 − P)]

per round = E[round]   per request = E / requests   per 12 actions = 12·E / actions
speedup   = C_baseline / (each of the three)
```

C_full and C_draft are the FLASH server's warm request means per route. C_baseline is the
same-backend baseline's frozen per-round mean (Triton-π0 for FLASH+Triton-π0, Torch-π0 for
FLASH-π0). f comes from `forced_share.py` over the full run's same-GPU client logs:

| | Rounds | Forced full (start / refresh / other) | f | P(L > 0) | Model E[round] | Measured per round |
|---|---|---|---|---|---|---|
| FLASH+Triton-π0 | 7,077 | 1,326 (400 / 925 / 1) | 18.74% | 0.832 | 21.22 ms | 21.21 ms |
| FLASH-π0 | 6,868 | 1,256 (400 / 853 / 3) | 18.29% | 0.8134 | 25.70 ms | 25.70 ms |

## Simplifications

- Rounds are independent: one forced share, one acceptance probability and one mean accepted
  length, pooled over the four suites, with no correlation between consecutive rounds.
- Route costs are per request and include the vision encoder. They are frozen-rule means, so on
  the Triton backend they include the per-task setup; that is why the model lands on the frozen
  ratio rather than the per-task view.
- The step-4 strip replays an illustrative sequence with each suite's refresh period; gripper
  rules are not simulated there.
- The verify toy uses random distances. They show the rule, not real model behaviour.

## Where each fact comes from

Paper: §1 (no likelihoods), §3.2 (KV reuse, return to full path), §3.3 (encoder runs every
request), §3.4 and Algorithm 1 (shared noise, verification timesteps, prefix rule), §3.5 (gripper),
§4.2 (δ = 0.15, |𝒯| = 2), Table 1 p. 8 (numbers). Code at
[dexmal/realtime-vla-flash@da6cecc](https://github.com/dexmal/realtime-vla-flash/tree/da6ceccad603695a8a3d6fa14dd410c3aadb536f):

- [Verification stage](https://github.com/dexmal/realtime-vla-flash/blob/da6ceccad603695a8a3d6fa14dd410c3aadb536f/src/openpi/models_pytorch/spec_pi0_pytorch.py#L662-L718)
  and [prefix acceptance rule](https://github.com/dexmal/realtime-vla-flash/blob/da6ceccad603695a8a3d6fa14dd410c3aadb536f/src/openpi/models_pytorch/spec_pi0_pytorch.py#L126-L157)
- [Fallback and refresh routing](https://github.com/dexmal/realtime-vla-flash/blob/da6ceccad603695a8a3d6fa14dd410c3aadb536f/src/openpi/models_pytorch/spec_pi0_pytorch.py#L181-L208)
- [Draft head inputs](https://github.com/dexmal/realtime-vla-flash/blob/da6ceccad603695a8a3d6fa14dd410c3aadb536f/src/openpi/models_pytorch/spec_pi0_pytorch.py#L571-L600)
- [Client runs min(L, 12) actions; L = 0 re-asks on the same frame](https://github.com/dexmal/realtime-vla-flash/blob/da6ceccad603695a8a3d6fa14dd410c3aadb536f/scripts/spec/spec_client_libero.py#L207-L249)
- [Per-suite settings](https://github.com/dexmal/realtime-vla-flash/blob/da6ceccad603695a8a3d6fa14dd410c3aadb536f/scripts/spec/exp/config/main_exp.json)
  and [server default δ = 0.3](https://github.com/dexmal/realtime-vla-flash/blob/da6ceccad603695a8a3d6fa14dd410c3aadb536f/scripts/spec/spec_serve_policy.py#L86)

The draft head size (one Gemma-2B-sized block, about 110M parameters) comes from inspecting the
released `draft_libero_spatial.pt` on CPU.

## Files

This Space holds only the page:

- `index.html`: the page. Inline CSS, JS and SVG, system fonts. Its only external requests are
  the sample videos, streamed from the runs dataset on the Hub.
- `results.js`: the only place our measured numbers enter, filled from the full run.

In the [repository](https://github.com/netwrkerror/vla-flash-repro), the `explainer/` folder also
has `PLACEHOLDERS.md`, which gives the source of every key in `results.js`. It has two scripts too:
`check_page.py` checks every key is defined and used, that the visible text has no numbers beyond
paper and config constants, and that no paths or tokens appear. `forced_share.py` counts
forced-full rounds from a run's client logs.
