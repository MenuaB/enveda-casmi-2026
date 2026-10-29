#!/bin/bash
# production-stage lists (stage/noh_stage.py on B0's dump) through the same replay; half T free, half C one ledgered read for this candidate (the packaged implementation of FP_K25_W1.0)
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/noh
PY=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
UV=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
$UV experiments/exp025/scripts/noh_replay.py $D/replay_stage --variants $D/variants_stage.json --workers 16
$PY experiments/exp025/scripts/noh_eval.py $D/replay_stage $D/evalT_stage --labels FPSTAGE_K25_W1.0 --half T --n 10000
$PY experiments/exp025/scripts/noh_eval.py $D/replay_stage $D/evalC_stage --labels FPSTAGE_K25_W1.0 --half C --candidate NOH-FPSTAGE_K25_W1.0 --purpose "exp025 half-C read of the packaged stage implementation of FP_K25_W1.0 (27 of 580 lists differ from the offline lists)" --pops all --n 10000
