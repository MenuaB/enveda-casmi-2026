#!/bin/bash
#SBATCH --job-name=x31-kitcpu
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=15:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer/logs/slurm-%x-%j.out
# EXP031 scorer: the public kit's refit stage on CPU (float32, 8 threads; about 265 s per epoch): 16 epochs in about 70 minutes, 52 in about 3.8 hours.
# The route when no H100 is free. A run that is DONE is skipped.
#   sbatch -J x31-kitcpu-<run> kit_refit_cpu.slurm <run> <seed> <epochs> [cache]        cache: full (default) or a wider cache such as ext1;  <run> = smoke_* : --smoke
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n OPENBLAS_NUM_THREADS=$n NUMEXPR_NUM_THREADS=$n
run=$1; seed=$2; epochs=$3; cache=${4:-full}
echo "node $(hostname) job $SLURM_JOB_ID run $run seed $seed epochs $epochs cache $cache code $(git rev-parse --short HEAD) start $(date -u +%FT%TZ)"
if [ -f "$D/runs/$run/DONE" ]; then echo "SKIP $run (DONE)"; exit 0; fi
extra=--cpu; case "$run" in smoke_*) extra=--smoke;; esac
$py experiments/exp031/scorer/kit_refit.py --run "$run" --seed "$seed" --epochs "$epochs" --cache "$cache" $extra
echo "RUN_DONE $run $(date -u +%FT%TZ)"
