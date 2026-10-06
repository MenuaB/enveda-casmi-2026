#!/bin/bash
#SBATCH --job-name=exp014-full
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/logs/slurm-full-%j.out
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
private=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014
run_name=${EXP014_RUN_NAME:?set EXP014_RUN_NAME}
notebook=${EXP014_NOTEBOOK:-$private/deployment/a-train/exp014_probe.ipynb}
cd "$repo"
mkdir -p "$private/logs" "$private/runs"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
/usr/bin/time -v /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python \
  experiments/exp014/scripts/run_local.py \
  --input-root "$private/inputs/full" --notebook "$notebook" \
  --output "$private/runs/$run_name" --force-full
