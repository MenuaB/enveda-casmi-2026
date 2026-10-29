#!/bin/bash
# EXP025 half-C acceptance reads: one ledgered read per frozen candidate (manifests/frozen_T.json)
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/noh
PY=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
P="exp025 half-C acceptance read"
$PY experiments/exp025/scripts/noh_eval.py $D/replay_grid $D/evalC_FP --labels FP_K25_W1.0 --half C --candidate NOH-FP_K25_W1.0 --purpose "$P" --pops all --n 10000
$PY experiments/exp025/scripts/noh_eval.py $D/replay_grid $D/evalC_MIR --labels MIR_K25_W2.0 --half C --candidate NOH-MIR_K25_W2.0 --purpose "$P" --pops all,clean --n 10000
$PY experiments/exp025/scripts/noh_eval.py $D/replay_fpr $D/evalC_FPR --labels FPR_K25_W0.5 --half C --candidate NOH-FPR_K25_W0.5 --purpose "$P" --pops all --n 10000
