#!/bin/bash
#SBATCH --job-name=exp028-cpui
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/logs/slurm-%x-%j.out
# EXP028 CPU job in the FRIGID venv (torch, safe-mol, mist, dlm; RDKit 2026.03.3): sbatch [--job-name=... --array=...] cpu_job_frigid.slurm <script.py> [args...]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028
F=/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/FRIGID
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export PYTHONPATH="$repo:$repo/experiments/exp028:$repo/experiments/exp028/prep:$F/src" LD_LIBRARY_PATH="$D/venv/extra_lib:${LD_LIBRARY_PATH:-}" HF_HOME="$D/hf_home" HF_HUB_CACHE="$D/hf_home/hub"
export OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n OPENBLAS_NUM_THREADS=$n NUMEXPR_NUM_THREADS=$n CUDA_VISIBLE_DEVICES= EXP028_WORKERS=$n TOKENIZERS_PARALLELISM=false
"$D/venv/bin/python" "$@"
