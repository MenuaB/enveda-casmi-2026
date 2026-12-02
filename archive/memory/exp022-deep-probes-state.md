---
name: exp022-deep-probes-state
description: "EXP022 FINISHED 2026-10-21: deep probes D1 .001 D2 .000 D3 .000 D4 .002 D5 .000; no rule fires -> EXP023 = new candidates (gated); R unchanged"
metadata:
  node_type: memory
  type: project
  originSessionId: 7f459dff-8214-4abd-b140-bf085a799408
  modified: 2026-10-20T14:59:33.157Z
---

EXP022 runs in worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp022` (branch `exp/022-deep-probes-20261020`, from exp/021). Data `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_022/` (runs/obs_{mini,visible,bench}, package/probes_final, ledger.jsonl, kaggle_outputs).
Module `experiments/exp022/exp022_deep.py`; builder `scripts/build_deep.py` (cells 0,5,9,16 + appended 25); tests 11 pass (`PYTHONPATH=. EXP015 venv experiments/exp022/tests/run_tests.py`).

Status 2026-10-20 15:00 UTC:
- Part A: mini 48 byte-identical at every stage; visible NOT byte-identical (R itself drifts run-to-run: engine-1 GPU near-ties at top-60 cut; EXP019 vs EXP021 R runs differ 2 rows), touched stages identical. Cell 25 = 83 s visible, 796 s BENCH; +107/+567 MB.
- Part B (commit 01e9f11): on BENCH R lists every LIB/POOL truth -> CAT/GEN deep credit = 0 on BENCH; D4 .0061; hidden expectation D1=D2=D3=D5=0, D4~.001; conversion c .153-.354 (model-based) for CAT/GEN, .197-.230 for PC.
- Part C: kernels exp022-d1-cat-a, -d2-cat-b, -d3-gen, -d4-pc, -d5-cat-a-weak v1 committed fast path, receipts ok (`scripts/receipt_only.py`). Quota 5,419/21,600 s, refresh Oct 24.
- SUBMITTED 2026-10-21 00:03 UTC: D1 57457219, D2 57457235, D3 57457252, D4 57457269, D5 57457278. NEXT: when scored (~05:00 UTC) collect_scores.py -> deep_profile.py -> reports + docs + commit.
- GPU used 7.6 H100-h of ~8. Kaggle push of full output download is slow (ice_site): use receipt_only.py.

**FINISHED 2026-10-21 (commit 21a2535):** scores D1 .001, D2 .000, D3 .000, D4 .002, D5 .000 -> rule NONE -> EXP023 = new candidates (class 3 / de novo / new sources) with gate in experiments/exp022/reports/DEEP_PROFILE.md §4 (absent-answer instrument >=150, generator top-10 recall >=10%, label-free "R is wrong" detector, gain >= +.01 with displacement <= .005). Docs updated. No jobs pending.
