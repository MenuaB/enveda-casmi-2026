"""EXP023 Part B: generator reach ceiling on the dev sets with the TRUE formula (no engine, no scorer, no prefilter): is the truth a one-edit product of a reverse-index seed?

For every dev molecule and every v1.0 edit e: seeds = universe structures of formula F - delta_e (NP / pool / train-library flagged rows for 'np'; the `pop`-ranked top P of the rest for 'pubchem'), with the dev set's row mask
(truth, key twins, and for C3-time every post-cutoff structure) hidden; the edit is applied to every seed and the truth's stereo-free canonical SMILES is looked up among the products.
Output: DEV/<set>/reach.json (per molecule: seeds, products, hit edits) and a summary. Labels are read here only to define the target formula and the hit test.
    reach_dev.py --set c3time [--pubchem-top 2000] [--workers 8]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402

sys.path.insert(0, str(C.STAGE_DIR))
import genlib as G  # noqa: E402
from rdkit import Chem  # noqa: E402

_U = None
import os
KINDS = tuple(os.environ.get("REACH_KINDS", "np,npdb,pubchem").split(","))


def init(dset):
    global _U
    mask = np.load(C.DEV / dset / "row_mask.npy", mmap_mode="r")
    _U = G.UniverseView(C.UNIVERSE, row_mask=mask)


def one(args):
    mid, truth_smiles, formula, pubchem_top = args
    t0 = time.time()
    F = G.parse_formula(formula)
    tm = Chem.MolFromSmiles(truth_smiles)
    truth = Chem.MolToSmiles(tm, isomericSmiles=False) if tm is not None else None
    res = {"mid": mid, "np_seeds": 0, "np_hits": [], "npdb_seeds": 0, "npdb_hits": [], "pc_seeds": 0, "pc_hits": [], "products": 0}
    targets = {G.hill(F): F}
    for kind in KINDS:
        for name, (_fw, _rv, delta) in G.EDITS_V10.items():
            g = G.shift_formula(F, delta, -1)
            if g is None or not sum(g.values()):
                continue
            rows = _U.rows_for_formula(g, kind)
            if not len(rows):
                continue
            if kind == "pubchem" and len(rows) > pubchem_top:
                rows = rows[np.argsort(-np.asarray(_U.pop[rows], np.float64), kind="stable")[:pubchem_top]]
            res[{"np": "np_seeds", "npdb": "npdb_seeds", "pubchem": "pc_seeds"}[kind]] += int(len(rows))
            for smi in _U.smiles(rows):
                mol = Chem.MolFromSmiles(smi)
                if mol is None:
                    continue
                prods = G.forward_edit(mol, g, name, targets, None, 200)
                res["products"] += len(prods)
                if truth in prods:
                    res[{"np": "np_hits", "npdb": "npdb_hits", "pubchem": "pc_hits"}[kind]].append(name)
    res["secs"] = round(time.time() - t0, 1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", dest="dset", required=True)
    ap.add_argument("--pubchem-top", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    lab = pd.read_parquet(C.DEV / a.dset / "labels.parquet")
    tasks = [(r.molecule_id, r.truth_smiles, r.formula, a.pubchem_top) for r in lab.itertuples()]
    out = []
    with Pool(a.workers, initializer=init, initargs=(a.dset,)) as pool:
        for i, r in enumerate(pool.imap_unordered(one, tasks, chunksize=2), 1):
            out.append(r)
            if i % 25 == 0:
                print(i, len(tasks), flush=True)
    df = pd.DataFrame(out)
    summary = {"set": a.dset, "n": int(len(df)), "np_reach": int((df.np_hits.map(len) > 0).sum()), "npdb_reach": int((df.npdb_hits.map(len) > 0).sum()), "pubchem_reach": int((df.pc_hits.map(len) > 0).sum()), "either": int(((df.np_hits.map(len) + df.pc_hits.map(len)) > 0).sum()), "mean_npdb_seeds": float(df.npdb_seeds.mean()),
               "with_np_seed": int((df.np_seeds > 0).sum()), "mean_np_seeds": float(df.np_seeds.mean()), "mean_pc_seeds": float(df.pc_seeds.mean()), "mean_products": float(df.products.mean()),
               "edits_np": pd.Series([e for h in df.np_hits for e in h]).value_counts().to_dict(), "edits_pc": pd.Series([e for h in df.pc_hits for e in h]).value_counts().to_dict()}
    (C.DEV / a.dset / ("reach_" + os.environ.get("REACH_TAG", "v2") + ".json")).write_text(json.dumps({"summary": summary, "rows": out}, default=str))
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
