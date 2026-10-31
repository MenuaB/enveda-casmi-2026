#!/bin/bash
#SBATCH --job-name=exp026-fastpath-proof-cpu
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=03:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026/logs/slurm-fastpath-proof-cpu-%j.out
# Prove the fast-path guard on a packaged EXP026 notebook under simulated Kaggle layouts (CPU only: the full-path scenarios are stopped when the heavy path starts).
# usage: sbatch fastpath_proof_cpu.slurm <notebook> <tag> <input_root> <proof_inputs_dir>
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp026
d25=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025
d26=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026
nb=${1:?notebook path}
tag=${2:?run tag}
base=${3:?input root with the final fixture}
proof_inputs=${4:?proof inputs dir (altered/, reencoded/)}
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8 EXP024_ALLOW_CPU=1 EXP025_ALLOW_CPU=1
export PYTHONPATH="$d25/pylib${PYTHONPATH:+:$PYTHONPATH}"
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
run=experiments/exp025/scripts/run_local_f.py
stop=${STOP_FILE:-eng/eng_runner.py}
$py $run --input-root "$base" --notebook "$nb" --output $d26/proof/${tag}_fixture_fast
$py $run --input-root "$proof_inputs/reencoded" --notebook "$nb" --output $d26/proof/${tag}_reencoded_fast
$py $run --input-root "$proof_inputs/altered" --notebook "$nb" --output $d26/proof/${tag}_altered_full --stop-when-exists $stop --max-seconds 1800
$py $run --input-root "$base" --notebook "$nb" --output $d26/proof/${tag}_rerun_env_full --rerun-env-only --stop-when-exists $stop --max-seconds 1800
