#!/usr/bin/env bash
#SBATCH --job-name=casmi-exp003
#SBATCH --account=research
#SBATCH --partition=research_cpu
#SBATCH --qos=researcher
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003/logs/%x-%j.out
set -euo pipefail

ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
STAGE=${1:?stage required}
cd "$ROOT"
mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003/logs
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
.uv-analogue/bin/python -m casmi_exp003.run --stage "$STAGE" --config configs/exp003.yaml
