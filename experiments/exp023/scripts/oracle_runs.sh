#!/bin/bash
# DEV DIAGNOSTIC: oracle formulas + empty engine lists: V2 and V3 on the C3 dev sets (scorer / generator quality given Part A's formula recall = 1). tag: oracle1
set -uo pipefail
for s in c3time c3abs; do
  for v in V2 V3; do
    echo "=== $s $v oracle1 $(date -u +%FT%TZ)"
    /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp023/scripts/stage_local.py --set $s --variant $v --tag oracle1 --workers 8 --dump dump_empty.pkl --oracle --opt "edit_prior='/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023/assets/edit_prior_uniform_tmp.json'" | tail -4
  done
done
