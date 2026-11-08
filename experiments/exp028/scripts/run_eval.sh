#!/bin/bash
# EXP028: run evaluate.py for one set on the allocated GPU(s) with NS parallel shard processes, then score (harness venv).
# usage: run_eval.sh SET HYP MISTCKPT MISTKIND DLMCKPT TOKENMODEL THRESH OUTDIR [extra evaluate.py args...]   (env: NS shards, default 3; GPUS list of device ids, default 0)
set -uo pipefail
SET=$1; HYP=$2; MIST=$3; KIND=$4; DLM=$5; TOK=$6; TH=$7; OUT=$8; shift 8
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028
F=/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/FRIGID
NS=${NS:-3}; GPUS=${GPUS:-0}
IFS=',' read -ra GL <<< "$GPUS"
export PYTHONPATH="$repo:$repo/experiments/exp028:$repo/experiments/exp028/prep:$repo/experiments/exp028/gen:$F/src" LD_LIBRARY_PATH="$D/venv/extra_lib:${LD_LIBRARY_PATH:-}" HF_HOME="$D/hf_home" HF_HUB_CACHE="$D/hf_home/hub" TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=${OMPT:-2}
mkdir -p "$OUT"
# resume is per shard file (evaluate.py keeps the molecules i % nshards == shard): a directory started with N shards must be resumed with N (a different N would redo and duplicate molecules)
if ls "$OUT"/cands_*.jsonl > /dev/null 2>&1; then
  if [ -f "$OUT/NSHARDS" ]; then prev=$(cat "$OUT/NSHARDS"); else prev=$(( $(ls "$OUT"/cands_*.jsonl | sed 's/.*cands_\([0-9]*\)\.jsonl/\1/' | sort -n | tail -1) + 1 )); fi
  [ "$prev" = "$NS" ] || { echo "REFUSED: $OUT was started with $prev shards, not $NS (resume is per shard file): rerun with NS=$prev" >&2; exit 4; }
fi
[ -f "$OUT/NSHARDS" ] || echo "$NS" > "$OUT/NSHARDS"
pids=()
for ((i=0;i<NS;i++)); do
  g=${GL[$((i % ${#GL[@]}))]}
  CUDA_VISIBLE_DEVICES=$g "$D/venv/bin/python" "$repo/experiments/exp028/gen/evaluate.py" --set "$SET" --hyp "$HYP" --mist "$MIST" --mist-kind "$KIND" --dlm "$DLM" --token-model "$TOK" --threshold "$TH" --out "$OUT" --shard $i --nshards $NS "$@" > "$OUT/eval_shard$i.log" 2>&1 &
  pids+=($!)
done
rc=0; for p in "${pids[@]}"; do wait $p || rc=$?; done
echo "evaluate rc=$rc ($SET $HYP -> $OUT)"
PYTHONPATH="$repo" /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python -I "$repo/experiments/exp028/gen/score.py" --set "$SET" --cands "$OUT" --name main > "$OUT/score_stdout.json" 2>"$OUT/score_stderr.log"
exit $rc
