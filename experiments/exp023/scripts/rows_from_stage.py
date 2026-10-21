"""EXP023: probe rows from a stage output, outside the notebook (the same rule as cell 25: top 25 novel candidates in score order, none of R's final 25 by official key, no duplicate identity, placeholder `C`
for a molecule without candidates). Used to make the visible-fixture CSVs from a stage run on the visible dump and to score dev runs with the official metric.

    rows_from_stage.py --lists gen_lists.json --dump dump.pkl --ids sample_submission.csv --out probe_V2.csv
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402

sys.path.insert(0, str(C.STAGE_DIR))
import genlib as G  # noqa: E402

PLACEHOLDER = "C"


def probe_rows(lists: dict, r_rows: dict, ids: list, slots: int = 25):
    out, stats = [], {"real_rows": 0, "placeholder_rows": 0, "candidates": 0, "dropped_r_key": 0, "dropped_dup": 0, "dropped_bad": 0}
    for m in ids:
        rk = {G.official_key(s) for s in (r_rows.get(m) or [])[:25]}
        keep, seen = [], set()
        e = lists.get(m) or {}
        for s, k in zip(e.get("smiles", []), e.get("keys", [])):
            if len(keep) >= slots:
                break
            key = k or G.official_key(s)
            if key is None:
                stats["dropped_bad"] += 1
            elif key in rk:
                stats["dropped_r_key"] += 1
            elif key in seen:
                stats["dropped_dup"] += 1
            else:
                seen.add(key)
                keep.append(s)
        stats["candidates"] += len(keep)
        stats["real_rows" if keep else "placeholder_rows"] += 1
        out.append((m, ";".join(keep) if keep else PLACEHOLDER))
    return pd.DataFrame(out, columns=["molecule_id", "smiles"]), stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lists", type=Path, required=True)
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--ids", type=Path, required=True, help="sample_submission.csv (molecule order)")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    ids = [str(m) for m in pd.read_csv(a.ids).molecule_id]
    dump = pickle.load(open(a.dump, "rb"))
    df, stats = probe_rows(json.loads(a.lists.read_text()), dump["R"], ids)
    df.to_csv(a.out, index=False)
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
