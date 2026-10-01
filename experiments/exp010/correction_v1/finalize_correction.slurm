#!/usr/bin/env bash
#SBATCH --job-name=exp010-corr-final
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:30:00
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010"
exec "$ROOT/.uv-analogue/bin/python" experiments/exp010/correction_v1/finalize_correction.py
