#!/bin/bash
#SBATCH --job-name=exp017-f3-replay
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=00:40:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/logs/slurm-f3-replay-%j.out
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp017
d17=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp017/scripts/f3_stage_replay.py \
  --notebook "${1:?notebook}" --inputs "$d17/inputs/f3_bootstrap" \
  --ice-in $d17/runs/f1_bootstrap_full/ice_work/ice_in.json --ice-site $d17/runs/f1_bootstrap_full/ice_site \
  --out "$d17/proof/f3_stage_replay_${2:?tag}"
