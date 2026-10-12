#!/bin/bash
#SBATCH --job-name=exp019-obs
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/logs/slurm-%x-%j.out
# EXP019 A2: observation-only forward-model stage on a finished instrumented run.
# usage: sbatch --job-name=exp019-obs-<model> obs_forward.slurm <run_dir> <bench_dir> <model: ice|gl|mirror> <out.json> [extra obs_forward.py args]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp019
run=${1:?run dir}; bench=${2:?bench dir}; model=${3:?model}; out=${4:?out json}
shift 4
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8 HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID model $model start $(date -u +%FT%TZ)"
/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp019/scripts/obs_forward.py \
  --run "$run" --bench "$bench" --model "$model" --out "$out" "$@"
echo "end $(date -u +%FT%TZ)"
