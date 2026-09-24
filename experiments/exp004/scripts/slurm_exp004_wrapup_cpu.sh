#!/usr/bin/env bash
#SBATCH --job-name=casmi-exp004-wrapup-cpu
#SBATCH --account=research
#SBATCH --partition=research_cpu
#SBATCH --qos=researcher
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/logs/%x-%j.out
set -euo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"; mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/logs
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
PYTHONPATH="$ROOT/experiments/exp004:$ROOT" .uv-analogue/bin/python -m casmi_exp004.wrapup --stage cpu --config experiments/exp004/configs/exp004.yaml --wrapup-config experiments/exp004/configs/wrapup.yaml
