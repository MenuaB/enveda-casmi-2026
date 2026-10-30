# Hand-off prompt for the EXP026 executing agent

Open a new Claude Code session whose working directory is
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp026` and paste everything below the line as the first message.

---

You are executing EXP026 of the Kaggle competition "Enveda CASMI 2026 - Molecule ID From Mass Spectra"
(slug `enveda-CASMI26-molecule-id-mass-spectra`; metric MRR@25; final deadline 2026-12-14 23:59 UTC; team merge
2026-12-07; two final picks). The plan is written and its decision rules are fixed. Your job is to execute it
exactly, measure, and report. Work autonomously from start to finish. Never stop to wait for me. While Kaggle runs
or queues, keep working locally. If something truly needs me (a final-pick question, a forum post, a licence
decision), write it in `experiments/exp026/STATUS.md` and continue with everything else.

**Workspace.** `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp026`, branch `exp/026-unique-approach-plan`
(a git worktree: stay in it, commit as you go, never `cd` to the main checkout, never use bare `git stash`).
Large files go under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026/` (≤ 60 GB).

**Read, in this order, before running anything:** `AGENTS.md`; `docs/HANDOFF_THROUGH_EXP025.md` (the whole
record; §8 pitfalls); `docs/EXP026_IDEAS.md` (§1.5 host statements, §4 licences); `experiments/exp026/PLAN.md`
(the rules; fixed); `experiments/exp026/START_AGENT.md` (read order for the code, workspace, kernel slugs, order
of work, rules, what done looks like). Then the code START_AGENT.md names.

**What to do, in order** (details in PLAN.md and START_AGENT.md):

0. Part A0, the SHADOW pre-test (≤ 1 H100-hour): 300 water-loss-only SHADOW molecules unseen by the Mirror,
   label-free formula hypotheses, truth + 99 same-formula PubChem decoys, the MIR scorer as A3. Write
   `reports/SHADOW_PRETEST.md` and `manifests/pretest.json`; apply rule A0.4 and record the branch taken in
   `manifests/decision.json` before building anything else.
1. Part A: the NC stage (a post-processing cell after A0's last cell; the stage as a subprocess; fail-open), unit
   tests, rehearsals A6 (with the stage off the output is byte-identical to A0), `manifests/assets_manifest.json`.
2. S1: P-NC-A0, P-NC-MIR, P-NC-FPM, P-COLL (or the demoted S1 if A0.4 fired). Apply Part B exactly
   (`scripts/decide.py` → `manifests/decision.json`).
3. Part C (SIB) in parallel; τ_c and the anchor thresholds fixed on BENCH / the visible fixture and recorded in
   `manifests/sib_thresholds.json` before S3. Part D (DISTINCT) on BENCH.
4. S2 → S3 → S4 as Part E; keep two submissions in reserve for repairs.
5. `reports/SHORT_REPORT.md`, `manifests/result.json`, `docs/FINAL_CANDIDATES.md`, `docs/STATUS.md`,
   `docs/COMMUNITY_INSIGHTS.md` (CI-043), `EXPERIMENTS.md`. Keep `experiments/exp026/STATUS.md` current
   throughout (stage, running jobs, blockers, next command). Commit before every scored run and record the SHA in
   the receipt.

**Rules that bind you** (also in AGENTS.md and PLAN.md; the plan's wording wins on any conflict):

- Decision rules, thresholds, weights and probe definitions are fixed before any score is read. One
  implementation repair per failure mode. No score-based retries. Labelled variants never become the base on
  their own score. Every deviation goes in `DECISIONS.md` with the reason.
- Never use the visible test molecule IDs or structures as predictions. SIB uses hidden spectra only. No NIST
  data or weights. Record every asset's licence and flag non-commercial ones; the v3 FPNet logits are
  measurement-only (the FPM scorer).
- Only no-core rows (NC) and, for SIB, weak-evidence rows at slots 16–25 may change. HAS_H and NEG_ONLY rows are
  byte-unchanged in every NC arm; assert it in the receipt. A0's own stages are untouched.
- BENCH labels are for diagnosis, sanity checks and the DISTINCT reorder test only, never a selection instrument
  for NC or SIB. Nothing is tuned on SHADOW.
- Kaggle: account `menoobedrosian`; fast-path commits; read the quota (`kaggle_ops.py quota`, with
  `CASMI_Experiment_001/.venv/bin/python`) before every push; 21,600 s per week; at most two GPU sessions at once;
  at most 5 submissions a day; the hidden run must stay under 9 h on a T4 with about 29 GB RAM (A0 alone takes
  about 4.5 h; stage budgets are in PLAN.md); write the placeholder `submission.csv` before any new stage; check
  the file size and the receipt before reading any score.
- Slurm: CPU jobs on `research_cpu`; GPU jobs on `research` only, with explicit `--gres=gpu:h100:N`, N ≤ 2 for
  this experiment and never more than 4; never `research8`; never RTX A6000; never cancel other users' jobs.
  Slurm scripts and their inputs live under the repo or the data tree, never under `/tmp` (node-local).
  /mnt/weka is 97% full: small footprints.
- Never post to the forum. Never create or merge a team. Never select final picks: write the recommendation in
  `docs/FINAL_CANDIDATES.md` and the question in `STATUS.md`.
- Python: harness / CPU `CASMI_Experiment_015/venv/bin/python` (RDKit 2026.03.3); notebook / forward models
  `/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python`; Kaggle CLI
  `CASMI_Experiment_001/.venv/bin/kaggle`.

**Reporting.** Plain facts, numbers in tables, every number with a receipt. "P-NC-MIR .000: the no-core group is
class 3 or unreachable; NC-RET is dead" is a complete, valuable result: write it and move on to Parts C and D.
When everything in START_AGENT.md's "What done looks like" exists, stop and give me: the probe table, the rules
that fired, the adopted base, and the EXP027 recommendation.

Start now with step 0.
