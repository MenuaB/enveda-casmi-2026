#!/bin/bash
#SBATCH --job-name=exp028-gpu
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/logs/slurm-%x-%j.out
# EXP028 GPU job in the FRIGID venv: sbatch --job-name=exp028-<name> [--time=HH:MM:SS --cpus-per-task=N --mem=M] gpu_job_frigid.slurm <script.py> [args...]
# research partition + explicit h100 only (never research8, never A6000). Count first: squeue -u mbedrosian -t RUNNING,PENDING -o "%j %b" (EXP027 + EXP028 <= 4; EXP028 <= 2).
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028
F=/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/FRIGID
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export PYTHONPATH="$repo:$repo/experiments/exp028:$repo/experiments/exp028/prep:$repo/experiments/exp028/gen:$F/src" LD_LIBRARY_PATH="$D/venv/extra_lib:${LD_LIBRARY_PATH:-}" HF_HOME="$D/hf_home" HF_HUB_CACHE="$D/hf_home/hub"
export OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ)"
"$D/venv/bin/python" "$@"
echo "end $(date -u +%FT%TZ)"
