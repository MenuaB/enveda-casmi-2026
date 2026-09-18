# Experiment 002 status

## Wrap-up handoff, 2026-09-18

- Original submission 56326260 is now COMPLETE, public score **0.265**; the
  pending statements below are the historical status at original handoff.
- The user authorized runtime/parity wrap-up and additional scientific
  submissions, then requested instructions for another agent instead of further
  execution in this task. See `docs/EXP002_WRAPUP_HANDOFF.md` for the full brief.
- Branch: `exp/002-wrapup-runtime-parity-20260918`. Protocol commit `9aa076d`;
  initial profiler scaffold commit `9328430`.
- Profiler job 271926 failed after 6 seconds on 8 CPUs, before any measurements:
  Markdown cell 16 was incorrectly included in generated Python. No wrap-up job
  remains running. No additional Kaggle run or submission was made.
- Next action: repair/compile the notebook-definition extraction, verify input
  paths and cache provenance, commit, then run
  `sbatch scripts/slurm_exp002_wrapup.sh --stage profile`.
- Extension caps: 4 local GPU-hours, 12 local job-hours, 4 Kaggle GPU-hours,
  10 GiB extra artifacts, and at most two additional scored submissions. Only
  the failed 6-second CPU allocation has been consumed so far.

## Original completion record

- Status: complete locally; one Kaggle Code Competition submission is pending scoring.
- Scope honoured: fixed existing P1 catalog; no P0/P1/P2 catalog study, no encoder fine-tuning, and no use of the RTX A6000. The frozen-encoder logits stages used H100 allocations; feature construction, model fitting and evaluations used CPU-only Slurm jobs.
- Split: 2,048 training, 256 development and 512 confirmation identities. Confirmation was opened only after the development selection was frozen.
- Model: a real 25-feature `HistGradientBoostingClassifier` hard-negative reranker, saved at `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/models/full_hard_negative.joblib` (SHA-256 `965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97`). It trained on 33,150 rows: 1,580 positives and 31,570 negatives from 790 identities / 1,580 query regimes.
- Development selected hard-negative. Confirmation passed every predefined integrity, R1, R2, paired-confidence and runtime gate. On confirmation R2 it achieved MRR@25 0.390111 versus 0.371140 raw fingerprint and 0.351652 author-derived; paired deltas were +0.018971 (95% lower 0.008687) and +0.038459 (lower 0.024712), respectively. Candidate-answer survival was 232/512.
- Deployment package: private Kaggle notebook `menoobedrosian/exp002-p1-frozen-trained-reranker`, version 7, completed. The 400-row output matched the sample ID order/schema, has 1--25 nonempty SMILES per row, zero `CCO` fallbacks, and SHA-256 `a79c96c8de74f4984dcf4a90e8c8925a2e077523a60b35fbe127a37a4b82bc71`. Its portable numerical HGB scorer was verified locally against the fitted sklearn model to maximum absolute probability error `1.0842021724855044e-19`.
- Submission: ID `56326260`, created 2026-09-18 09:10:24 UTC; status pending at last check. This is the only EXP002 scored submission. Do not submit another model while it is pending or after its score arrives.
- Verification: `91 passed, 10 subtests passed` with `.venv/bin/python -m pytest -q tests`.

See `reports/EXP002_REPORT.md` and `manifests/exp002/` for exact gate evidence and hashes.
