#!/usr/bin/env bash
#SBATCH --job-name=exp010-confirm
#SBATCH --partition=research
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/confirm-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/confirm-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010:$ROOT/.uv-exp010/lib/python3.13/site-packages:$ROOT/.venv/lib/python3.13/site-packages"
exec /opt/conda/bin/python experiments/exp010/scripts/evaluate_confirmation.py
