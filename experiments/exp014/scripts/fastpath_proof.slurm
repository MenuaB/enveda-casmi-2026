#!/bin/bash
#SBATCH --job-name=exp017-fastpath-proof
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/logs/slurm-fastpath-proof-%j.out
# Prove the visible-fixture guard on the real packaged notebook under simulated Kaggle layouts.
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
d17=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017
nb=${1:?notebook path}
tag=${2:?run tag}
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
run=experiments/exp014/scripts/run_local.py
full=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/inputs/full
$py $run --input-root $full --notebook "$nb" --output $d17/proof/${tag}_fixture_fast
$py $run --input-root $d17/proof/inputs/reencoded --notebook "$nb" --output $d17/proof/${tag}_reencoded_fast
$py $run --input-root $d17/proof/inputs/altered --notebook "$nb" --output $d17/proof/${tag}_altered_full \
  --stop-when-exists eng/eng_runner.py --max-seconds 1500
$py $run --input-root $full --notebook "$nb" --output $d17/proof/${tag}_rerun_env_full \
  --rerun-env-only --stop-when-exists eng/eng_runner.py --max-seconds 1500
