#!/usr/bin/env bash
#SBATCH --job-name=exp010-deploy
#SBATCH --partition=research
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=07:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/deploy-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/deploy-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010:$ROOT/.venv/lib/python3.13/site-packages"
/opt/conda/bin/python experiments/exp010/scripts/build_deployment.py
/opt/conda/bin/python experiments/exp010/scripts/monitor_deployment.py --push
