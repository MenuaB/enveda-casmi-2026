#!/bin/bash
#SBATCH --job-name=exp019-sanity
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/logs/slurm-%x-%j.out
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp019
cd "$repo"
export PYTHONPATH="$repo" OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
PY=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
$PY experiments/exp019/replay/run_audit.py lists-f1
$PY experiments/exp019/replay/run_audit.py sanity
