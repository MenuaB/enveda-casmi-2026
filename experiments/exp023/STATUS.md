# EXP023 status (kept current)

Worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp023`, branch `exp/023-class3-generation-20261021` (from `exp/022-deep-probes-20261020`). Data: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023/`.
Base: R (`exp019-r` v1, public .439). Kaggle quota at start: 5,419 of 21,600 s used, refresh 2026-10-24 00:00 UTC.

## 2026-10-22 (day 1 of the build)

- Plan and brief committed (fc10e3b); machinery committed (f9acbf4, unscored).
- **Part A built:** `stage/genlib.py` (formula arithmetic, edit set v1.0 = `casmi_harness/edits.py` verbatim + v1.1 additions, sanity filter, official-key novelty filter, reverse-edit seeds, forward expansion, GA operators,
  scorer), `stage/gen_stage.py` (standalone stage, fail open, V1-V5), `stage/mf_stage.py` (EXP020 file: formula hypotheses, runner call, FPNet logits). 8 unit tests pass
  (`PYTHONPATH=. <EXP015 venv python> experiments/exp023/tests/run_tests.py`): edit set equals harness v1.0, formula deltas of every edit (v1.0 and v1.1) on a 12-molecule panel, novelty filter definition and end-to-end
  identity test (universe / R-list / tautomer variants / duplicates / unparseable), scorer drops sparse parts without fill-ins.
- **Dev set facts (Part B):** C3-time has 228 of 350 molecules with usable host-adduct high-resolution spectra, C3-absent 344 of 350, BENCH ABSENT 59 (total 631). The C3 molecules come from `train.parquet` sources
  (GNPS, spectraverse, MassBank): the deployed FPNet / Mirror / engines have seen them (Mirror-seen: 101/228 and 115/344). Dev runs therefore hide each truth from engine 1 (simulated absence) and the
  novelty universe / seed rows exclude the truth, its key twins and (C3-time) every post-cutoff structure. BENCH ABSENT (59) is the only forward-model-clean set; weights are judged on it first.
- Running / queued: edit-prior job (COCONUT pairs), stage smoke on BENCH ABSENT (V1-V3), mini rehearsal of the dump notebook, then the two dev dump runs (R + engine-1 analogue capture).

## Next
1. dev dump runs -> run V1-V5 locally on the three dev sets -> fix weights (Part B) -> commit.
2. Visible-fixture run, fast-path proofs, datasets, push in pairs, submit V1-V5 (round 1).
