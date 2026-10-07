#!/bin/bash
#SBATCH --job-name=exp016-mirror
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:4
#SBATCH --cpus-per-task=32
#SBATCH --mem=256G
#SBATCH --time=12:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/mirror-%j.log
set -euo pipefail
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.1
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016:/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/sources/ms-pred/src:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps
PYROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin
$PYROOT/torchrun --standalone --nproc_per_node=4 \
  /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/train.py

