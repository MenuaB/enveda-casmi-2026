# Experiment 003 status

Status: **shared pipeline, fresh cohorts, and optimized exact-parity gate complete; sharded training features active**.

- Started: 2026-09-21 (Asia/Yerevan); predictive outcomes unopened.
- Branch: `exp/003-shared-inference-20260921` from handoff commit `b19a550`.
- Resource use: one H100 encoder pass (2m16s) plus a 16s dummy pass; 0 Kaggle GPU-hours.
- Preflight: no running user jobs; all five historical submissions complete;
  24 TiB Weka free; pinned encoder and A/H2/U2 model hashes verified.
- Repository: no remote is configured, so local commits are not remotely backed up.
- Preserved unrelated files: `slurm-271403.out`, `slurm-271452.out`.
- Verified inputs: release files, encoder, A/H2/U2, and the 710,435-identity
  deduplicated P1 candidate pool passed their integrity checks.
- Semantic audit: all ten adduct round trips passed. The EXP002 31/254 group
  mismatch is addressed by aligned per-view filtering and fixed-ion-state fusion.
- Frozen cohorts: original 2,048 EXP002 training identities; fresh 256 development
  and 512 confirmation identities after a 3,834-identity prior-exposure union.
  No source-metadata NP identities remained after exposure exclusion, so the
  preregistered broader source/instrument-stratified cohorts are primary.
- GPU encoder: completed on one H100 in 2m16s; 2,088/2,304 groups retained a
  usable shared encoder representation. Dummy encoder: 400/400 groups, 1.61s.
- Engineering parity: the optimized exact index preserved membership, all feature
  values, and full rank order for all 64 fixture queries (maximum feature error
  0). It measured 31 historical-versus-shared semantic changes and reduced the
  2,269.46-second reference path to 52.04 seconds (43.61x).
- A provenance-only shard-completion error was corrected in `715f1a7`; no failed
  shard is eligible for downstream use. Scheduler account/partition provenance is
  pinned in `c8afb5d`.
- Development outcome: all gates selected H2, the frozen hard-negative model.
  On the 256 untouched development identities, H2 reached R2 MRR@25 0.35130
  versus A 0.29729 and F 0.32312; confirmation was still sealed at selection.
- The training feature, U3-fit, development feature/evaluation, selection, and
  confirmation encoder stages completed cleanly. The initial eight runtime shards
  failed before work from a missing shard-count environment name; the repaired
  benchmark is being resubmitted before it can release confirmation features.
- Next command: `squeue -u "$USER" -o '%.18i %.8T %.10M %.30R'`.
