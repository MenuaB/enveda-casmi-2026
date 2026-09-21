# Experiment 003 status

Status: **shared pipeline and fresh cohorts frozen; engineering parity active**.

- Started: 2026-09-21 (Asia/Yerevan); predictive outcomes unopened.
- Branch: `exp/003-shared-inference-20260921` from handoff commit `b19a550`.
- Resource use: 0 local GPU-hours; 0 Kaggle GPU-hours; no EXP003 Slurm jobs yet.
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
- Current stage: shared feature implementation complete; GPU encoder execution next.
- Next command: `sbatch scripts/slurm_exp003.sh encoder_training_development`.
