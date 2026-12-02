---
name: exp021-hidden-profile-state
description: "EXP021 (control + 8 attribution probes on R) FINISHED 2026-10-20: control .439, R = 33% TRAIN / 55% OTHER / 8% PUBCHEM / 3% GEN, weak band 67%; worktree, refs, recommended EXP022"
metadata:
  node_type: memory
  type: project
  originSessionId: d4dbb7ee-ce62-494e-a27c-9a5020c095e7
  modified: 2026-10-19T10:06:44.550Z
---

EXP021 runs in worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp021` (branch `exp/021-hidden-profile-20261015`, from exp/020; exp014 already an ancestor). Plan/agent files `experiments/exp021/{PLAN,START_AGENT}.md`. Data under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_021/` (package/, logs/, proof/, kaggle_outputs/, ledger.jsonl). Python for tests/CPU: EXP015 venv; Kaggle API + notebook runs: `.uv-analogue` python. `kaggle_ops.py` copy: `experiments/exp021/scripts/kaggle_ops.py` (quota|push|wait|submit|submissions).

Done (2026-10-19): Part A control = FP1 notebook with MF_W3=0 + guard line (cells 0 and 18 only differ; builder `scripts/build_control.py`; fixture dataset reused `exp020-fixture-fp1`); fast-path proof all_ok (manifests/fastpath_proof_ctrl.json, CPU partition works for the proof); kernel `menoobedrosian/exp021-ctrl` v1 committed on fast path (receipt verified); **submitted 2026-10-19 10:06 UTC as ref 57392316** (day 1, submission 1 of 5). Expected .439; < .435 => packaging/env problem, stop and diagnose. Quota 0/21,600 s used, refresh 2026-10-24.
Probe module `experiments/exp021/exp021_probe.py` + tests (10 pass, run with EXP015 venv `PYTHONPATH=. python experiments/exp021/tests/run_tests.py`; synthetic molecules must avoid hydrazine/N-chains: tautomer canonicalisation blew up to hours). Classes TRAIN>GEN>PUBCHEM(channel-only: not pool, not engine-2)>OTHER; probes P1 TRAIN, P2 PUBCHEM, P3 OTHER, P4 GEN, P5 TOP1, P6 LIB-HI, P7 LIB-MID, P8 CORE-ADDUCT.

Update 2026-10-19 12:10 UTC: probes built+proven. BENCH-mini rehearsal closure OK on labelled lists (P1+P2+P3+P4 = R = .4217); visible rehearsal done (probe cell adds ~0 peak RAM; PSS peak 16 GB before it). Final kernels (differ only in EXP021_PROBE) in `CASMI_Experiment_021/package/probes_final/`; dataset `menoobedrosian/exp021-probe-assets`; 8 fast-path proofs pass. Kaggle SLUGS come from titles: `exp021-p1-train`, `exp021-p2-pubchem`, `exp021-p3-other`, `exp021-p4-gen`, `exp021-p5-top1`, `exp021-p6-lib-hi`, `exp021-p7-lib-mid`, `exp021-p8-core-adduct` (v1 each). Pushes refused locally while 2 kernels run (reserved quota 2x21,600): push 2 at a time, wait COMPLETE, push next.
Submitted day 1 (2026-10-19): CTRL 57392316 (10:06), P2 57395702, P3 57395703 (12:09). P1, P5 kernels committing (pushed 11:54); submit after verifying receipts (`kernel_wait.py`, receipt in kaggle_outputs/<label>/exp017_receipt.json; full download is slow because of ice_site). Day 2 (Oct 20 UTC): P4, P6, P7, P8. Scores: `scripts/collect_scores.py` -> manifests/probe_scores.json; then `scripts/hidden_profile.py` (decision_rules.json fixed before scores). Closure check P1+P2+P3+P4 = .439 +-.003.

**CONTROL RESULT (2026-10-19 ~15:05 UTC): CTRL 57392316 scored .439 = R.** Packaging/env is neutral; the EXP020 drops (FP1 .417, MF1 .415, GF1 .416) were real harm of the third engine on the hidden mix. P5 kernel was still QUEUED on Kaggle (pushed 11:54 UTC, queued >3 h) while the hidden runs of CTRL/P2/P3/P1 ran.

**P1 TRAIN scored .146 (ref 57395725, 2026-10-19 ~16:54 UTC)**; EXP014 A-TRAIN on the .393 system was .126. P2/P3 pending; P4/P5 kernels QUEUED on Kaggle (error "Maximum batch GPU session count of 2 reached." for P6-P8 pushes: push them after P4/P5 commit).

**P3 OTHER .241 (57395703), P2 PUBCHEM .036 (57395702)** at ~17:09 UTC. P1+P2+P3 = .423 => closure needs P4 = .016 +-.003 (not ~0). Plan: use the last day-1 submission slot for whichever of P4/P5 commits first (prefer P4: closure), rest on day 2.

**Day 1 done 2026-10-19: CTRL 57392316 (.439), P2 57395702 (.036), P3 57395703 (.241), P1 57395725 (.146), P5 57404187 (pending; submitted 17:32 UTC).** P4 kernel exp021-p4-gen queued on Kaggle since 15:20; P6 pushed 17:33 as exp021-p6-lib-hi after ghost-kernel 409 repair (kernel-metadata id = title slug; P7 -> exp021-p7-lib-mid, P8 -> exp021-p8-core-adduct, not yet pushed; max 2 batch GPU sessions incl. queued ones). Day 2 (Oct 20 UTC): submit P4, P6, P7, P8 after verifying receipts.

19:25 UTC: P4 (exp021-p4-gen v1) and P6 (exp021-p6-lib-hi v1) committed + receipts verified, waiting for UTC midnight to submit (day-1 5/5 used). P7 (exp021-p7-lib-mid v1) queued, P8 (exp021-p8-core-adduct v1) pushed 19:24. 9 versions used (cap ~9). Submit order day 2: P4, P6, then P7, P8 once receipts verify. P5 hidden run pending (started 17:32).

**P5 TOP1 = .401 (57404187, 2026-10-19 ~22:37 UTC)**: R - P5 = .038 (< .06 rule). P1 .146 + P2 .036 + P3 .241 = .423 -> P4 must be .016 +-.003. Next: at UTC midnight submit P4, P6, P7, P8 (all four committed and receipts verified).

Day 2 (2026-10-20 00:01 UTC): submitted P4 57413274, P6 57413325, P7 57413341, P8 57413350 - all accepted. All 9 submissions (CTRL + P1..P8) in; waiting for scores (~5 h hidden runs, ~05:00 UTC). Then: collect_scores.py, hidden_profile.py (closure P1+P2+P3+P4 = .439 +-.003 first), render_profile_tables.py, write reports/HIDDEN_PROFILE.md, SHORT_REPORT.md, manifests/result.json, docs (FINAL_CANDIDATES, STATUS top, COMMUNITY_INSIGHTS dated entry), EXPERIMENTS.md index, commit.

**FINISHED 2026-10-20 (commit e568d1b on exp/021-hidden-profile-20261015):** scores CTRL .439, P1 .146, P2 .036, P3 .241, P4 .015 (closure .438 vs .439), P5 .401, P6 .023, P7 .122, P8 .435. Weak band (lib_max<.7) .294, other adducts .004. Decision table: weak band triggered, non-core triggered numerically (model-dependent), others not. Recommended next: EXP022 weak-library catalogue-answer (OTHER-class) ranking, build hidden-like instrument first; no more PubChem expansion (ceiling ~+.01). Reports: experiments/exp021/reports/{SHORT_REPORT,HIDDEN_PROFILE}.md; numbers: manifests/{result,hidden_profile,bench_v2_postdiction}.json. R stays the base. No jobs or pending submissions remain.
