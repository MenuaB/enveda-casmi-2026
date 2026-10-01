#!/usr/bin/env bash
#SBATCH --job-name=exp010-finalize
#SBATCH --partition=research
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:15:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/finalize-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/finalize-%j.err
set -Eeuo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
exec "$ROOT/.uv-analogue/bin/python" experiments/exp010/scripts/finalize.py
