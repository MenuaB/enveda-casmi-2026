#!/bin/bash
# stage_mem_job.sh <run> <tag> [stage_mem_test options...]
run=$1; tag=$2; shift 2
/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp023/scripts/stage_mem_test.py --run $run --tag $tag "$@"
