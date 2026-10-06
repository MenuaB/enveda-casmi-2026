#!/usr/bin/env bash
#SBATCH --job-name=exp015-canon
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=16
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/logs/canon-%A_%a.out
# usage: sbatch --array=0-N%K slurm_canon_array.sh CHUNKDIR OUTDIR
set -euo pipefail
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
A=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015
CH=$1; OUT=$2; mkdir -p $OUT
f=$(ls $CH/chunk_*.tsv | sed -n "$((SLURM_ARRAY_TASK_ID+1))p")
b=$(basename $f .tsv)
exec $A/venv/bin/python /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp015/experiments/exp015/scripts/canon_chunk.py $f $OUT/$b.parquet ${CANON_ARGS:-}
