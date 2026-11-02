#!/bin/bash
#SBATCH --job-name=exp028-cpu
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/logs/slurm-%x-%j.out
# EXP028 CPU job (harness venv, RDKit 2026.03.3): sbatch [--job-name=NAME --cpus-per-task=N --mem=M --time=T] cpu_job.slurm <script.py> [args...]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export PYTHONPATH="$repo:$repo/experiments/exp028" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 EXP028_WORKERS=$n
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python "$@"
