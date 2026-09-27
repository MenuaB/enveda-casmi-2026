#!/bin/bash
#SBATCH --job-name=exp009-b-negatives
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/runs/mine-negatives-%j.log

set -euo pipefail
export OMP_NUM_THREADS=8
export OPENBLAS_NUM_THREADS=8
export MKL_NUM_THREADS=8
export PYTHONPATH=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
.uv-analogue/bin/python experiments/exp009/scripts/mine_negatives.py
