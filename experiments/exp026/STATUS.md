# EXP026 status

- 2026-10-30: planning complete (`docs/EXP026_IDEAS.md`, `PLAN.md`, `START_AGENT.md`). No code, no GPU job, no
  Kaggle version, no submission yet. Planning diagnostics (CPU, read-only) under
  `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026/diag/`.
- 2026-10-30 (handoff): Part A0 (SHADOW pre-test, ≤ 1 H100-hour, demotion rule A0.4) added to `PLAN.md`;
  decisions recorded in `PLAN.md` "Decisions recorded at handoff"; paste-ready prompt for the executing agent in
  `HANDOFF_PROMPT.md`. Still no code, GPU job, Kaggle version or submission.
- Open for the user: (1) confirm or change the clean-base trigger (recommendation: build B-clean as the second
  final pick only if a unique stage reaches public ≥ .49 by 2026-11-28, or the host says every entry is checked);
  (2) post the forum question on thread 752297 or not (the agent never posts); (3) whether a SIB arm may be a
  final pick, once P-SIB is read.
- 2026-11-01: executing (agent running in this worktree). Lost 2026-10-30 to 2026-11-01 to failed session starts; nothing ran in that time.
  Stage: Part A0 (SHADOW pre-test). Phase 1 done (job 371475, candidate sets: 264 scored sets of 300; commit 310f59d). Phase 2 (Mirror, 1 H100) = job 371476, pending on `research`.
  Next command: when 371476 ends, `sbatch --job-name=exp026-a0rep experiments/exp026/scripts/cpu_job.slurm experiments/exp026/scripts/a0_pretest_report.py` (or run it directly: it is light), then read `manifests/decision.json` (rule A0.4).
  Blockers: none. Questions for the user: none yet (clean-base trigger and forum question still open; SIB arms stay measurements).
- 2026-11-01: Part D1 (DISTINCT on BENCH, B0 lists, lib_max evidence, job 371487): 15 collision groups, 5 resolved, 5 rows changed, dMRR@25 -.0009 (CI -.0022 to 0) -> **D1 does not pass**; DISTINCT is not included in any arm (D3 not triggered). P-COLL (D2) still runs in S1/S1-demoted as a bound. Report: `reports/D1_DISTINCT.md`.
