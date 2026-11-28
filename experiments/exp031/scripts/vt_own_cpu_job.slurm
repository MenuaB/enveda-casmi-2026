#!/bin/bash
#SBATCH --job-name=x31-vtown
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/logs/slurm-%x-%j.out
# EXP031 own virtual tier, CPU job in the .uv-analogue env (RDKit 2026.03.3, LightGBM 4.6.0):
#   sbatch [--job-name=x31-vtown-NAME --mem=M --time=T --array=..] vt_own_cpu_job.slurm <script.py> [args...]
# CPU only, 8 cores; numerical libraries are held to one thread (LightGBM gets its 8 threads from its own num_threads parameter);
# no bytecode is written anywhere (-B and PYTHONDONTWRITEBYTECODE).
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
cd "$repo"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python -B "$@"
