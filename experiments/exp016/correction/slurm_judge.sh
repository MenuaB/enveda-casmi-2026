#!/bin/bash
#SBATCH --job-name=exp016-corr-judge
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=180G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/corr-judge-%j.log
set -euo pipefail
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 WANDB_MODE=disabled
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016:/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/DreaMS
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.2
export JUDGE_MANIFEST=arm_b_corrected.json JUDGE_TAG=exp016_correction_v12
$EXP016_ART/venv/bin/python experiments/exp016/arm_b/evaluate.py
