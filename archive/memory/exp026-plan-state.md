---
name: exp026-plan-state
description: "EXP026 FINISHED 2026-11-01 in wt-exp026 — B1 kill fired (NC probes all .007 = A0's own credit on no-core molecules), SIB gate and DISTINCT failed, A0 .477 stays base; one open reading limit (hidden fall-back not separable); next EXP027 = MIRROR-W2 / CONSENSUS / XENC"
metadata:
  node_type: memory
  type: project
  originSessionId: 46b8ec5d-d20b-4996-8f61-2b9ca8a76937
  modified: 2026-11-01T06:22:19.950Z
---

EXP026 ran in worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp026` (branch `exp/026-unique-approach-plan`, last commit 00876bc). The user said "Run it here" on 2026-11-01 after start_session was blocked, so this session was the executor. Everything is in `experiments/exp026/{PLAN,START_AGENT,DECISIONS(1-29),STATUS}.md`, `reports/SHORT_REPORT.md`, `manifests/{decision,result}.json`; docs updated (`docs/FINAL_CANDIDATES.md`, `docs/STATUS.md`, `docs/COMMUNITY_INSIGHTS.md` CI-043, `EXPERIMENTS.md`).

**Outcome:** no arm beats A0 (public .477, base; B0 .463 fallback). A0.4: MIR MRR@25 at set size 100 = .088 (CI .062-.116, n 264) < .10 -> NC-RET demoted. D1 DISTINCT dMRR@25 -.0009 fails. Part C gate fails (best tau .9: BENCH edge precision .393 vs .6; visible connected share .125 vs .10) -> SIB stopped. Hidden probes: P-NC-A0 v2 57856386 .007, P-NC-MIR 57856491 .007, P-NC-FPM 57856767 .007 -> **B1 kill fires**; P-NC-A0 v1 57853274 (NameError cell, failed open) .477 is not a reading. A0's rows earn .007 (about one public molecule) on the no-core molecules. A6: NC stage 500/500 molecules, 1,522 s on an H100, 10.8 GiB, 0 failed open; the full 500-slice run failed in A0's own cell-59 health check (slice has no GLACIER-scorable molecule, DECISIONS 28). ~3.6 H100-h, 4 submissions, Kaggle GPU 1,840 of 21,600 s (refresh 2026-11-07).

**Open reading limit:** hidden reruns expose no file size or receipt, so "NC rows earned the same as A0's" and "the NC stage fell back to A0's rows" give identical scores; local label-free overlap (`manifests/nc_overlap_slice500.json`: NC rank-1 == A0 rank-1 only 7.8%; A0 rank-1 at slots 21-25 for 61.6%) says a working stage usually changes A0's hits. No score-based retry (DECISIONS 26, 29). Optional diagnostic (user's call): NC rows only, no A0 rows kept, `C` elsewhere; fall-back reads .000.

**Open for the user** (all in `experiments/exp026/STATUS.md`): the diagnostic above; clean-base trigger (rec.: B-clean as second final pick only if a unique stage reaches public >= .49 by 2026-11-28 or the host says every entry is checked); forum question on thread 752297 (never posted by the agent); whether the SIB gates were mis-specified (not relaxed); final picks (recommendation in `docs/FINAL_CANDIDATES.md`: A0 robust; second pick B0 or a clean base; no aggressive option above A0).

**Next:** EXP027 per START_AGENT (both gates failed -> Ideas 5-7): MIRROR-W2 on A0 (weight-0 parity, aggressive pick only), CONSENSUS (BENCH reorder gate), XENC only if CONSENSUS shows headroom. See [[exp025-sync-and-noh-state]], [[cluster-and-env-notes]].

**Why:** unique-approach experiment; every candidate-injection attempt on credited molecules lost publicly, so NC-RET acted only on the no-core rows (credit .007).
**How to apply:** never cd out of the worktree; CPU python is `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python`; replay a stage cell on a finished run dir AND run one full local probe before any scored push; design probes whose fall-back reads differently from success. The app's wrap_up / update_plan / start_session hooks time out often: write the closing message regardless.
