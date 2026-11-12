#!/bin/bash
# EXP029: guarded GPU submission (PLAN §7: at most 2 H100s at once for EXP029, research partition only, explicit --gres, never research8 / A6000).
# Usage: submit_gpu.sh N_GPUS <sbatch args...> job.slurm [args]. Counts the H100s of my running + pending exp029-* jobs; refuses if EXP029 + N > 2.
set -euo pipefail
n=$1; shift
rows=$(squeue -u mbedrosian -t RUNNING,PENDING -h -o "%j %b")
e29=$(echo "$rows" | awk '$1 ~ /^exp029-/ && $2 ~ /h100/ {split($2,a,":"); c+=(a[3]==""?1:a[3])} END{print c+0}')
echo "EXP029 h100: $e29  requested: $n"
if [ "$n" -gt 2 ] || [ $((e29 + n)) -gt 2 ]; then echo "REFUSED by the EXP029 cap (EXP029 + N <= 2)"; exit 3; fi
sbatch --partition=research --gres=gpu:h100:$n "$@"
