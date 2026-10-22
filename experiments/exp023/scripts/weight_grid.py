"""EXP023 Part B: scorer-weight grid over the recorded dev pools (Mirror / f.z / NP prior / edit prior; GLACIER is applied by the stage after the grid ranking and is not part of it).
Reports MRR@25 per (set, variant, weights) and the average over runs, separately for the forward-model-clean BENCH ABSENT set (no signal) and the two C3 sets (forward models have seen them).
    weight_grid.py --run c3abs:V2_r1 --run c3abs:V5_r1 --run c3time:V2_r1 ...   -> manifests/weight_grid.json (+ printed top rows)
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402
import eval_dev as E  # noqa: E402


def mrr25(rows):
    return float(np.mean([1.0 / r["rank"] if r["rank"] and r["rank"] <= 25 else 0.0 for r in rows]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="append", required=True, help="set:run")
    ap.add_argument("--out", type=Path, default=C.REPO / "experiments/exp023/manifests/weight_grid.json")
    a = ap.parse_args()
    grid = list(itertools.product((1.0, 2.0, 3.0, 4.0, 6.0), (0.0, 0.1, 0.25), (0.0, 0.25, 0.5, 1.0)))
    table = []
    for wf, wp, we in grid:
        w = {"mirror": 1.0, "fz": wf, "np": wp, "edit": we}
        row = {"fz": wf, "np": wp, "edit": we}
        vals = []
        for spec in a.run:
            dset, run = spec.split(":")
            _o, rows = E.evaluate(dset, run, w)
            row[spec] = round(mrr25(rows), 4)
            vals.append(row[spec])
        row["mean"] = round(float(np.mean(vals)), 4)
        table.append(row)
    df = pd.DataFrame(table).sort_values("mean", ascending=False)
    a.out.write_text(json.dumps({"runs": a.run, "rows": df.to_dict("records")}, indent=1))
    print(df.head(20).to_string(index=False))
    for key in ("fz", "np", "edit"):
        print(f"mean MRR@25 by {key}:", df.groupby(key)["mean"].mean().round(4).to_dict())


if __name__ == "__main__":
    main()
