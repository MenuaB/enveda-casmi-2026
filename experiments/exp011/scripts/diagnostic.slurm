#!/bin/bash
#SBATCH --job-name=exp011-diagnostic
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_011/runs/diagnostic-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_011/runs/diagnostic-%j.err
set -euo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
PRIVATE=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_011
mkdir -p "$PRIVATE/runs"
export PYTHONPATH="$PRIVATE/deps/python:$PRIVATE/deps/mist/src:$ROOT/experiments/exp011"
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8
cd "$ROOT"
exec .uv-analogue/bin/python experiments/exp011/scripts/run_diagnostics.py --mode diagnostic --device cuda:0
