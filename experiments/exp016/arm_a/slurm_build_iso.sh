#!/bin/bash
#SBATCH --job-name=exp016-iso
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=16
#SBATCH --mem=160G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/iso-%j.log
set -euo pipefail
export OMP_NUM_THREADS=16
export MKL_NUM_THREADS=16
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.1
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python \
  /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/build_iso_v11.py

