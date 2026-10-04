#!/bin/bash
#SBATCH --job-name=exp013-pcpu
#SBATCH --partition=research
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013/logs/slurm-profile-exhaustive-%j.out
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
private=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013
cd "$repo"
mkdir -p "$private/logs" "$private/runs"
/usr/bin/time -v .uv-analogue/bin/python experiments/exp013/scripts/profile_retrieval.py exhaustive
