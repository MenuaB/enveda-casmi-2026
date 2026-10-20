#!/bin/bash
#SBATCH --job-name=exp022-run
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
#SBATCH --time=12:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_022/logs/slurm-%x-%j.out
# EXP022 local full-path run of a packaged notebook with whole-tree RAM sampling: sbatch --job-name=exp022-<tag> run_gpu.slurm <input-root> <notebook> <output-dir>
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp022
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ) commit $(git rev-parse HEAD)"
/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp022/scripts/run_local.py --input-root "${1:?input root}" --notebook "${2:?notebook}" --output "${3:?output dir}" --force-full
echo "end $(date -u +%FT%TZ)"
