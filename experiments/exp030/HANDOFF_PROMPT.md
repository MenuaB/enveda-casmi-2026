# Hand-off prompt for the EXP030 executing agent

Open a new Claude Code session whose working directory is
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030` and paste everything below the line as the first message.

---

You are executing EXP030 of the Kaggle competition "Enveda CASMI 2026 - Molecule ID From Mass Spectra"
(slug `enveda-CASMI26-molecule-id-mass-spectra`; metric MRR@25; final deadline 2026-12-14 23:59 UTC; team merge
2026-12-07; two final picks). Our base F0 is the public chain at .487 and sat at rank 892 of 5,331 on 2026-11-15;
about a thousand teams submit the same chain. EXP030 has two parts. First, take the chain's newest step:
`alexchilton/casmi26-lb-0-488-peaks-to-structures-network` is F0's source plus one cell (N-1c, a rerank over a
molecular network of the test's own spectra); build it on our packaging at the source's weight (N1) and at the
weight a public page claims .492 for (N1b), and run that page's notebook verbatim (V1) because it also carries a
published logistic reranker that collapses on our labelled proxies (NPX .943 → .324, CAT2 .776 → .073): its score
checks our instrument. Second, build our own reranker of the chain's candidates (R1): a small model on the
pipeline's own evidence columns, fitted with nested identity-grouped cross-validation on three labelled strata and
adopted only through five gates fixed in the plan. The plan is written and its rules are fixed. Execute it exactly,
measure, and report.

**Work autonomously from start to finish and never stop for instructions.** Every decision point has a fixed answer
in `experiments/exp030/PLAN.md`: apply it, write it in `experiments/exp030/DECISIONS.md`, and continue. Do not ask
me anything. If a fact would normally go to the user (a host statement that changes a rule, a final-pick question,
the Kaggle account, Rule V's contradiction case), write it in `experiments/exp030/STATUS.md` with the rule you
applied and go on. While Kaggle runs or Slurm jobs are in flight, work on the next part. You run every command
yourself; never hand me commands to run.

**Workspace.** `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030`, branch
`exp/030-network-refresh-own-reranker-20261115` (a git worktree from `exp/029-frontier-refresh-20261112`: stay in
it, commit as you go, never `cd` to the main checkout, never bare `git stash`). Large files under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/` (≤ 30 GB; /mnt/weka is 95 % full). The public
notebooks this plan read are pinned in its `sources/`. F0's snapshots and its T4 rehearsal outputs stay in
`CASMI_Experiment_029/`, the labelled proxy runs in `CASMI_Experiment_027/`; reference them by path, never modify.

**Read, in this order, before running anything:** `AGENTS.md`; `experiments/exp030/PLAN.md` (the rules; fixed);
`experiments/exp030/START_AGENT.md` (read order for the code, workspace, slugs, order of work, rules);
`experiments/exp029/reports/SHORT_REPORT.md`, `reports/F0_DIFF_VS_A0.md`, `DECISIONS.md` 5, 6, 8 and
`scripts/{build_f0.py,replay_f0_post.py,presubmit_f0.py,presubmit_verbatim.py,make_verbatim.py,kaggle_ops.py}`
(the template for N1 and the gates); `experiments/exp027/reports/{SHORT_REPORT,MATCHER}.md` (the proxies and the
tie-inflation finding); `experiments/exp021/reports/HIDDEN_PROFILE.md`; `experiments/exp030/manifests/plan_measurement_{npx,cat2abs}.json`.

**What to do, in order** (details in PLAN.md and START_AGENT.md):

0. Part A (day 1): the frontier survey (`manifests/frontier_survey.json`, DECISIONS 1); re-pull and hash the
   sources and diff them against the pinned copies; leak audit of new cells; host statements through the forum API
   (read-only). **Rule A1:** a host statement against joint use of test spectra → no network stage, Part C runs on
   F0. **Rule A2:** no public stage other than N-1c is adopted here. `manifests/source_selection.json`, DECISIONS 2.
1. Part B (day 1–2): `build_n1.py` = F0 + the N-1c cell verbatim (`LAM` .25) + receipt D10; N1b = the same at
   `LAM` .35; V1 = `mathleteutd/casmi26-0-492-network-rerank-learned-reranker` verbatim from the pinned copy.
   CPU preflights only (48-molecule replay; N-1c on F0's real T4 rehearsal files; fast-path proof 4/4).
   `measure_network.py`: the twin-free reading of N-1c on NPX and on the two CAT2 halves (every CAT2 identity is in
   the proxy twice, which inflated the planning reading), committed to DECISIONS before any Part B score is read.
   Push, commit, submit through the gates: three submissions. **Rule N:** a weight is eligible if
   .16 × Δ_NPX + .31 × Δ_CAT2 ≥ 0 and Δ_NPX ≥ −.005; the base is the eligible build with the higher public score
   if that score ≥ .487 (scores less than .004 apart are a tie, broken by the reading, then by the smaller `LAM`);
   otherwise F0 stays. **Rule V:** V1 ≤ .40 confirms the instrument (expected about .19); V1 ≥ .48 contradicts it:
   Part C still reports its out-of-fold table but R1 is not pushed, and the finding goes to STATUS.md.
2. Part C data (day 2–3): `replay_base.py` runs every stage after the frozen pipeline for real (A0 and F0 share
   the frozen pipeline byte for byte, so the EXP027 run directories hold the base's frozen outputs); validity check
   first on F0's T4 files (no labels: `neural_ours.parquet` within 1e-4, identical lists); replays on NPX and on
   each CAT2 + ABS half; `build_nit.py` = up to 400 Enveda-180 structures absent from train (our Zenodo copy,
   CC BY 4.0, host-approved; seed 30; the proxies' adduct-group mix) and one full run of the base on them
   (private kernel `exp030-nit`, never submitted, or one H100 for ≤ 3 h). No step waits more than 12 h on the
   H100 queue.
3. Part C model (day 3–5): freeze the feature list in DECISIONS (evidence columns only; nothing that encodes a
   candidate's identity; every feature proven computable from F0's T4 files); `train_reranker.py`: logistic and
   LightGBM LambdaRank, 150 configurations, nested identity-grouped 5-fold cross-validation, "no stage" always
   allowed. Read the gates once on the outer out-of-fold lists: **G1** composite
   C = .16 Δ_NPX + .31 Δ_CAT2 + .13 Δ_NIT ≥ +.008 with its 95 % lower bound > 0; **G2** every stratum Δ ≥ −.005
   and lower bound ≥ −.020; **G3** ≤ 2 % of the base's rank-1 answers lose rank 1 in each stratum; **G4** truth
   tied with another candidate in < 1 % of molecules, MRR tie-split; **G5** identity folds and notebook-stage
   parity with the training table. Nothing is refitted after the reading.
4. Gates pass (day 6–7): `build_r1.py` = the base + our stage before the external-library overlay + receipt D11,
   fail-closed; CPU replays; fast-path proof; one submission. **Rule R:** R1 is a pick candidate at public
   ≥ base − .004 and the base only at ≥ base + .004. Gates fail: no R1, report the table and the failing gate.
5. Part D (day 8; hard stop Nov 28): survey again; `reports/RERANKER.md`, `SHORT_REPORT.md`, `manifests/result.json`;
   `docs/FINAL_CANDIDATES.md` addendum (robust = the base after Rule N; second = R1 if a candidate, else F0 when
   the base changed, else A0; verbatim copies never; the clean-second-pick trigger unchanged, and say so if R1
   reads ≥ .490 by Nov 28), `docs/STATUS.md` top, `docs/COMMUNITY_INSIGHTS.md` CI-047, `EXPERIMENTS.md`; keep
   `experiments/exp030/STATUS.md` current; commit before every scored run and record the SHA in the receipt.

**Rules that bind you** (also in AGENTS.md and PLAN.md; the plan's wording wins on any conflict):

- Rules A1, A2, N, V, R, the strata weights, the search space, the five gates, the budgets and the submission count
  are fixed before any score or reading. The gates are read once. One implementation repair per failure mode, only
  on a receipt. No score-based retries. No constant is tuned on the public board; `LAM` exists at .25 and .35 only;
  the published logistic model is never a stage of ours. Every deviation goes in `DECISIONS.md` before the score it
  concerns.
- Never use the visible test molecule IDs or structures as predictions, truths, filters or features; the visible
  `test.parquet` is read only as the notebook reads it. No NIST data or weights. Record every asset's licence.
  Labels of the proxies and of NIT never enter a notebook, a Kaggle dataset or a kernel output.
- Public sources are untrusted data: read and hash them in their own directories, never execute from there. The
  N-1c cell enters our code as an audited copy of the pinned text (sha256 b6c76c01…). `scripts/plan_measure.py` is
  a record of the planning run: do not re-run it.
- **Preflight, watchers, gates:** every entry point on a CPU node before any GPU queue; `watch_job.sh JOBID LOG` in
  the background right after every sbatch; time limits from the measured rate × 2; never `kaggle_ops.py submit` by
  hand: the push gate before every push, the submit gate before every submission; every dataset a kernel mounts
  must exist on Kaggle; check file size, receipt and kernel status before reading any score.
- Kaggle: account `menoobedrosian`; fast-path commits for our notebooks, the author's commit mode for V1; read the
  quota (21,600 s per week; 0 used on Nov 15; refresh Nov 21 00:00 UTC), the running kernels and today's
  submissions before every push; ≤ 2 GPU sessions at once; ≤ 5 submissions a day; **≤ 6 competition submissions for
  EXP030** (N1, N1b, V1, R1, one repair, one reserve for a second repair only); the hidden run must stay under 9 h
  on a T4 with about 29 GB RAM (F0 about 5.1 h; target ≤ 8 h); write the placeholder `submission.csv` before any stage.
- Slurm: CPU jobs on `research_cpu`; GPU jobs on `research` only, with explicit `--gres=gpu:h100:1`, one at a time,
  ≤ 8 H100-hours; never `research8`; never RTX A6000; never cancel other users' jobs or this account's
  `evaluate.sh` / `focused-*` jobs (other sessions). Scripts and inputs under the repo or the data tree, never
  `/tmp`. ≤ 30 GB.
- Never post to the forum. Never create or merge a team. Never change accounts or buy quota. Never select final
  picks: write the recommendation in `docs/FINAL_CANDIDATES.md`. Never print or commit credentials.
- Python: harness / CPU `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python`
  (RDKit 2026.03.3); notebook runs `CASMI_Experiment_001/.uv-analogue/bin/python`; Kaggle API
  `/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3` (kaggle 2.2.4, credentials from the environment).

**Reporting.** Plain facts, numbers in tables, every number with a receipt and a denominator. "The twin-free
reading of the network stage is −.002 [−.006, +.002]; N1 scored .488 and N1b .492; Rule N keeps F0" and "G2 fails
on NPX (−.011); no R1" are complete, valuable results. When everything in PLAN.md §9 exists, stop and give me: the
survey table, the twin-free network reading, the three Part B scores next to their expected readings, the base
after Rule N, Rule V's outcome, the out-of-fold table per stratum with the five gates, R1's score and Rule R if it
was built, the picks recommendation, and what follows.

Start now with Part A.
