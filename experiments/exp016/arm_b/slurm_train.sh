#!/bin/bash
#SBATCH --job-name=exp016-judge
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:4
#SBATCH --cpus-per-task=32
#SBATCH --mem=256G
#SBATCH --time=12:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/judge-%j.log
set -euo pipefail
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016:/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/DreaMS
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.1
export WANDB_MODE=disabled
export JUDGE_EPOCHS=5
$EXP016_ART/venv/bin/python -m torch.distributed.run --standalone --nproc_per_node=4 \
  /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_b/train.py
