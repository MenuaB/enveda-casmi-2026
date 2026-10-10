#!/bin/bash
#SBATCH --job-name=exp016-mirror-r1-c2
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=180G
#SBATCH --time=10:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/mirror-r1-c2-%j.log
set -euo pipefail
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.1
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016:/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/sources/ms-pred/src:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps
export MIRROR_CHECKPOINT=$EXP016_ART/models/mirror_retry1/best.ckpt
export MIRROR_RANKER=A_Mirror_retry1
export MIRROR_MANIFEST=arm_a_retry1.json
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python \
  /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/evaluate_c2.py
