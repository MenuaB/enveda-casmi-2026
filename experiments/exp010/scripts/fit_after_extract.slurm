#!/usr/bin/env bash
#SBATCH --job-name=exp010-fit
#SBATCH --partition=research
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/fit-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/fit-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010:$ROOT/.uv-exp010/lib/python3.13/site-packages:$ROOT/.venv/lib/python3.13/site-packages"
PYTHON_EXEC=/opt/conda/bin/python
"$PYTHON_EXEC" experiments/exp010/scripts/materialize_features.py
"$PYTHON_EXEC" experiments/exp010/scripts/run.py --stage features
"$PYTHON_EXEC" experiments/exp010/scripts/run.py --stage fit
