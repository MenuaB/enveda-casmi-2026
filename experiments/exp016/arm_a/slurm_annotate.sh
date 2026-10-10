#!/bin/bash
#SBATCH --job-name=exp016-mirror-ann
#SBATCH --partition=research_cpu
#SBATCH --array=0-15%8
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/mirror-ann-%A_%a.log
set -euo pipefail
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export ANNOTATION_SHARDS=16
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016:/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/sources/ms-pred/src:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps
$EXP016_ART/venv/bin/python /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/annotate_fragments.py

