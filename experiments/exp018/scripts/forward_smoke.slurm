#!/bin/bash
#SBATCH --job-name=exp018-smoke
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018/logs/slurm-%x-%j.out
set -euo pipefail
d18=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8
/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python \
  /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp018/experiments/exp018/scripts/forward_smoke.py \
  --test $d18/shadow_v1/test.parquet --out $d18/proof/forward_smoke
