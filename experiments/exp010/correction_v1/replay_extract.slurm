#!/usr/bin/env bash
#SBATCH --job-name=exp010-corr-replay
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=60:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/runs/replay-features-%A_%a.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/runs/replay-features-%A_%a.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export EXP010_PRIVATE_ROOT=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010:$ROOT/experiments/exp009:$ROOT/experiments/exp009/compat:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/sources/ms-pred/src"
exec "$ROOT/.uv-analogue/bin/python" experiments/exp010/scripts/extract_features.py --shard "${SLURM_ARRAY_TASK_ID:?submit as an array}" --cohorts development confirmation
