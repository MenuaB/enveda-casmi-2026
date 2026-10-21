#!/bin/bash
#SBATCH --job-name=exp023-cpu
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023/logs/slurm-%x-%j.out
# Generic EXP022 CPU job: sbatch cpu_job.slurm <script.py> [args...]  (EXP015 venv, RDKit 2026.03.3, worktree on PYTHONPATH)
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp023
cd "$repo"
export PYTHONPATH="$repo" OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python "$@"
