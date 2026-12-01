#!/bin/bash
#SBATCH --job-name=x31-gpu
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=00:40:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/logs/slurm-%x-%j.out
# EXP031 GPU job: sbatch --job-name=x31-<name> [--time=HH:MM:SS] gpu_job.slurm <script.py> [args...]  (notebook python 3.12 with torch; research + one H100 only, never research8)
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export PYTHONPATH="$repo" OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n OPENBLAS_NUM_THREADS=$n NUMEXPR_NUM_THREADS=$n PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ)"
$py -c "import torch; assert torch.cuda.is_available(), 'CUDA not usable on this node'; print('cuda ok', torch.cuda.get_device_name(0))"
$py "$@"
echo "end $(date -u +%FT%TZ)"
