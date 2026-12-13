# vla-flash-repro: working agreement (official hackathon repo)

Reproduction of **Realtime-VLA FLASH: Speculative Inference Framework for Diffusion-based
VLAs** (arXiv 2605.13778) for the NeurIPS 2026 ML Intern Reproductions hackathon.
**Deadline: Dec 13, 23:59 AoE.** Target: submit by Dec 12, keep Dec 13 as buffer.

## The task (from the hackathon claim page)

Evaluate Torch, Triton, FLASH and FLASH+Triton pi0 on the same four LIBERO suites; record
per-replanning latency and official task success separately, with the paper's chunk/replan
settings.

Paper's numbers (Table 1, p. 8, RTX 4090D):

| Method | Avg SR % | Avg latency ms | Speedup |
|---|---|---|---|
| Torch-pi0 | 94.1 | 58.0 | 1.00x |
| Triton-pi0 | 94.2 | 39.7 | 1.46x |
| FLASH-pi0 | 93.4 | 34.9 | 1.66x |
| FLASH+Triton-pi0 | 93.8 | 19.1 | 3.04x |

## Submission requirements (one public HF Space)

- One script that runs the experiment end to end (`run.py --mode pilot|reduced|full`)
- Environment with exact versions (`uv.lock` and/or the Modal image definition)
- Results: the paper's number next to ours, for every row
- Full logs of every run, **including failed runs**
- `VERDICT.md`: verified / falsified / inconclusive, with a short reason
- Agent traces in a Hub dataset (`causalerror/vla-flash-repro-traces`)
- At least one build-category entry (planned: Explainer)
- Everything public; scrub tokens, keys, and personal paths before publishing

## Ground rules

1. **Plan first.** Write the plan in `NOTES.md` and wait for the author's go-ahead before
   non-trivial changes or any run.
2. **Paid compute needs approval.** Before any Modal run, state GPU type, container
   count, expected wall time, and estimated cost. Pilot before reduced, reduced before full.
3. **Numbers rules.** Every number carries n (episodes, requests), hardware, software
   versions, and conditions. Anything not run is "untested". Never infer results from code.
4. **Preserve every run** under `logs/<YYYYMMDD-HHMM>-<slug>/`: command, config, stdout/
   stderr, env info, raw outputs. Never overwrite or delete, including failures.
5. **Upstream is pinned** at `dexmal/realtime-vla-flash@da6cecc`. Don't edit it in place;
   changes go in `patches/` with a reason, and are listed in the README.
6. **Secrets.** HF and Modal tokens via env or CLI login only. Never commit `.env` or tokens.
   Check logs and traces for tokens and home-directory paths before publishing.
   Never type the macOS username or absolute home paths in commands or files. Use $HOME, ~,
   or relative paths; build any search pattern from $USER at runtime.
   Never read, list, or search outside this repo, ../vla-flash-repro-docs, and your scratch
   folder without asking me first, even when looking for a file I mentioned.
7. **Stuck > 45 min:** stop, write down what was tried, ask.
8. **NOTES.md and DECISIONS.md are gitignored on purpose.** Update both every session;
   name the NOTES entry and any D-NNN in the session's final commit body. Remind the author to
   back them up. Anything public (scale cuts, deviations) goes in the README instead.
9. **Git.** One feature branch per piece of work (`feat/setup`, `feat/pilot`, `feat/eval`,
   `feat/analysis`, `feat/explainer`, `docs/space`). Conventional Commits. Claude Code may
   commit on branches; merging to `main` and pushing need the author's go-ahead. `--no-ff` merges.

## Publishing hygiene (applies to every file, commit, log, and upload)

- **Paths:** published files contain only repo-relative paths
  (`harness/env_info.py`). Never absolute, `~`-prefixed, or parent-
  folder paths. Logs record the working directory as `.`, scratch as
  `<scratch>`, and anything outside the repo as `<workspace>`.
- **No personal identifiers anywhere:** no names, usernames, emails,
  account or org IDs, org memberships, folder layout, or other
  projects' names. If a value is needed at runtime, read it from the
  environment; never write it down.
- **Commit messages describe the technical change only.** Never mention
  privacy, redaction, names, the author, or why something personal was
  removed. Example: "docs: normalize attribution wording", not
  "refer to the author by role, not name". Same for PR text, card
  text, and log notes.
- Commits that only add the author's own writing carry no Co-Authored-By trailer; commits with Claude-written content do.
- **Public tone:** impersonal and technical. Refer to the person as
  "the author" only where attribution is required (e.g. the takeaway).
- **Before every commit:** the pre-commit hook must pass. Never bypass
  it (`--no-verify`).
- **Before every push or upload:** show the author the list of commits
  or files, plus the scan result, and wait for OK.
- **Upload logs:** run every Hugging Face upload (`hf upload`,
  `tools/publish_episodes.py --upload`, Hub API scripts) through
  `tools/logrun.sh publish-<slug> -- <command>`. Never write a log by
  hand. Git pushes are not logged here; GitHub records them.
- Exception: logs written before the repo-relative logger (commit ec43081) are kept as recorded; later logs follow this rule.

## Measurement plan

- **Latency:** report per request **and** per replanning round (sum of requests for the
  same frame), mean and p50/p90/p99, over successful episodes **and** over all episodes.
  Also report upstream's `infer_latency_mean_ms` and `effective_infer_latency_mean_ms`
  so ours can be compared with theirs.
- **Hardware:** Modal L40S (Ada, sm_89, same generation as the paper's RTX 4090D, ~864 vs
  ~1008 GB/s memory bandwidth). Judge ratios, not absolute ms.
- **Primary ratios:** FLASH+Triton vs Triton-pi0 (paper ≈2.08x, same kernels, clean
  baseline) and vs Torch-pi0 (paper 3.04x).
- **Verdict criteria:** `VERDICT_CRITERIA.md` (carried over from the sandbox draft, see
  below). Update it for the L40S and the hackathon's own falsification criteria for this
  claim, get the author's acceptance, log it as a decision, and **freeze it before the first
  real (non-smoke) run.** Later changes need a new dated decision and are reported.
- **Success rate:** state the statistical power of the trial count used; a reduced run
  can detect large drops but not the paper's sub-1-point differences.
- **Optional if time allows:** a latency-only threshold sweep (tau 0.05 vs 0.15).

## Sandbox carry-over and disclosure

Before kickoff (Nov 19–25) a private sandbox (`../flash-sandbox`) was used to read the
upstream code, inspect one draft checkpoint, and prototype a measurement harness. Nothing
was run on a GPU and no LIBERO episodes were run.

- **May be copied in, unchanged, in one commit** whose message cites sandbox commits
  `355ea77` and `bc86ddd`: the paper-agnostic utilities `harness/stats.py`,
  `harness/timer.py`, `harness/env_info.py`, `harness/results.schema.json`,
  `harness/tests/`, and the draft `VERDICT_CRITERIA.md`.
- **Written fresh in this repo:** everything FLASH-specific (Modal app, `run.py`, analysis,
  plots, verdict, README, explainer).
- **README disclosure (keep this wording accurate):** "Before the hackathon (Nov 19–25) I
  read the upstream code, inspected one released draft checkpoint on CPU, and prototyped
  paper-agnostic timing/statistics utilities and draft verdict criteria in a private
  sandbox. Those utilities were copied in at commit <sha> and are marked as such. No GPU
  runs or LIBERO episodes happened before Dec 8. All FLASH-specific code and all results
  here were produced Dec 8–13."

## Prior findings (read in code @ da6cecc before Nov 30, not run; re-verify)

These are leads to check, not results.

- Backends: `--backend triton` (Triton kernels) and `--backend compiled` (plain PyTorch
  with torch.compile, undocumented) in `scripts/spec/spec_serve_policy.py`.
  `--force-full-each-round` disables the flash path. Likely mapping:
  Triton-pi0 = `triton --force-full-each-round`; FLASH-pi0 = `compiled`;
  Torch-pi0 = `compiled --force-full-each-round` (the paper doesn't say; asked upstream).
- **Server default threshold is 0.3; the paper and `main_exp.json` use 0.15.** Always
  pass it explicitly.
- `scripts/spec/exp/config/main_exp.json` holds the paper's per-suite settings
  (t_list [0.1, 0.05], periodic full refresh 4 for goal / 2 for libero_10, gripper rules
  off for object, seed 7, 50 trials/task). K=2, H=50, 12 actions per replan, 10 steps.
- Server timing (`sample_actions_ms`) excludes preprocessing, output transforms, and the
  network; includes verification on flash rounds. A rejected flash round (L=0) triggers a
  second request on the same frame; both are counted.
- `analyze_sweep.py`: `infer_latency_mean_ms` = per-request mean of means;
  `effective_infer_latency_mean_ms` = pooled total time / requests that executed actions.
  Both use successful episodes only. Warmup default 0 via `run_sweep`, 3 when run directly.
  Missing `infer.jsonl` files are silently skipped.
- Draft checkpoints: `Dexmal/RealtimeVLA-Flash` (`draft_libero_{spatial,object,goal,10}.pt`,
  HF commit `77b9a6f`). Spatial inspected on CPU: 110,288,903 params, one Gemma-2B-sized
  block, 50 action queries, 2048→7 head; all 14 keys the Triton converter needs are present.
  - **Risk:** the two RMSNorm weights are **bf16** while everything else is fp32, and
    `convert_for_triton.py` doesn't cast them (`triton_pi0_runtime.py:487-488`). How the
    Triton draft graph handles the mixed dtypes is untested; watch for it in the smoke test.
  - **Open:** checkpoint `meta` and its internal archive name (`draft_v2_vlm1_4x4090`)
    suggest an earlier/internal training-script version than the released one. Whether
    these are the exact weights behind Table 1 is unknown; say so in the README.
- Upstream issue asking which field is "Lat" and how Torch-pi0 was configured is drafted
  in the sandbox (`drafts/upstream-issue-table1-latency.md`) but **not posted**.
- Logs leaked the home path once in the sandbox. `env_info` redacts it by default; write
  commands with `~` or relative paths.
- `pi0_benchmark.py` is a dummy-weight micro-benchmark with `--prompt-len 0`; not a
  latency result.
