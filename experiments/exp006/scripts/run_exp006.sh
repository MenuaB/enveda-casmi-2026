#!/usr/bin/env bash
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
export PYTHONPATH="$PWD/experiments/exp006:$PWD"
exec .uv-analogue/bin/python -m casmi_exp006.run --config experiments/exp006/configs/exp006.yaml "$@"

