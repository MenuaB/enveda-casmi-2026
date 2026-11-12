#!/bin/bash
#SBATCH --job-name=exp027-eval
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=03:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/logs/slurm-%x-%j.out
# EXP027 proxy evaluation of a trained matcher (G-R / G-X); EVAL_SCRIPT=scorer_parity.py runs the inference-path validity check instead (DECISIONS 26). M-B checkpoints need the DreaMS venv:
#   MATCHER_PY=<EXP016 venv python> EXTRA_PYTHONPATH=<DreaMS code> sbatch --export=ALL,MATCHER_PY,EXTRA_PYTHONPATH --job-name=exp027-eval-<name> eval_gpu.slurm --ckpt ... --proxy ... --run ... --catsets ... --out ... [--device cuda]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027
cd "$repo"
export PYTHONPATH="$repo${EXTRA_PYTHONPATH:+:$EXTRA_PYTHONPATH}" OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ)"
${MATCHER_PY:-/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python} experiments/exp027/matcher/${EVAL_SCRIPT:-eval_proxy.py} "$@"
echo "end $(date -u +%FT%TZ)"
