#!/bin/bash
#SBATCH --job-name=exp017-rehearse
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/logs/slurm-rehearse-%j.out
# One full local H100 rehearsal of an EXP017 arm notebook (hidden-mode: full path forced).
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp017
d17=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017
run_name=${1:?run name}
notebook=${2:?notebook path}
input_root=${3:?input root}
cd "$repo"
mkdir -p "$d17/logs" "$d17/runs"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
/usr/bin/time -v /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python \
  experiments/exp017/scripts/run_local_f.py \
  --input-root "$input_root" --notebook "$notebook" --output "$d17/runs/$run_name" --force-full
