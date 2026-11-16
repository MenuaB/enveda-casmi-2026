#!/bin/bash
#SBATCH --job-name=exp030-nitpf
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/logs/slurm-%x-%j.out
# EXP030: CPU preflight of the NIT measurement kernel: its real entry point on a local Kaggle-like root, stopped once the frozen pipeline's engine 2 starts
# (as the fast-path proof's full scenarios). Proves the mirror redirects the driver and the frozen pipeline to the NIT spectra.
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
d25=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025
d30=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030
cd "$repo"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8 EXP024_ALLOW_CPU=1 EXP025_ALLOW_CPU=1
export PYTHONPATH="$d25/pylib${PYTHONPATH:+:$PYTHONPATH}"
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
$py experiments/exp025/scripts/run_local_f.py --input-root $d30/inputs/nit_local --notebook $d30/package/nit/kaggle/exp030_nit.ipynb --output $d30/proof/nit_preflight --stop-when-exists eng/eng_runner.py --max-seconds 1800
echo "nit preflight done $(date -u +%FT%TZ)"
