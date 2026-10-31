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
- 2026-11-01: **Part C gate fails** (job 371489, `reports/SIB_CALIBRATION.md`, `manifests/sib_thresholds.json`): no tau_c in the grid gives BENCH edge precision >= .6 with <= 10% of visible molecules connected (best tau .9: precision .393, visible share .125); the lib_max >= .9 anchor rule has BENCH precision .431 (31/72) vs the plan's .9. netlib was checked against a naive reference. Per DECISIONS 14-16 SIB is stopped; P-NET-A0 / P-SIB / SIB arms dropped; P-COLL demoted to filler (D1 failed).
  Remaining plan: Part A0 verdict (Mirror job 371476 still pending on `research`), then Part A (NC stage) in whichever branch A0.4 gives, then S1 = P-NC-A0, P-NC-MIR, P-NC-FPM.
  **For the user (non-blocking):** the BENCH precision criterion cannot pass on an instrument with almost no analog families, and 12.5% of the visible molecules connect even at tau .9 (Enveda-180 holds analog series), so the plan's two network gates may be mis-specified for this data. If you want the network measured on the hidden set anyway (P-NET-A0 at tau .9), say so here; I will not relax the gate myself.
- 2026-11-01 (later): Part A engineering in progress. Built and committed: `stage/nc_stage.py` (derived from the NOH stage by `scripts/make_nc_stage.py`), `stage/nc_rows.py` (+ tests), `scripts/build_nc.py` (A0 package + NC cell), `scripts/build_tier.py` (CAT tier flags; job 371490 running), local runner and BENCH checker. Mirror pre-test job 371476 is running on an H100 (group 0 of 4 done: 106/106 items).
  Kaggle quota read: 0 of 21,600 s used, refresh 2026-11-07 00:00 UTC. Next: A0.4 verdict, tier asset -> Kaggle dataset `exp026-nc-assets`, build arms, A6 rehearsals (48-slice parity, visible fixture + fast-path proof, 467-slice timing, NEG_ONLY POOL/LIB sanity).
- 2026-11-01: **A0.4 fired: NC-RET demoted** (MIR MRR@25 at size 100 = .088, CI .062-.116, n = 264, threshold .10; `reports/SHADOW_PRETEST.md`, `manifests/decision.json`). 128 of 264 in-set molecules have no Mirror-scorable spectrum (prior order = random on SHADOW); Mirror-covered molecules: Mirror .148 / final .137. Branch (DECISIONS 22-23): C and D done first (both negative), NC stage built afterwards (36 days left > 10), P-NC-A0 first, then P-NC-MIR / P-NC-FPM after A6.
- 2026-11-01: **S1-demoted: P-NC-A0 submitted** (kernel `menoobedrosian/exp026-p-nc-a0` v1, submission 57853274, code commit f8e0478 / notebook sha 644cb444..., fast-path proof 4/4, commit run 427 s, GPU quota used 395 s of 21,600). Hidden run ~4.5 h; read the score only after checking the output size and receipt. Running: local 48-slice end-to-end rehearsal of NCM (job 371505). Done: A6 NEG_ONLY POOL/LIB sanity (truth-in-CAT 40/40, MIR MRR@25 .685, machinery check only), stage-off parity of the row writer on the 48-slice A0 output (byte-identical, 16 NC molecules).
