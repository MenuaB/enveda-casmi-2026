#!/bin/bash
#SBATCH --job-name=exp019-run
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
#SBATCH --time=14:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/logs/slurm-%x-%j.out
# One full local H100 pipeline run of a notebook on a BENCH input root (full path forced).
# usage: sbatch --job-name=exp019-<name> run_bench.slurm <run_name> <notebook.ipynb> <input_root>
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp019
d19=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019
run_name=${1:?run name}
notebook=${2:?notebook path}
input_root=${3:?input root}
cd "$repo"
mkdir -p "$d19/runs"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ)"
/usr/bin/time -v /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python \
  experiments/exp017/scripts/run_local_f.py \
  --input-root "$input_root" --notebook "$notebook" --output "$d19/runs/$run_name" --force-full
echo "end $(date -u +%FT%TZ)"
