#!/bin/bash
#SBATCH --job-name=exp030-proof
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/logs/slurm-%x-%j.out
# EXP029 (from EXP025's fastpath_proof_cpu.slurm): fast-path proof of a packaged notebook under simulated Kaggle layouts, CPU only
# (fixture -> fast, re-encoded fixture -> fast, altered input -> full, rerun env -> full; the full-path scenarios are stopped once the frozen pipeline's engine 2 starts).
# usage: sbatch proof_cpu.slurm <notebook> <tag> <input_root> <proof_inputs_dir>
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
d25=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025
d29=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030
nb=${1:?notebook path}; tag=${2:?run tag}; base=${3:?input root}; proof_inputs=${4:?proof inputs dir}
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8 EXP024_ALLOW_CPU=1 EXP025_ALLOW_CPU=1
export PYTHONPATH="$d25/pylib${PYTHONPATH:+:$PYTHONPATH}"
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
run=experiments/exp025/scripts/run_local_f.py
mkdir -p $d29/proof
$py $run --input-root "$base" --notebook "$nb" --output $d29/proof/${tag}_fixture_fast
$py $run --input-root "$proof_inputs/reencoded" --notebook "$nb" --output $d29/proof/${tag}_reencoded_fast
$py $run --input-root "$proof_inputs/altered" --notebook "$nb" --output $d29/proof/${tag}_altered_full --stop-when-exists eng/eng_runner.py --max-seconds 1800
$py $run --input-root "$base" --notebook "$nb" --output $d29/proof/${tag}_rerun_env_full --rerun-env-only --stop-when-exists eng/eng_runner.py --max-seconds 1800
echo "proof done $(date -u +%FT%TZ)"
