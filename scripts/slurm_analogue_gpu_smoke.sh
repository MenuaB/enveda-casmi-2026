#!/usr/bin/env bash
#SBATCH --job-name=casmi-analog-smoke
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=00:30:00
#SBATCH --output=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/runs/slurm-%x-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/runs/slurm-%x-%j.err

set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
mkdir -p "$ROOT/runs"
cd "$ROOT"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-8}"
export OPENBLAS_NUM_THREADS="$OMP_NUM_THREADS"
export MKL_NUM_THREADS="$OMP_NUM_THREADS"
"$ROOT/.uv-analogue/bin/python" scripts/analogue_gpu_smoke.py \
  --root "$ROOT" \
  --output "$ROOT/runs/analogue-gpu-smoke-${SLURM_JOB_ID}.json"
