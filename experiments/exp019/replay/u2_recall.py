"""EXP019 U2 (half T only): recall of the PubChem channel at depth 25 / 50 / 100 / 200, per stratum. The ceiling of what a deeper channel could add.
    python u2_recall.py PC_LISTS_K200.json
Labels of half T only; half C is never loaded (labels_for(("T",)))."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_bench as EB  # noqa: E402


def main() -> None:
    deep = json.loads(Path(sys.argv[1]).read_text())
    lab = EB.load_labels()
    lab = lab[lab.half == "T"].reset_index(drop=True)
    kc = EB.key_cache()
    rows = []
    for r in lab.itertuples():
        d = deep.get(r.molecule_id)
        if d is None:
            rows.append((r.molecule_id, r.stratum, np.nan, 0))
            continue
        kc.fill(d["pc"])
        keys = [kc[s] for s in d["pc"]]
        rank = keys.index(r.truth_key) + 1 if r.truth_key in keys else np.nan
        rows.append((r.molecule_id, r.stratum, rank, len(d["pc"])))
    df = pd.DataFrame(rows, columns=["molecule_id", "stratum", "rank", "n_listed"])
    out = {}
    for s, g in df.groupby("stratum"):
        out[s] = {"n": int(len(g)), **{f"recall@{k}": round(float((g["rank"] <= k).mean()), 4) for k in (1, 5, 10, 25, 50, 100, 200)},
                  "in_26_200": int(((g["rank"] > 25) & (g["rank"] <= 200)).sum()),
                  "ceiling_mrr_gain_if_inserted_at_rank_2": round(float((0.5 * ((g["rank"] > 25) & (g["rank"] <= 200))).mean()), 4)}
    p = EB.REPO / "experiments/exp019/manifests/u2_recall_T.json"
    p.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
