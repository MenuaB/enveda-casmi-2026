#!/usr/bin/env bash
#SBATCH --job-name=casmi-exp004-wrapup-np
#SBATCH --account=research
#SBATCH --partition=research
#SBATCH --qos=researcher
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=01:30:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/logs/%x-%j.out
set -euo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"; mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/logs
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
PYTHONPATH="$ROOT/experiments/exp004:$ROOT" .uv-analogue/bin/python -m casmi_exp004.wrapup --stage np --config experiments/exp004/configs/exp004.yaml --wrapup-config experiments/exp004/configs/wrapup.yaml
