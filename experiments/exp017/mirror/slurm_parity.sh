#!/bin/bash
#SBATCH --job-name=exp017-mirror-parity
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=00:45:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/logs/mirror-parity-%j.log
# usage: sbatch slurm_parity.sh [--only cfg1,cfg2] ; one H100, <= 8 CPU workers, capped numerical threads
set -euo pipefail
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8
PY=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp017
nvidia-smi --query-gpu=name,memory.total --format=csv || true
$PY experiments/exp017/mirror/mirror_parity.py run "$@"
