#!/bin/bash
# Real dev runs (engine-derived formula hypotheses): dev_stage_runs.sh <tag> <set> <variant> [variant ...]  with the provisional round-1 settings (n_gen 400, group 24, max_spectra 2).
set -uo pipefail
tag=$1; dset=$2; shift 2
for v in "$@"; do
  echo "=== $dset $v $tag $(date -u +%FT%TZ)"
  /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp023/scripts/stage_local.py --set $dset --variant $v --tag $tag --workers 8 \
    --opt group=24 --opt n_gen=400 --opt n_pre=700 --opt "weights={'mirror':1.0,'glacier':0.5,'fz':2.0,'np':0.1,'edit':0.25}" ${STAGE_OPTS:-} | tail -3
done
