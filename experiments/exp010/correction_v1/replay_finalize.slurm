#!/usr/bin/env bash
#SBATCH --job-name=exp010-corr-replay-final
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/runs/replay-final-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/runs/replay-final-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export EXP010_PRIVATE_ROOT=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1
export PYTHONPATH="$ROOT:$ROOT/experiments/exp010"
"$ROOT/.uv-analogue/bin/python" experiments/exp010/scripts/materialize_features.py
"$ROOT/.uv-analogue/bin/python" experiments/exp010/correction_v1/replay_checkpoint.py
