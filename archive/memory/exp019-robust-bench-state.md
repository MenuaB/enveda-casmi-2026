---
name: exp019-robust-bench-state
description: "Where EXP019 (stratified BENCH, G1 robustness audit, U1/U2 components) stands and where its artifacts live; read first when resuming"
metadata:
  node_type: memory
  type: project
  originSessionId: 8bf56e7e-edc9-46ff-b629-44935b800313
  modified: 2026-10-12T09:11:52.401Z
---

EXP019 runs in worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp019` (branch `exp/019-robust-bench-20261012`, from exp/018), data under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/`. Instructions: `experiments/exp019/{PLAN,START_AGENT,PREREG,BENCH_V1}.md`.

- BENCH v1 built 2026-10-12 and committed before any pipeline run: 1,135 molecules, LIB 83 / POOL 112 / PUBCHEM 881 / ABSENT 59 (halves T/C by scaffold).
  The plan's ">=150 per stratum" was impossible: licence-clean MoNA/GNPS/MassBank spectra of train structures are 99.6% duplicates of train spectra.
- The visible `test.parquet` is byte-identical to `train/enveda-180` spectra (a sample of train), so it says nothing about the hidden set's composition.
- Pre-registered rules (PREREG.md): asymmetric CI rule (harm = molecule-level CI upper<0; benefit = scaffold-cluster CI lower>0), half C read once per
  candidate and ledgered in `manifests/c_ledger.jsonl`; Mirror-clean population for any candidate touching the forward-model slot.
- Pipeline runs (H100, ~3h each): G1i (G1 + observation-only pre-dump hook) job 323787 -> `runs/bench_g1i`; P job 323788 -> `runs/bench_p`;
  deep PubChem list K=200 (CPU logits) job 323791 -> `runs/pc200`. Next: `replay/run_audit.py proof`, obs_forward.py (3 models), `lists`, `sanity`, `audit-T`.
- Replay tools: `experiments/exp019/replay/{fusion_replay19,bench_variants,obs_scores,run_audit,u2,evaluate_bench}.py`.

**Why:** the final ranking is on ~270 hidden molecules; public score (~130 molecules, SE ±.016) is only a guard (reject if < G1 - .02).
**How to apply:** do not read half C except through `evaluate_bench` (ledger); submit at most 2 acceptable candidates; if none acceptable keep G1 (.439).
Caps: ~25 H100-h, <=4 GPUs, 2 Kaggle versions/submissions, 1 implementation repair.

## Progress 2026-10-12 (afternoon)
- Runs done: G1i/P (replay exact on BENCH, 1,135/1,135), obs scores in `runs/../obs/`, A3 sanity passed (F1-P no harm), audit on T done, R = G1 minus library gate
  (lib_tau=inf) frozen; U1 fails on T; U2 rules frozen (v2 grid). Half C read ONCE for R and R+U2 (ledger in manifests/c_ledger.jsonl): R passes (PUBCHEM +.0042),
  R+U2 passes the clean-population rule but POOL all-molecules -.0299 (CI excludes 0). Decision: package R (robust); R+U2 listed as aggressive, probably not submitted.
- GPU used ~15.3 H100-h of ~25 (G1i 5.1, P 5.3, obs ice 1.6 + mirror ~2 + gl ~1.3). Remaining work: R notebook + visible rehearsal (fixture) + fast-path proof + Kaggle push/submit + docs.

## Status 2026-10-12 evening
- R (57114944, exp019-r v1) and R+U2 (57116194, exp019-ru2 v1) submitted on the fast path; both Kaggle versions and both submissions used. Public scores pending (guard >= .419).
- All docs written and committed (docs/FINAL_CANDIDATES.md, experiments/exp019/reports/SHORT_REPORT.md, manifests/result.json via replay/make_result.py --public '{"57114944": x, "57116194": y}', docs/STATUS.md top entry).
  Left: fill PUBLIC_* / GUARD_* / DECISION_PLACEHOLDER in SHORT_REPORT.md, rerun make_result.py with the scores, update STATUS, commit. GPU used 18.4 H100-h.
- Kaggle: `kaggle_ops.py submissions` (use /home/.../.uv-analogue/bin/python); `kernels_output` downloads a huge ice_site folder, fetch only exp017_receipt.json (kill after a few seconds).

## FINAL 2026-10-13
- EXP019 complete and committed. R (57114944) and R+U2 (57116194) both scored .439 = G1; guard (>= .419) passed. R adopted as the new base on BENCH evidence (public ties);
  R+U2 not adopted (POOL -.0299 on all molecules; hidden run ~2.4 h longer: R ~4.0 h vs R+U2 ~6.4 h). Kaggle versions/submissions for this experiment are exhausted (2/2).
- Next ideas (not done): ICEBERG-after-fusion probe (local PUBCHEM +.02 vs public evidence opposite); any info on library-confident share of the hidden set (R's untested risk).
