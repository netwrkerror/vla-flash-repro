---
title: Guess, check, keep the prefix
emoji: 🤖
colorFrom: blue
colorTo: red
sdk: static
pinned: false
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
hackathon's *Best explainer* category. It sits next to our reproduction of the paper's Table 1;
every result on the page is filled in from that run (`TBD` until it exists).

## Why I chose this concept

<!-- AUTHOR: write this section yourself (the hackathon asks for it in your own words).
     The org card's three prompts: why you chose the concept, what confused you, and how the Space
     explains it. Delete this comment when done. -->

**[TODO(author): why I chose this concept · what confused me · how the page explains it]**

## How the page explains it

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
   made-up sequence of draft outcomes under each suite's N.
5. **The bill.** The client only runs `min(L, 12)` actions after a flash round, so a fast round that
   accepts few actions brings the next replan sooner. Sliders for acceptance rate, mean accepted
   length and the two route costs feed a small model that shows the FLASH speedup three ways: per
   request, per replanning round (our verdict metric), and per 12 executed actions. Until our run
   is in, the inputs are arbitrary slider positions labeled as such. After that, one button loads
   the measured inputs for each backend.

Below the scene: where the paper's 3.04× comes from (1.46× from Triton kernels × 2.08× from
speculation on the same backend), how our measurement avoids the usual traps, our results next to
the paper's for every Table 1 row, the verdict, and the commands to reproduce.

## The model in step 5

A cycle starts right after a full round. Up to N flash rounds follow (N = 0: no limit). Each flash
request is accepted with probability p and then runs L̄ actions (L̄ = mean of min(L, 12) when
L > 0). Otherwise it is rejected: that round is a flash request plus a full request and runs 12
actions. A cycle ends with a full round, either the fallback after a rejection or the forced refresh
after N accepted flash rounds. With A = Σ_{j=1..N} p^j accepted flash rounds per cycle and
q = p^N (q = 0 when N = 0):

```
rounds    R = A + 1
requests  Q = A + 2(1 − q) + q
time      T = A·C_flash + (1 − q)(C_flash + C_full) + q·C_full
actions   X = A·L̄ + 12

per request = T/Q    per round = T/R    per 12 actions = 12·T/X
always-full baseline = C_full for all three
```

## Simplifications

- Rounds are independent: one acceptance probability and one mean accepted length, no correlation
  between consecutive rounds.
- Gripper rules (a predicted gripper switch cuts the prefix and schedules full rounds; on for all
  suites except object) are described but not modelled or simulated.
- The first round of an episode is full (no cache yet). The model ignores it, and the step-4 strip
  shows it.
- Route costs are per request and include the vision encoder. The model assumes the full route
  costs the same in the FLASH server as in the always-full baseline (same backend).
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

- `index.html`: the page. Inline CSS, JS and SVG, system fonts, no external requests.
- `results.js`: the only place our measured numbers enter (`null` = TBD). See `PLACEHOLDERS.md`.
- `check_page.py`: checks that every placeholder key is defined, that the visible text has no
  numbers beyond paper and config constants, and that no local paths or tokens appear.
