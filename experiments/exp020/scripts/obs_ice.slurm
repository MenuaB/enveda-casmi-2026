#!/bin/bash
#SBATCH --job-name=exp020-ice
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/logs/slurm-%x-%j.out
# EXP020: ICEBERG observation stage on explicit candidate lists (Mirror-first lists). usage: sbatch obs_ice.slurm <cands.json> <out.json> [budget_s]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp020
d19=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8 HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ)"
/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp019/scripts/obs_forward.py \
  --run $d19/runs/bench_g1i --bench $d19/bench_v1 --model ice --cands "${1:?cands json}" --out "${2:?out json}" --budget "${3:-14000}"
echo "end $(date -u +%FT%TZ)"
