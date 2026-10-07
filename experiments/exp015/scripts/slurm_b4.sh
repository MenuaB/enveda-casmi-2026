#!/bin/bash
#SBATCH --job-name=exp015-b4
#SBATCH --partition=research
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/logs/b4-%j.log
export OMP_NUM_THREADS=8
E=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
export PYTHONPATH=$E/experiments/exp009/compat:$E/experiments/exp009:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/tmp/b4_iso
cd $D
$E/.uv-analogue/bin/python /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp015/experiments/exp015/scripts/b4_glacier_score.py --pairs $D/pairs.parquet --obs $D/obs.parquet --out $D/out.parquet --batch 32
