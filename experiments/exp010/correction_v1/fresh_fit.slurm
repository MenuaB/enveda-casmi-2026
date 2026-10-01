#!/usr/bin/env bash
#SBATCH --job-name=exp010-corr-fit
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/fresh/runs/fit-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/fresh/runs/fit-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export EXP010_STATE_ROOT="$ROOT/experiments/exp010/correction_v1"
export EXP010_PRIVATE_ROOT=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/fresh
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010"
PYTHON_EXEC="$ROOT/.uv-analogue/bin/python"
"$PYTHON_EXEC" experiments/exp010/scripts/materialize_features.py
"$PYTHON_EXEC" experiments/exp010/scripts/run.py --stage features
"$PYTHON_EXEC" experiments/exp010/scripts/run.py --stage fit
"$PYTHON_EXEC" experiments/exp010/scripts/evaluate_confirmation.py
"$PYTHON_EXEC" experiments/exp010/scripts/assess_evaluation.py
