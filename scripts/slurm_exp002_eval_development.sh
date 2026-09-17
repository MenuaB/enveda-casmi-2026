#!/usr/bin/env bash
#SBATCH --job-name=exp002-eval-dev
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/eval-development-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/eval-development-%j.err
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8
mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs
exec .uv-analogue/bin/python -m casmi_exp002.run --stage evaluate_development --config configs/exp002.yaml
