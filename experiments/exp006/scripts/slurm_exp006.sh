#!/usr/bin/env bash
#SBATCH --job-name=casmi-exp006
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_006/logs/%x-%j.out
set -euo pipefail
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_006/logs
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
exec experiments/exp006/scripts/run_exp006.sh --stage "${EXP006_STAGE:?set EXP006_STAGE}"

