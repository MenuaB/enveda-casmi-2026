#!/bin/bash
#SBATCH --job-name=exp024-fastpath-proof-cpu
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024/logs/slurm-f-fastpath-proof-cpu-%j.out
# Prove the F-arm guard on the packaged notebook under simulated Kaggle layouts.
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp024
d17=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024
nb=${1:?notebook path}
tag=${2:?run tag}
base=${3:?arm input root with final fixtures}
proof_inputs=${4:?proof inputs dir (altered/, reencoded/)}
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8 EXP024_ALLOW_CPU=1
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
run=experiments/exp017/scripts/run_local_f.py
$py $run --input-root "$base" --notebook "$nb" --output $d17/proof/${tag}_fixture_fast
$py $run --input-root "$proof_inputs/reencoded" --notebook "$nb" --output $d17/proof/${tag}_reencoded_fast
$py $run --input-root "$proof_inputs/altered" --notebook "$nb" --output $d17/proof/${tag}_altered_full \
  --stop-when-exists eng/eng_runner.py --max-seconds 1500
$py $run --input-root "$base" --notebook "$nb" --output $d17/proof/${tag}_rerun_env_full \
  --rerun-env-only --stop-when-exists eng/eng_runner.py --max-seconds 1500
