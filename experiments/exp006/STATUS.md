# EXP006 status

2026-09-25 15:24 +04: **64-identity profile passed; full local comparison ready**.

- Branch: `exp/006-baseline-audit-plan-20260925`.
- Objective: explain and reproduce historical EXP001 .296 versus shared A .278.
- The original checkpoint dataset is immutable version 1 and contains only
  `fp_model_s2.pt` (SHA-256 `d193f7...5147`); versions 2/3 do not exist. The
  historical glob therefore loaded one checkpoint. The ensemble explanation is
  excluded before local outcomes.
- The v2 notebook/source, rank-training archive and score receipt are recovered.
  Its fitted ranker bytes and original v2 CSV/predictions are not: the notebook
  fit used default automatic early stopping with no random seed and emitted no
  model, while Kaggle's CLI silently ignores `/version` for output downloads.
  The downloaded EXP001 output was identified as latest v5 and is quarantined
  as a negative control, not mislabelled v2.
- `baselines.json`, the implementation-difference table, three one-component
  restoration arms, code and focused tests are frozen before predictive reads.
  Four focused tests pass. EXP004 confirmation remains sealed.
- EXP004's confirmation stays sealed. No fresh cohort is planned.
- Resource use so far: 0 local H100-hours, 0 scheduled job-wall-hours, 0 Kaggle
  GPU-hours, 0 scored submissions; small metadata/output retrieval only.
- Runner stages are implemented. Replay is provisionally gated out because L
  lacks independent ranker/output parity; local controlled adapters still run.
- Slurm profile job 288637 completed in 00:12:33 on one H100 (runner wall
  749.33 s, peak RSS 9.56 GiB). It covered 32 broad + 32 NP identities, both
  regimes, all-view controls/restorations and one three-view draw. All expected
  artifacts and zero-credit rows were produced. Preliminary values are profile
  diagnostics only; full-cohort results will be primary.
- Planning validation passed: config bounds, local document links, historical
  full-v2 notebook hash against its recorded evidence, and whitespace checks.
  No runtime code changed, so no predictive jobs or pytest run was needed here.
- Next action: `sbatch --export=ALL,EXP006_STAGE=local
  experiments/exp006/scripts/slurm_exp006.sh`, with the EXP006 watcher attached.
- No jobs are running. Public matched replay is blocked unless independent L
  parity evidence is recovered; a one-arm S submission is prohibited.
- Latest planning commit: `git log -1 --format='%h %s' -- experiments/exp006`.
- No Git remote backup configured; local commits only.
