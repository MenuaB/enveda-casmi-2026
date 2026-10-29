#!/bin/bash
# FPR family (variant: FP + relabelled-FPNet term): lists, replay grid, half-T evaluation. One CPU job.
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/noh
PY=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
UV=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
for K in 10 25; do $PY experiments/exp025/scripts/noh_lists.py $D/lists/FPR_K${K}.json --variant FPR --k $K --lam 1.0; done
python3 - <<PYEOF
import json
v={}
for K in (10,25):
    for w in (0.5,1.0,1.5,2.0):
        v[f"FPR_K{K}_W{w}"]={"w3":w,"lists":f"$D/lists/FPR_K{K}.json"}
json.dump(v,open("$D/variants_fpr.json","w"),indent=1)
PYEOF
$UV experiments/exp025/scripts/noh_replay.py $D/replay_fpr --variants $D/variants_fpr.json --workers 24
LABS=$(python3 -c "import json;print(','.join(json.load(open('$D/variants_fpr.json'))))")
$PY experiments/exp025/scripts/noh_eval.py $D/replay_fpr $D/eval_fpr --labels $LABS --half T --n 3000
