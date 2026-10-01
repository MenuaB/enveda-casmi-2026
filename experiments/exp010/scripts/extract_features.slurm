#!/usr/bin/env bash
#SBATCH --job-name=exp010-features
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=60:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/features-%A_%a.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/features-%A_%a.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010:$ROOT/experiments/exp009:$ROOT/experiments/exp009/compat:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/sources/ms-pred/src"
ARGS=(--shard "${SLURM_ARRAY_TASK_ID:?submit as an array}")
if [[ -n "${LIMIT_IDENTITIES:-}" ]]; then ARGS+=(--limit-identities "$LIMIT_IDENTITIES"); fi
if [[ -n "${COHORTS:-}" ]]; then read -r -a COHORT_ARGS <<< "$COHORTS"; ARGS+=(--cohorts "${COHORT_ARGS[@]}"); fi
exec .uv-analogue/bin/python experiments/exp010/scripts/extract_features.py "${ARGS[@]}"
