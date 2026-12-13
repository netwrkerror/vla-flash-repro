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

I have been working on a series on building a robot learning stack on a low-cost arm (SO-101). In the latest part, I tested SmolVLA, the VLA that ships with LeRobot, against ACT ([Gurukul, part 4](https://github.com/netwrkerror/so101-gurukul/tree/main/projects/04-smolvla)). During that experiment I learnt that flow matching changes how you evaluate it. ACT computes its answer directly, so the same input always gives the same chunk. SmolVLA starts each chunk from random noise and refines it into actions.

So when I read FLASH, the obvious question was how you can check a guess from a model that gives you no probabilities, and that's the Verify step , which stood out to me in this paper. Speculative decoding for LLMs decides whether to accept a guess using token likelihoods, and a diffusion policy doesn't have any. FLASH accepts a guess with a geometric check instead. It adds the same noise to the draft at two timesteps, has the full model take one denoising step from each, and keeps the leading run of actions that land within δ. The speedup table can't show that mechanism, so I have built the page around it.

## What confused me

At first I read the paper's latency column as time per request. But when the guess is rejected, the same frame gets a second, full request. That means time per request, per replanning round and per executed action each give a different speedup. Which episodes you count matters too. On the same logs, FLASH+Triton over Triton comes out at 1.69× under my pre-registered rule, which includes Triton's ~6 s setup at the start of each task. It's 1.93× if you measure each task after that setup, and 2.07× with the upstream analyzer.

## How the page explains it

Click through the five steps in order; each fits on one screen. "The wait" shows where the time goes in one replanning round. "Draft" puts the cheap route next to the full one. "Verify" lets you drag δ and watch which prefix gets kept, and "Fallback" shows what a rejected guess or a forced refresh costs. "The bill" loads the measured inputs so you can see how acceptance rate and forced refreshes set the speedup. Then scroll down for the paper-vs-ours tables and the verdict.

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
has `PLACEHOLDERS.md`, which gives the source of every key in `results.js`. It has three scripts too:
`check_page.py` checks every key is defined and used, that the visible text has no numbers beyond
paper and config constants, and that no paths or tokens appear. `forced_share.py` counts
forced-full rounds from a run's client logs. `full_cost_gap.py` compares warm full-request costs on
the Triton-π0 and FLASH+Triton-π0 servers, with and without the per-task setup.
