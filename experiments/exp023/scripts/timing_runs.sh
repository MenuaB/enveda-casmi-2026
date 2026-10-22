#!/bin/bash
# Stage timing on the first 48 C3-abs molecules (oracle formulas, empty lists): runner group size and pool size. tag: tm_<group>_<ngen>
set -uo pipefail
PY=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
for cfg in "8 400" "24 400" "24 250"; do
  set -- $cfg
  echo "=== group $1 n_gen $2 $(date -u +%FT%TZ)"
  $PY experiments/exp023/scripts/stage_local.py --set c3abs --variant V2 --tag tm_$1_$2 --workers 8 --dump dump_empty.pkl --oracle --max-molecules 48 --opt group=$1 --opt n_gen=$2 | head -2
  $PY - <<PY
import json
r=json.load(open("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023/dev/c3abs/runs/V2_tm_$1_$2/gen_receipt.json"))
print("group $1 n_gen $2", {k:r.get(k) for k in ("pooled","phases","total_s")})
PY
done
