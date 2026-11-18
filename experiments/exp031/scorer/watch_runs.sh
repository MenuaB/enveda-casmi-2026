#!/bin/bash
# EXP031 scorer: watch training chains. Exits (and so reports) when a watched run is DONE or when a run has neither DONE nor a queued / running job on two polls in a row.
#   watch_runs.sh RUN [RUN ...]      (job names are x31-sc-<run>)
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer
declare -A miss
while true; do
  for r in "$@"; do
    if [ -f "$D/runs/$r/DONE" ]; then echo "RUN_DONE $r $(date -u +%FT%TZ)"; cat "$D/runs/$r/training_result.json" 2>/dev/null | head -c 1500; exit 0; fi
    if [ -z "$(squeue -h -u "$USER" -n "x31-sc-$r" -o %i 2>/dev/null)" ]; then
      miss[$r]=$(( ${miss[$r]:-0} + 1 ))
      if [ "${miss[$r]}" -ge 2 ]; then echo "RUN_STOPPED $r without DONE $(date -u +%FT%TZ)"; tail -n 5 "$D/runs/$r/pieces.log" 2>/dev/null; exit 1; fi
    else miss[$r]=0; fi
  done
  sleep 300
done
