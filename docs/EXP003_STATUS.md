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
- GPU encoder: completed on one H100 in 2m16s; 2,088/2,304 groups retained a
  usable shared encoder representation. Dummy encoder: 400/400 groups, 1.61s.
- Engineering parity: exact membership/features/full ranks on all 64 fixture
  queries. It measured 31 historical-versus-shared semantic changes. The first
  mass-index implementation was slower (0.88x), preserved as negative evidence;
  an integer-coded exact optimization is pending the same parity rerun.
- Current stage: exact retrieval optimization/parity rerun, then sharded features.
- Active job: `277174` (optimized 64-query parity). On success, dependency chain
  `277175` builds train feature shards serially; `277178`/`277180` merge and fit
  U3; `277187`--`277194` build/evaluate development and freeze selection. The
  400-group runtime benchmark was converted to resumable, serial shards to keep
  each exact slow-plus-indexed comparison below the 4-hour walltime cap.
- No confirmation job is scheduled yet.
- Next command: `sacct -j 277174,277175,277176,277177 --format=JobID,State,Elapsed,MaxRSS,ExitCode`.
