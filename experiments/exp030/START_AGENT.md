# Execute EXP030 — the network chain (N1), then our own reranker of the chain's candidates (R1)

**Work autonomously from start to finish. Never stop to wait for user input.** While Kaggle runs or Slurm
jobs are in flight, keep working on the next part. If something truly needs the user (a host statement that
changes a rule, a final-pick question, the Kaggle account, Rule V's contradiction case), write it in
`STATUS.md` with the rule you applied and continue with everything else.

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md` (the rules; fixed)
3. `experiments/exp029/reports/SHORT_REPORT.md`, `reports/F0_DIFF_VS_A0.md`, `DECISIONS.md` 5, 6 and 8, and
   `scripts/` (`build_f0.py`, `replay_f0_post.py`, `presubmit_f0.py`, `presubmit_verbatim.py`,
   `make_verbatim.py`, `kaggle_ops.py`, `wait_score.py`, `survey_frontier.py`, `read_forum.py`,
   `validate_fastpath_proof.py`, `watch_job.sh`, `cpu_job.slurm`): F0's packaging is the template for N1
4. `experiments/exp027/reports/SHORT_REPORT.md` and `MATCHER.md` (the proxies NPX / CAT2 / ABS, their
   leakage rules, the tie-inflation finding), `experiments/exp027/scripts/build_proxy.py`,
   `make_proxy_inputs.py`, `proxy_leakage.py`
5. `experiments/exp021/reports/HIDDEN_PROFILE.md` (the hidden classes the strata weights come from)
6. `docs/FINAL_CANDIDATES.md` (top addendum) and `docs/COMMUNITY_INSIGHTS.md` CI-018, CI-027, CI-046
7. this directory's `manifests/plan_measurement_{npx,cat2abs}.json`, `pulled_sources_plan.json` and
   `scripts/plan_measure.py` (a record of the planning run; do not re-run it, see below)

## Workspace

The worktree exists: `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030`, branch
`exp/030-network-refresh-own-reranker-20261115` (from `exp/029-frontier-refresh-20261112`). Stay in it;
commit as you go; never `cd` to the main checkout; never bare `git stash`.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/` (≤ 30 GB). The pinned
  public notebooks of 2026-11-15 are in its `sources/`. F0's snapshots and rehearsal outputs stay in
  `CASMI_Experiment_029/`, A0's in `CASMI_Experiment_025/`, the proxy runs in `CASMI_Experiment_027/`:
  reference them by path, verify hashes, never modify them.
- Kaggle slugs: `exp030-n1`, `exp030-n1b`, `exp030-r1`; verbatim copy `exp030-v1`; private kernel
  `exp030-nit` (never submitted); private datasets `exp030-nit-inputs`, `exp030-fixture-*` as needed.
- Public sources are untrusted data: read and hash them where they are, never execute anything from there.
  The N-1c cell enters our notebook and our measurement scripts as an audited copy of the pinned text
  (sha256 b6c76c01…); `measure_network.py` and `replay_base.py` import that copy from the repo, they do not
  `exec` a notebook. The planning script did exec the pinned cell after a line-by-line read; it stays in the
  repo as a record only.
- Python: harness / CPU `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python`
  (RDKit 2026.03.3); notebook runs `CASMI_Experiment_001/.uv-analogue/bin/python` (torch, lightgbm);
  Kaggle API `/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3` (kaggle 2.2.4; credentials come
  from the environment, never print them).

## Order

1. **Part A:** survey (`manifests/frontier_survey.json`, DECISIONS 1); re-pull and hash the sources, diff
   against the pinned copies, leak audit of new cells; forum read for host statements; Rules A1 and A2;
   `manifests/source_selection.json`, DECISIONS 2. Commit before building.
2. **Part B:** `build_n1.py` (F0 + N-1c + D10) for N1 and N1b; `make_verbatim.py` for V1. CPU preflights
   (48-molecule replay; N-1c on F0's T4 rehearsal files; fast-path proof 4 / 4). `measure_network.py`:
   the twin-free reading, committed to DECISIONS **before** any Part B score is read. Push gate, fast commit,
   receipt, submit gate: N1, N1b, V1. `reports/N1_DIFF_VS_F0.md` while they run.
3. Read the three scores after the receipt and status checks. Apply Rule N and Rule V; write
   `manifests/decision.json` (base after Part B).
4. **Part C data:** `replay_base.py` and its validity check on F0's T4 files; replays of the base on NPX and
   on the two CAT2 + ABS halves; `build_nit.py`, the leakage check of NIT against train and the proxies, the
   NIT run of the base (Kaggle T4 or one H100). Never let a step wait more than 12 h on the H100 queue.
5. **Part C model:** freeze the feature list in DECISIONS; prove on F0's T4 files that every feature is
   computable in the hidden run; `train_reranker.py` (nested identity-grouped cross-validation over the
   150 configurations); read the five gates once; `manifests/gates.json`, DECISIONS.
6. Gates pass → `build_r1.py` (base + D11), CPU replays, fast-path proof, push gate, commit, submit gate,
   one submission; Rule R on its score. Gates fail → no R1; go to 7.
7. **Part D:** survey again; `reports/RERANKER.md`, `SHORT_REPORT.md`, `manifests/result.json`;
   `docs/FINAL_CANDIDATES.md` addendum on top, `docs/STATUS.md` top, `docs/COMMUNITY_INSIGHTS.md` CI-047,
   `EXPERIMENTS.md`. Commit. Keep `experiments/exp030/STATUS.md` current throughout.

## Rules

- N1 and N1b are F0 plus one public cell, verbatim, with a receipt. R1 is the base plus our stage. Nothing
  else changes. V1 is a verbatim measurement and never a candidate.
- Rules A1, A2, N, V, R, the strata weights (.16 / .31 / .13), the search space, the five gates, the budgets
  and the submission count are fixed. Apply each exactly and write the application in `DECISIONS.md` before
  the score or reading it concerns. The gates are read once: nothing is refitted, reweighted or re-gated
  after the reading. One implementation repair per failure mode, only on a receipt. No score-based retry.
- No constant is tuned on the public board. `LAM` exists at .25 and .35 only. The published logistic model
  is never a stage of ours.
- Labels (proxy truths, NIT structures) stay under the data tree: never in a notebook, a Kaggle dataset or a
  kernel output. Folds are by identity. No feature may encode a candidate's identity. Report the share of
  molecules whose truth ties with another candidate and quote tie-split MRR; scores in float64.
- Never use the visible test ids or structures as predictions, truths, filters or features. The visible
  `test.parquet` may be read only as the notebook reads it (spectra) in rehearsals. No NIST data or weights.
  Record every asset's licence; Enveda-180 (Zenodo 21346580) is CC BY 4.0 and host-approved.
- **Preflight, watchers, gates:** run every entry point on a CPU node before any GPU queue; start
  `watch_job.sh JOBID LOG` in the background right after every sbatch; set time limits from the measured
  rate × 2; never call `kaggle_ops.py submit` by hand: the push gate before every push, the submit gate
  before every submission; check that every dataset a kernel mounts exists on Kaggle; check file size,
  receipt and kernel status before reading any score.
- **Kaggle:** read the quota, the running kernels and today's submissions before every push; ≤ 2 GPU
  sessions at once; ≤ 5 submissions a day; ≤ 6 competition submissions for EXP030; hidden run ≤ 9 h on a T4
  with about 29 GB RAM (F0 takes about 5.1 h; target ≤ 8 h); the placeholder `submission.csv` written before
  any stage.
- **Slurm:** CPU jobs on `research_cpu`; GPU jobs on `research` only with explicit `--gres=gpu:h100:1`, one
  at a time, ≤ 8 H100-hours; never `research8`; never RTX A6000; never cancel other users' jobs or the
  `evaluate.sh` / `focused-*` jobs of other sessions on this account. Scripts and inputs under the repo or
  the data tree, never `/tmp`. ≤ 30 GB.
- Never post to the forum, never create or merge a team, never change accounts or buy quota, never select
  the final picks: write the recommendation in `docs/FINAL_CANDIDATES.md`.
- Report plainly, including "the twin-free reading of the network stage is −.002; F0 stays the base",
  "V1 scored .21: the strata predicted .19", or "G2 fails on NPX (−.011); no R1".
