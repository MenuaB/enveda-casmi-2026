#!/bin/bash
# EXP029 (copied from EXP028): watch one Slurm job and return (so the harness notifies) at the FIRST of: a Traceback / Error in its log once it has run EARLY_MIN minutes, a log that has not changed for STALL_MIN minutes
# while RUNNING, or the end of the job. Run it in the background right after every sbatch.   usage: watch_job.sh JOBID LOGFILE [EARLY_MIN=3] [STALL_MIN=30] [WATCHDIR]
# WATCHDIR: for jobs whose slurm log only gets step-level lines (chain_j3.sh), progress is the newest file under the output tree (the 380617 alert at 16:58 UTC was a false positive without it).
J=${1:?job id}; LOG=${2:?log file}; EARLY=${3:-3}; STALL=${4:-30}; WDIR=${5:-}
early_done=0
while true; do
  st=$(squeue -h -j "$J" -o %T 2>/dev/null | head -n 1)
  if [ -z "$st" ]; then
    echo "[watch $(date -u +%FT%TZ)] job $J ended: $(sacct -j "$J" -X -n -P -o State,Elapsed,ExitCode | head -n 1)"
    grep -nE "Traceback|Error|error:|Killed|OOM|oom_kill [1-9]" "$LOG" 2>/dev/null | tail -n 6 | cut -c1-300
    tail -n 8 "$LOG" 2>/dev/null | cut -c1-300
    exit 0
  fi
  if [ "$st" = RUNNING ]; then
    run_s=$(squeue -h -j "$J" -o %M | awk -F'[-:]' '{n=NF; s=$n+60*$(n-1); if(n>=3)s+=3600*$(n-2); if(n>=4)s+=86400*$(n-3); print s}')
    if [ "$early_done" = 0 ] && [ "${run_s:-0}" -ge $((EARLY * 60)) ]; then
      early_done=1
      if grep -qE "Traceback|Error|error:" "$LOG" 2>/dev/null; then
        echo "[watch $(date -u +%FT%TZ)] job $J EARLY FAILURE SIGNAL after ${run_s}s:"; grep -nE "Traceback|Error|error:" "$LOG" | tail -n 6 | cut -c1-300; exit 2
      fi
    fi
    if [ -f "$LOG" ] && [ "${run_s:-0}" -ge $((STALL * 60)) ]; then
      last=$(stat -c %Y "$LOG")
      if [ -n "$WDIR" ] && [ -d "$WDIR" ]; then w=$(find "$WDIR" -type f -printf '%T@\n' 2>/dev/null | sort -n | tail -n 1 | cut -d. -f1); [ -n "$w" ] && [ "$w" -gt "$last" ] && last=$w; fi
      age=$(( $(date +%s) - last ))
      if [ "$age" -ge $((STALL * 60)) ]; then echo "[watch $(date -u +%FT%TZ)] job $J STALLED: log unchanged for ${age}s (run ${run_s}s)"; tail -n 5 "$LOG" | cut -c1-300; exit 3; fi
    fi
  fi
  sleep 20
done
