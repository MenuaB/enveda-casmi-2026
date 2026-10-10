#!/bin/bash
#SBATCH --job-name=exp016-mirror-ann-merge
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/mirror-ann-merge-%j.log
set -euo pipefail
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
$EXP016_ART/venv/bin/python /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016/experiments/exp016/arm_a/merge_annotations.py

