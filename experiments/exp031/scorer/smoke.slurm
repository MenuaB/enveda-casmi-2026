#!/bin/bash
#SBATCH --job-name=x31-sc-smoke
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer/logs/slurm-%x-%j.out
# EXP031 scorer: CPU preflight of train_x.py on the one-row-group cache: 60 steps in two pieces (the resume path), two evaluations, the final bundle check.
#   sbatch smoke.slurm <config-name> <out-name>
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n OPENBLAS_NUM_THREADS=$n NUMEXPR_NUM_THREADS=$n
out="$D/runs/smoke_$2"; rm -rf "$out"
args="--config experiments/exp031/scorer/configs/$1.json --cache $D/cache/smoke --out $out --smoke"
$py experiments/exp031/scorer/train_x.py $args --max-steps-this-piece 25
test ! -f "$out/DONE"
$py experiments/exp031/scorer/train_x.py $args
test -f "$out/DONE"
$py experiments/exp031/scorer/train_x.py $args
cat "$out/training_result.json"; ls -la "$out"
echo SMOKE_OK
