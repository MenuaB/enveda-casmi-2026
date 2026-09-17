#!/usr/bin/env bash
#SBATCH --job-name=exp002-freeze
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/freeze-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/freeze-%j.err
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs
exec .uv-analogue/bin/python -m casmi_exp002.run --stage freeze --config configs/exp002.yaml
