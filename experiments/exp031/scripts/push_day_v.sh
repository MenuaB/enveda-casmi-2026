#!/bin/bash
# EXP031: a day with one verbatim run (push_verbatim.sh) and up to four variants. Kaggle allows two GPU sessions: the verbatim commit (21 - 30 minutes) holds one,
# the variants go one at a time through the other (push_pair.sh NAME: push gate, fast commit, submit gate, submit), and the verbatim copy is submitted last.
#   push_day_v.sh [--not-before 2026-11-24T00:00:30Z] SLUG LABEL SOURCE_REF NAME [NAME ...]        run in the background; one line per step
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
nb=""
if [ "${1:-}" = "--not-before" ]; then nb=$2; shift 2; fi
slug=${1:?slug}; label=${2:?label}; ref=${3:?source ref}; shift 3
if [ -n "$nb" ]; then
  t=$(date -u -d "$nb" +%s) || exit 2
  while [ "$(date -u +%s)" -lt "$t" ]; do sleep 30; done
fi
cd "$repo" || exit 2
echo "== $(date -u +%FT%TZ) start: $slug + $*"
bash experiments/exp031/scripts/push_verbatim.sh "$slug" "$label" "$ref" push
vp=$?
for n in "$@"; do
  bash experiments/exp031/scripts/push_pair.sh "$n"
done
if [ $vp -eq 0 ]; then bash experiments/exp031/scripts/push_verbatim.sh "$slug" "$label" "$ref" finish; fi
echo "== $(date -u +%FT%TZ) done"
