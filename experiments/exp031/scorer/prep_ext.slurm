#!/bin/bash
#SBATCH --job-name=x31-prepext
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=40G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer/logs/slurm-%x-%j.out
# EXP031 scorer: the training cache with external-only molecules (prep_ext.py), CPU only, 8 workers.
#   sbatch prep_ext.slurm <cache-name> [--limit N]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
cd "$repo"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
name=$1; shift
echo "node $(hostname) job $SLURM_JOB_ID cache $name args $* code $(git rev-parse --short HEAD) start $(date -u +%FT%TZ)"
$py experiments/exp031/scorer/prep_ext.py --out "$D/cache/$name" --workers 8 "$@"
ls -la "$D/cache/$name"
echo "ALL_DONE $(date -u +%FT%TZ)"
