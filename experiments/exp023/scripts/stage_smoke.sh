#!/bin/bash
# Sequential local stage runs on one dev set: stage_smoke.sh <set> <tag> <variant> [variant ...]  (GPU job body; extra stage options via STAGE_OPTS)
set -uo pipefail
dset=$1; tag=$2; shift 2
for v in "$@"; do
  echo "=== $dset $v $tag $(date -u +%FT%TZ)"
  /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp023/scripts/stage_local.py --set "$dset" --variant "$v" --tag "$tag" --workers 8 ${STAGE_OPTS:-} | tail -8
done
