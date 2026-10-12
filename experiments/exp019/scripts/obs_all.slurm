#!/bin/bash
#SBATCH --job-name=exp019-obs
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=08:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/logs/slurm-%x-%j.out
# EXP019 A2 + U2: observation-only forward-model stage for one model on the instrumented G1i run: first the superset of fused-list candidates, then (gl and
# mirror only, when a tail file is given) U2's deep PubChem tail. One GPU per model; the three models run as three jobs.
# usage: sbatch --job-name=exp019-obs-<model> obs_all.slurm <run_dir> <bench_dir> <model: ice|gl|mirror> <obs_dir> [tail_cands.json]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp019
run=${1:?run dir}; bench=${2:?bench dir}; model=${3:?model}; obsdir=${4:?obs dir}; tail=${5:-}
PYU=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
cd "$repo"
mkdir -p "$obsdir"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8 HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID model $model start $(date -u +%FT%TZ)"
if [ ! -s "$obsdir/g1i_${model}.json" ]; then
  $PYU experiments/exp019/scripts/obs_forward.py --run "$run" --bench "$bench" --model "$model" --out "$obsdir/g1i_${model}.json"
fi
echo "superset done $(date -u +%FT%TZ)"
if [ -n "$tail" ] && [ "$model" != "ice" ] && [ ! -s "$obsdir/g1i_${model}_tail.json" ]; then
  $PYU experiments/exp019/scripts/obs_forward.py --run "$run" --bench "$bench" --model "$model" --cands "$tail" --out "$obsdir/g1i_${model}_tail.json"
fi
echo "end $(date -u +%FT%TZ)"
