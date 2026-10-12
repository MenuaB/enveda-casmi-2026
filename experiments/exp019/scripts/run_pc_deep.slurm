#!/bin/bash
#SBATCH --job-name=exp019-pc200
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/logs/slurm-%x-%j.out
# EXP019 U2 data: the unchanged EXP013/EXP017 PubChem-only channel (pc_runner.py + probe_core2.py from EXP018's SHADOW G2J run, which differ from F3's
# only in K = int(os.environ.get('CASMI_PC_K', 25))) at depth K = 200 on the BENCH test, CPU only. Same popularity prior (lam .25, union 200) and the
# canonical (molecule_id, spectrum_id)-sorted input the notebook feeds it. The first 25 entries must equal the pipeline's own list (checked on SHADOW: 1,200/1,200).
# usage: sbatch run_pc_deep.slurm <bench_dir> <out_dir> [K]
set -euo pipefail
bench=${1:?bench dir}; out=${2:?out dir}; K=${3:-200}
A=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets
D18=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018
PYU=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
mkdir -p "$out/numba_cache"
cp /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp019/experiments/exp019/scripts/pc_runner_cpu_logits.py "$out/pc_runner.py"; cp $D18/runs/shadow_g2j/probe_core2.py "$out/"
$PYU - <<PY
import pandas as pd
t = pd.read_parquet("$bench/test.parquet").sort_values(["molecule_id", "spectrum_id"], kind="mergesort").reset_index(drop=True)
t.to_parquet("$out/test_canonical.parquet", index=False)
print("canonical test", len(t), t.molecule_id.nunique())
PY
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8 VECLIB_MAXIMUM_THREADS=8 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
export EXP019_ALLOW_CPU_LOGITS=1 NUMBA_CACHE_DIR="$out/numba_cache" CASMI_POP_DIR=$A/casmi26-pubchem-popularity-prior CASMI_POP_LAM=0.25 CASMI_POP_UNION=200 CASMI_PC_K=$K
echo "start $(date -u +%FT%TZ) K=$K"
cd "$out"
$PYU pc_runner.py $A/casmi26-v3-models/code $A/casmi26-v3-models $A/casmi26-v2-pool $A/casmi26-pubchem-tier "$out/test_canonical.parquet" \
  "$out/pc_lists_k$K.json" "$out/s0_cache.npz" "$out/s0_cache.json" 8
echo "end $(date -u +%FT%TZ)"
