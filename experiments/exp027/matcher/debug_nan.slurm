#!/bin/bash
#SBATCH --job-name=exp027-dbgnan
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/logs/slurm-%x-%j.out
# EXP027: replay dumped non-finite batches. usage: sbatch --partition=research_cpu --cpus-per-task=16 --mem=64G --time=01:00:00 debug_nan.slurm RUN [args]
#        GPU: sbatch --partition=research --gres=gpu:h100:1 --cpus-per-task=8 --mem=64G --time=00:30:00 debug_nan.slurm RUN --device cuda
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027
cd "$repo"
export PYTHONPATH="$repo${EXTRA_PYTHONPATH:+:$EXTRA_PYTHONPATH}" OMP_NUM_THREADS=8
${MATCHER_PY:-/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python} experiments/exp027/matcher/debug_nan.py "$@"
