#!/bin/bash
#SBATCH --job-name=exp025-replay
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=24
#SBATCH --mem=96G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/logs/slurm-%x-%j.out
# usage: sbatch replay_cpu.slurm VARIANTS.json OUT_DIR [extra replay_overlay.py args]
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
run=${1:?variants json}; out=${2:?out dir}; shift 2
/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp025/scripts/noh_replay.py "$out" --variants "$run" --workers 24 "$@"
