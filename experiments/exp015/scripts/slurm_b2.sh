#!/usr/bin/env bash
#SBATCH --job-name=exp015-b2
#SBATCH --partition=research
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/logs/b2-%j.out
set -euo pipefail
export OMP_NUM_THREADS=4
A=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp015
$A/venv/bin/python -c "import torch" 2>/dev/null || $A/venv/bin/uv pip install -q torch 2>/dev/null || true
exec $A/venv/bin/python experiments/exp015/scripts/train_b2.py "$@"
