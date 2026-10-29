#!/bin/bash
# builds the NOH lists for the frozen grid (K in {10, 25}); one CPU job
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/noh/lists
PY=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
for K in 10 25; do
  for V in FP MIR; do
    $PY experiments/exp025/scripts/noh_lists.py $D/${V}_K${K}.json --variant $V --k $K
  done
done
