#!/bin/bash
#SBATCH --job-name=exp020-cpu
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/logs/slurm-%x-%j.out
# EXP020 CPU job: sbatch [--mem=..] [--cpus-per-task=..] cpu_job.slurm <script.py> [args...]  (EXP015 venv, RDKit 2026.03.3, worktree on PYTHONPATH)
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp020
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export PYTHONPATH="$repo" OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n OPENBLAS_NUM_THREADS=$n NUMEXPR_NUM_THREADS=$n
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ)"
${EXP020_PY:-/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python} "$@"
echo "end $(date -u +%FT%TZ)"
