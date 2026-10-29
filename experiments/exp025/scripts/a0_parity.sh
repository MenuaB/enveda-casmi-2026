#!/bin/bash
# EXP025 port parity on the A0 / A0N 48-molecule rehearsals: (1) fix off on A0's own dump reproduces A0's frozen-pipeline output byte for byte; (2) the replay with the notebook's own NOH lists reproduces A0N's
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
UV=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025
IN=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/inputs/a0n_mini/casmi26-attributed-v4g-reproduction-assets
$UV experiments/exp025/scripts/noh_replay.py $D/noh/parity_a0 --variants $D/noh/variants_a0n_mini.json --only A0N --workers 8 --run $D/runs/a0_mini --notebook $D/runs/a0_mini/p2s_code/frozen_0465_local.ipynb --dump-name exp025_stage_dump.pkl --verification $D/runs/a0_mini/e004_verification.json --pkg-root $IN --comp $D/runs/a0_mini/canonical_comp --e2r2-marker 'Rank-2 placement of the second engine' --final-name submission_baseline0465.csv --parity-label B0 || true
$UV experiments/exp025/scripts/noh_replay.py $D/noh/parity_a0n --variants $D/noh/variants_a0n_mini.json --only A0N --workers 8 --run $D/runs/a0n_mini --notebook $D/runs/a0n_mini/p2s_code/frozen_0465_local.ipynb --dump-name exp025_stage_dump.pkl --verification $D/runs/a0n_mini/e004_verification.json --pkg-root $IN --comp $D/runs/a0n_mini/canonical_comp --e2r2-marker 'Rank-2 placement of the second engine' --final-name submission_baseline0465.csv --parity-label A0N || true
