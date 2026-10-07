#!/bin/bash
#SBATCH --job-name=exp016-fusion-judge
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=180G
#SBATCH --time=08:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/fusion-judge-%j.log
set -euo pipefail
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016:/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/DreaMS
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.1
export WANDB_MODE=disabled
$EXP016_ART/venv/bin/python /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/fusion/score_judge.py

