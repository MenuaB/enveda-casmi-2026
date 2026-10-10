#!/bin/bash
#SBATCH --job-name=exp016-mirror-r1-iso
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=08:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/mirror-r1-iso-%j.log
set -euo pipefail
export OMP_NUM_THREADS=8
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.1
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009/compat:/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps:/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016
PY=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
D=$EXP016_ART/tmp/iso_v11
$PY /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/score_mirror.py \
  --pairs $D/pairs.parquet --obs $D/obs.parquet --checkpoint $EXP016_ART/models/mirror_retry1/best.ckpt \
  --out $D/mirror_retry1_scores.parquet --batch 32 --workers 8
GLACIER_SCORES=$D/mirror_retry1_scores.parquet GLACIER_RANKER=A_Mirror_retry1 \
  $PY /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/eval_glacier_output.py
