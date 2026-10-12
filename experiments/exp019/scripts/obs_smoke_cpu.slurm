#!/bin/bash
#SBATCH --job-name=exp019-smoke-cpu
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/logs/slurm-%x-%j.out
# EXP019: CPU smoke test of obs_forward.py on SHADOW artifacts (8 molecules, three models in sequence).
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp019
D18=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018
D19=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019
cd "$repo"
export OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
for m in ice gl mirror; do
  echo "== $m $(date -u +%FT%TZ)"
  /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp019/scripts/obs_forward.py \
    --run $D18/runs/shadow_p --bench $D18/shadow_v1 --model $m --out $D19/smoke/obs_$m.json --limit 6 --budget 1500 --device cpu || echo "FAILED $m"
done
