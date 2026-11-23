#!/bin/bash
#SBATCH --job-name=x31-kit16
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:30:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer/logs/slurm-%x-%j.out
# EXP031 scorer: the public kit's refit stage, verbatim, on ONE H100 (partition research, H100 requested explicitly; never research8), runs one after another.
# About 5 minutes per run (the public run: 17 s per 500 steps on a T4). A run that is DONE is skipped. A node whose GPU cannot be initialised ends the job
# with code 3 before any run starts (gpu01 / gpu02 on 2026-11-18): resubmit with --exclude=<node>.
#   sbatch [--exclude=NODES] [--export=ALL,CACHE=ext1] kit_refit.slurm <run>:<seed>[:<epochs>] [...]        CACHE: full (train.parquet only, the default) or a wider cache
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n OPENBLAS_NUM_THREADS=$n NUMEXPR_NUM_THREADS=$n
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID cache ${CACHE:-full} runs $* code $(git rev-parse --short HEAD) start $(date -u +%FT%TZ)"
if ! $py -c "import torch; assert torch.cuda.is_available(); torch.zeros(8, device='cuda').sum().item(); print('cuda ok', torch.cuda.get_device_name(0))"; then
  echo "CUDA_FAIL node $(hostname -s) job $SLURM_JOB_ID $(date -u +%FT%TZ)"; nvidia-smi || true
  exit 3
fi
for rs in "$@"; do
  run=${rs%%:*}; rest=${rs#*:}; seed=${rest%%:*}; epochs=16
  if [ "$rest" != "$seed" ]; then epochs=${rest##*:}; fi      # <run>:<seed>[:<epochs>], 16 by default (52 = the long model's recipe, about 11 minutes)
  if [ -f "$D/runs/$run/DONE" ]; then echo "SKIP $run (DONE)"; continue; fi
  $py experiments/exp031/scorer/kit_refit.py --run "$run" --seed "$seed" --epochs "$epochs" --cache "${CACHE:-full}"
  echo "RUN_DONE $run $(date -u +%FT%TZ)"
done
echo "ALL_DONE $(date -u +%FT%TZ)"
