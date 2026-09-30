#!/usr/bin/env bash
#SBATCH --job-name=exp010-profile-parent
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/profile-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/profile-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010:$ROOT/experiments/exp009:$ROOT/experiments/exp009/compat:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/sources/ms-pred/src"
exec .uv-analogue/bin/python experiments/exp010/scripts/profile_parent.py \
  --test /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/profile/test.parquet \
  --sample /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/profile/sample_submission.csv \
  --output /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/profile-${SLURM_JOB_ID}
