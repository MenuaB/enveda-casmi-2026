#!/bin/bash
#SBATCH --job-name=exp016-fusion-mirror
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=160G
#SBATCH --time=10:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/fusion-mirror-%j.log
set -euo pipefail
export OMP_NUM_THREADS=8
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.1
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009/compat:/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps:/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016
PY=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
$PY /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/score_mirror.py \
  --pairs $EXP016_ART/fusion/candidates.parquet --obs $EXP016_ART/fusion/obs.parquet \
  --checkpoint $EXP016_ART/models/mirror/best.ckpt --out $EXP016_ART/fusion/mirror_scores.parquet \
  --batch 32 --workers 8

