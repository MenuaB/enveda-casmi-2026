#!/usr/bin/env bash
#SBATCH --job-name=exp015-spectra
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=48
#SBATCH --mem=128G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/logs/spectra-%j.out
set -euo pipefail
export OMP_NUM_THREADS=1
A=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015
exec $A/venv/bin/python /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp015/experiments/exp015/scripts/build_spectra_store.py "$@"
