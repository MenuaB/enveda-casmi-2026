#!/bin/bash
#SBATCH --job-name=exp027-mt
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=24:30:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/logs/slurm-%x-%j.out
# EXP027 matcher training. usage: sbatch [--gres=gpu:h100:2] [--job-name=exp027-mt-<run>] train_gpu.slurm <train.py args...>
# NPROC follows the allocation (1 or 2 H100s). Resumable: rerunning with the same --out resumes from last.pt.
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027
cd "$repo"
n=${SLURM_GPUS_ON_NODE:-1}
export PYTHONPATH="$repo${EXTRA_PYTHONPATH:+:$EXTRA_PYTHONPATH}" OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID gpus $n start $(date -u +%FT%TZ)"
${MATCHER_PY:-/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python} -m torch.distributed.run --standalone --nproc_per_node=$n \
  experiments/exp027/matcher/train.py "$@"
echo "end $(date -u +%FT%TZ)"
