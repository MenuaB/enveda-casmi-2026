#!/bin/bash
# After the mini rehearsal passes (cell 25 receipt ok, dump has FWD/AN, simulated-absence log present), submit the dev dump runs (A, B) and the visible dump run.
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp023
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023
cd "$repo"
until [ -f $D/runs/obsMini/exp023_probe_receipt.json ] || ! squeue -u mbedrosian -h -o "%j" | grep -q exp023-mini; do sleep 20; done
if ! python3 - <<PY
import json, pickle, sys
r = json.load(open("$D/runs/obsMini/exp023_probe_receipt.json"))
assert r["status"] == "ok" and r["probe"] == "DUMP", r
d = pickle.load(open("$D/runs/obsMini/gen/dump.pkl", "rb")) if __import__("os").path.exists("$D/runs/obsMini/gen/dump.pkl") else pickle.load(open("/kaggle/working/gen/dump.pkl", "rb"))
assert d["AN"] and d["FWD"] and len(d["R"]) == 8 and len(next(iter(d["BASE"].values()))) == 4
print("MINI OK", r["analogue_molecules"], r["probe_stats"])
PY
then echo "MINI CHECK FAILED - not launching"; exit 1; fi
sbatch --job-name=exp023-obsA --time=10:00:00 --export=ALL,EXP023_SIM_PATH=$D/dev/obsA/sim.json experiments/exp023/scripts/run_gpu.slurm $D/runs/inputs_obsA $D/package/dump/kaggle/dump/exp023_dump.ipynb $D/runs/obsA
sbatch --job-name=exp023-obsB --time=10:00:00 --export=ALL,EXP023_SIM_PATH=$D/dev/obsB/sim.json experiments/exp023/scripts/run_gpu.slurm $D/runs/inputs_obsB $D/package/dump/kaggle/dump/exp023_dump.ipynb $D/runs/obsB
sbatch --job-name=exp023-obsVis --time=10:00:00 --export=ALL experiments/exp023/scripts/run_gpu.slurm $D/runs/inputs_visible $D/package/dump/kaggle/dump/exp023_dump.ipynb $D/runs/obsVis
echo LAUNCHED
