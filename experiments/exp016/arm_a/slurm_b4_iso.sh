#!/bin/bash
#SBATCH --job-name=exp016-b4-iso
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/b4-iso-%j.log
set -euo pipefail
export OMP_NUM_THREADS=8
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.1
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009/compat:/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps:/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016
PY=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
D=$EXP016_ART/tmp/iso_v11
$PY /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/prepare_iso_pairs.py
$PY /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp015/scripts/b4_glacier_score.py \
  --pairs $D/pairs.parquet --obs $D/obs.parquet --out $D/b4_scores.parquet --batch 32 --workers 8
GLACIER_SCORES=$D/b4_scores.parquet GLACIER_RANKER=B4_glacier_msg \
  $PY /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/eval_glacier_output.py

