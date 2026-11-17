#!/bin/bash
# EXP031: push and submit a day's variants, two at a time, starting at a given UTC time (the daily submission count resets at 00:00 UTC).
#   push_day.sh [--not-before 2026-11-18T00:00:30Z] NAME [NAME ...]        run in the background; prints one line per variant
# Every variant goes through push_pair.sh, so the push gate (replay, proof, quota, slots) and the submit gate apply unchanged.
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
nb=""
if [ "${1:-}" = "--not-before" ]; then nb=$2; shift 2; fi
if [ -n "$nb" ]; then
  t=$(date -u -d "$nb" +%s) || exit 2
  while [ "$(date -u +%s)" -lt "$t" ]; do sleep 30; done
fi
cd "$repo" || exit 2
echo "== $(date -u +%FT%TZ) start: $*"
names=("$@")
i=0
while [ $i -lt ${#names[@]} ]; do
  bash experiments/exp031/scripts/push_pair.sh "${names[@]:$i:2}"
  i=$((i+2))
done
echo "== $(date -u +%FT%TZ) done"
