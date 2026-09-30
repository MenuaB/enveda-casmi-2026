#!/usr/bin/env bash
#SBATCH --job-name=exp010-assess
#SBATCH --partition=research
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/assess-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/assess-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010:$ROOT/.venv/lib/python3.13/site-packages"
exec /opt/conda/bin/python experiments/exp010/scripts/assess_evaluation.py
