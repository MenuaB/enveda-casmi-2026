#!/usr/bin/env bash
#SBATCH --job-name=casmi-analogue-bridge
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/runs/slurm-%x-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/runs/slurm-%x-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-8}"
export OPENBLAS_NUM_THREADS="$OMP_NUM_THREADS"
export MKL_NUM_THREADS="$OMP_NUM_THREADS"
exec "$ROOT/.uv-analogue/bin/python" -m casmi_exp001.run --stage analogue --cohort bridge --config configs/exp001.yaml --workers 8
