#!/bin/bash
#SBATCH --job-name=exp012-checks
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=160G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/logs/slurm-validation-%j.out
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
private=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
mkdir -p "$private/logs" "$private/runs"
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
/usr/bin/time -v .uv-analogue/bin/python experiments/exp012/scripts/run_local.py \
  --input-root "$private/inputs/smoke_stress" --output "$private/runs/smoke_stress"
/usr/bin/time -v .uv-analogue/bin/python experiments/exp012/scripts/run_local.py \
  --input-root "$private/inputs/smoke_stress_reordered" --output "$private/runs/smoke_stress_reordered"
.uv-analogue/bin/python experiments/exp012/scripts/compare_replay.py
