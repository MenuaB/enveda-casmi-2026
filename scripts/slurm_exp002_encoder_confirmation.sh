#!/usr/bin/env bash
# Confirmation may only run after selection; this script requests an H100, never an A6000.
#SBATCH --job-name=exp002-encoder-confirm
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/encoder-confirmation-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/encoder-confirmation-%j.err
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8
mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs
exec .uv-analogue/bin/python -m casmi_exp002.run --stage encoder_logits_confirmation --config configs/exp002.yaml
