#!/usr/bin/env bash
#SBATCH --job-name=exp010-corr-deploy
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/fresh/runs/deploy-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/fresh/runs/deploy-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export EXP010_STATE_ROOT="$ROOT/experiments/exp010/correction_v1"
export EXP010_PRIVATE_ROOT=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/fresh
export EXP010_KERNEL=menoobedrosian/exp010-c-correction-v1
export EXP010_MODEL_DATASET=menoobedrosian/exp010-c-ranker-correction-v1
export EXP010_SUBMISSION_MESSAGE='EXP010 C correction v1; fixed ordering and reference semantics'
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010"
PYTHON_EXEC="$ROOT/.uv-analogue/bin/python"
"$PYTHON_EXEC" experiments/exp010/scripts/build_deployment.py
"$PYTHON_EXEC" experiments/exp010/scripts/monitor_deployment.py --push
