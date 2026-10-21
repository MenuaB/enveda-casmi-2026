"""Run gen_stage.py locally on a dev set directory (DEV/<set>/{test.parquet, dump.pkl, ...}); one variant per call.

    stage_local.py --set absent59 --variant V2 --tag r1 [--max-molecules 3] [--no-forward] [--device cpu] [--weights mirror=1,fz=.5,...] [--set-opt key=value ...]
Output: DEV/<set>/runs/<variant>_<tag>/{gen_lists.json, gen_receipt.json, cfg.json, stage.log}
"""
from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", dest="dset", required=True)
    ap.add_argument("--variant", required=True)
    ap.add_argument("--tag", default="r1")
    ap.add_argument("--max-molecules", type=int, default=0)
    ap.add_argument("--no-forward", action="store_true")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--only", default="")
    ap.add_argument("--opt", action="append", default=[], help="key=python-literal overrides of the stage config")
    ap.add_argument("--python", default=C.GPU_PY)
    ap.add_argument("--dump", default="dump.pkl", help="dump file in the set directory (dump_empty.pkl = no engine lists)")
    ap.add_argument("--oracle", action="store_true", help="DEV DIAGNOSTIC: the formula hypotheses are the labels' true formulas")
    a = ap.parse_args()
    d = C.DEV / a.dset
    out = d / "runs" / f"{a.variant}_{a.tag}"
    out.mkdir(parents=True, exist_ok=True)
    over = dict(test=str(d / "test.parquet"), dump=str(d / a.dump), variant=a.variant, device=a.device, workers=a.workers, max_molecules=a.max_molecules, forward=not a.no_forward, record_pool=True)
    if (d / "row_mask.npy").exists():
        over["row_mask"] = str(d / "row_mask.npy")
    if (d / "keys_sorted.npy").exists():
        over["keys_sorted"] = str(d / "keys_sorted.npy")
    if a.oracle:
        import pandas as pd
        lab = pd.read_parquet(d / "labels.parquet")
        over["oracle_formulas"] = {r.molecule_id: [r.formula] for r in lab.itertuples()}
    if a.only:
        over["only"] = a.only.split(",")
    for kv in a.opt:
        k, v = kv.split("=", 1)
        over[k] = ast.literal_eval(v)
    cfg = C.base_cfg(str(out), **over)
    (out / "cfg.json").write_text(json.dumps(cfg, indent=1))
    t = time.time()
    with open(out / "stage.log", "w") as log:
        rc = subprocess.run([a.python, str(C.STAGE_DIR / "gen_stage.py"), str(out / "cfg.json")], stdout=log, stderr=subprocess.STDOUT).returncode
    print(json.dumps({"out": str(out), "returncode": rc, "wall_s": round(time.time() - t, 1)}))
    print(Path(out / "stage.log").read_text()[-1500:])


if __name__ == "__main__":
    main()
