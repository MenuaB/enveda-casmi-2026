#!/bin/bash
#SBATCH --job-name=exp029-cpu
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/logs/slurm-%x-%j.out
# EXP029 CPU job (harness venv, RDKit 2026.03.3): sbatch [--job-name=NAME --cpus-per-task=N --mem=M --time=T] cpu_job.slurm <script.py> [args...]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp029
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export PYTHONPATH="$repo:$repo/experiments/exp029/scripts" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 EXP029_WORKERS=$n
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python "$@"
