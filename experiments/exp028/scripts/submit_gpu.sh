#!/bin/bash
# EXP028: guarded GPU submission (PLAN §7). Usage: submit_gpu.sh N_GPUS <sbatch args...> gpu_job_frigid.slurm <script> [args]
# Counts the H100s of my running + pending jobs by name (exp027-* vs exp028-*); submits only if EXP027 + EXP028 + N <= 4 and EXP028 + N <= 4 (the EXP028 cap was raised from 2 to 4 by the user, DECISIONS 28). Never research8, never A6000.
set -euo pipefail
n=$1; shift
rows=$(squeue -u mbedrosian -t RUNNING,PENDING -h -o "%j %b")
e27=$(echo "$rows" | awk '$1 ~ /^exp027-/ && $2 ~ /h100/ {split($2,a,":"); c+=(a[3]==""?1:a[3])} END{print c+0}')
e28=$(echo "$rows" | awk '$1 ~ /^exp028-/ && $2 ~ /h100/ {split($2,a,":"); c+=(a[3]==""?1:a[3])} END{print c+0}')
echo "EXP027 h100: $e27  EXP028 h100: $e28  requested: $n"
if [ $((e27 + e28 + n)) -gt 4 ] || [ $((e28 + n)) -gt 4 ]; then echo "REFUSED by the sharing rule (EXP027 + EXP028 + N <= 4, EXP028 + N <= 4)"; exit 3; fi
sbatch --partition=research --gres=gpu:h100:$n "$@"
