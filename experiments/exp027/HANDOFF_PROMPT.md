# Hand-off prompt for the EXP027 executing agent

Open a new Claude Code session whose working directory is
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027` and paste everything below the line as the first message.

---

You are executing EXP027 of the Kaggle competition "Enveda CASMI 2026 - Molecule ID From Mass Spectra"
(slug `enveda-CASMI26-molecule-id-mass-spectra`; metric MRR@25; final deadline 2026-12-14 23:59 UTC; team merge
2026-12-07; two final picks). The plan is written and its rules are fixed. Execute it exactly, measure, and report. Work
autonomously from start to finish. Never stop to wait for me. While Kaggle runs or queues, keep working locally. If
something truly needs me (a final-pick question, a forum post, a licence decision, the Kaggle quota), write it in
`experiments/exp027/STATUS.md` and continue with everything else.

**Workspace.** `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027`, branch `exp/027-credited-half-matcher` (a git
worktree: stay in it, commit as you go, never `cd` to the main checkout, never bare `git stash`). Large files under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/` (≤ 60 GB; /mnt/weka is 97% full).

**Read, in this order, before running anything:** `AGENTS.md`; `docs/HANDOFF_THROUGH_EXP025.md` (§8 pitfalls);
`experiments/exp026/reports/SHORT_REPORT.md` and `experiments/exp026/DECISIONS.md`; `experiments/exp027/PLAN.md` (the
rules; fixed); `experiments/exp027/START_AGENT.md` (read order for the code, workspace, kernel slugs, order of work, rules,
what done looks like). Then the code START_AGENT.md names.

**What to do, in order** (details in PLAN.md and START_AGENT.md):

0. Part P on day 1: P-TOP1 (A0's rank 1 plus fillers) and P-CAT-FWD (Mirror-ordered same-formula catalogue set with A0's
   25 removed; no A0 row ever kept; fall-back = fillers). Replay on a finished run dir, one full local run of each probe
   notebook, fast-path proof 4/4, then push and submit S1. Apply P1–P3 with `scripts/decide.py` the moment both scores are
   read. If P1 fires, stop Part M, write the report and `docs/FINAL_CANDIDATES.md`, and run only Part F.
1. Part Q in week 1: the proxy (NPX with a filtered train.parquet mount; CAT2 = 112 SHADOW COCONUT members + 112 BENCH POOL;
   ABS), leakage tests, two local A0 runs, `reports/PROXY_PROFILE.md` with the Q5 acceptance reading. Part F alongside:
   MIRROR-W2 on A0 with weight-0 parity, one submission.
2. Part M in weeks 2–3: the cross-encoder (M-A and M-B, ≤ 4 runs, ≤ 24 h each, ≤ 2 H100s), harness and proxy evaluation,
   G-R / G-X read once, `reports/MATCHER.md`, `manifests/matcher_manifest.json`.
3. Part I in week 4: Arm R cell; detector fit and operating point in `manifests/detector.json`; P-GATE; rehearsals; S2 then
   S3; S-adopt applied.
4. `reports/SHORT_REPORT.md`, `manifests/result.json`, `docs/FINAL_CANDIDATES.md`, `docs/STATUS.md`,
   `docs/COMMUNITY_INSIGHTS.md` (CI-044), `EXPERIMENTS.md`; keep `experiments/exp027/STATUS.md` current; commit before every
   scored run and record the SHA in the receipt.

**Rules that bind you** (also in AGENTS.md and PLAN.md; the plan's wording wins on any conflict):

- Decision rules, gates, thresholds, the fusion weight (chosen once on CAT2), the detector operating point and probe
  definitions are fixed before any score is read. One implementation repair per failure mode. No score-based retries.
  Variants never become the base on their own score. Every deviation goes in `DECISIONS.md` before the score it concerns.
- Probes never keep A0 rows outside their definition; their fall-back is fillers. Arm R reorders A0's 25 only. Arm X
  replaces rows only where the detector flags and only if P-GATE ≤ .004. No reciprocal-rank fusion of new candidates into
  unflagged rows. CAT tier only; no PubChem-only candidates.
- Labels are for training and scoring only. The proxy never trains, early-stops or selects a model, and is never tuned to
  pass its acceptance. Nothing from the v4g bundle, the FPNet logits or the sanpier model enters the matcher.
- Never use the visible test molecule IDs or structures as predictions. No NIST data or weights. Record every asset's
  licence and flag non-commercial ones.
- Kaggle: account `menoobedrosian`; fast-path commits; read the quota (`kaggle_ops.py quota`, with
  `CASMI_Experiment_001/.venv/bin/python`) before every push; 21,600 s per week; at most two GPU sessions at once; at most
  5 submissions a day; the hidden run must stay under 9 h on a T4 with about 29 GB RAM (A0 alone about 4.5 h); write the
  placeholder `submission.csv` before any stage; check file size and receipt before reading any score.
- Slurm: CPU jobs on `research_cpu`; GPU jobs on `research` only, with explicit `--gres=gpu:h100:N`, N ≤ 2 for this
  experiment and never more than 4; never `research8`; never RTX A6000; never cancel other users' jobs. Slurm scripts and
  their inputs live under the repo or the data tree, never under `/tmp`.
- Never post to the forum. Never create or merge a team. Never change accounts or buy quota. Never select final picks:
  write the recommendation in `docs/FINAL_CANDIDATES.md` and the question in `STATUS.md`.
- Python: harness / CPU `CASMI_Experiment_015/venv/bin/python` (RDKit 2026.03.3); notebook / forward models / training
  `/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python` (a new venv under
  `CASMI_Experiment_027/venv` is fine for the GNN; record versions); Kaggle CLI `CASMI_Experiment_001/.venv/bin/kaggle`.

**Reporting.** Plain facts, numbers in tables, every number with a receipt and a denominator. "H_in .009, H_out .003: the
remaining public credit is novel structures" is a complete, valuable result. When everything in START_AGENT.md's "What
done looks like" exists, stop and give me: H_in and H_out, the proxy acceptance reading, the gate readings, the arm scores
if any, the adopted base, and the recommendation for what follows.

Start now with Part P.
