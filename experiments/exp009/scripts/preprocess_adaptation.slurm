#!/bin/bash
#SBATCH --job-name=exp009-magma
#SBATCH --partition=research
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=08:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/runs/preprocess-%j.log

set -euo pipefail
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009/compat:/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/sources/ms-pred/src
REPO=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
UPSTREAM=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/sources/ms-pred
DATA=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/adaptation/upstream
PYTHON="$REPO/.uv-analogue/bin/python"
ENTRY="$REPO/experiments/exp009/scripts/upstream_entry.py"
cd "$REPO"

if [ ! -f "$DATA/magma_outputs/magma_tree.hdf5" ]; then
  "$PYTHON" "$ENTRY" "$UPSTREAM/src/ms_pred/magma/run_magma.py" \
    --spectra-dir "$DATA/spec_files.hdf5" --spec-labels "$DATA/labels.tsv" \
    --output-dir "$DATA/magma_outputs" --max-peaks 50 --ppm-diff 20 --workers 8
fi
"$PYTHON" "$ENTRY" "$UPSTREAM/data_scripts/forms/01_assign_subformulae.py" \
  --data-dir "$DATA" --labels-file "$DATA/labels.tsv" --use-all \
  --collision-source labels --output-dir-name no_subform.hdf5 --num-workers 8
"$PYTHON" "$ENTRY" "$UPSTREAM/data_scripts/dag/add_dag_intens.py" \
  --pred-dag-path "$DATA/magma_outputs/magma_tree.hdf5" \
  --true-dag-path "$DATA/subformulae/no_subform.hdf5" \
  --out-dag-path "$DATA/magma_outputs/magma_tree_with_inten.hdf5" \
  --num-workers 8 --magma-output
