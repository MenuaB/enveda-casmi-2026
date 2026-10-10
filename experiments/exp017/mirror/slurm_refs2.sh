#!/bin/bash
#SBATCH --job-name=exp017-mirror-refs2
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=00:20:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/logs/mirror-refs2-%j.log
# extra harness references: OnlineMirror with batch composition aligned to the packaged runner; score_mirror.py re-run (determinism)
set -euo pipefail
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8
PY=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp017
$PY experiments/exp017/mirror/mirror_parity.py run --refs2
