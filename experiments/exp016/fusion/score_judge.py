#!/usr/bin/env python
import os
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from casmi_harness.harness import Harness
from casmi_harness.types import Query
from experiments.exp016.arm_b.judge import JudgeRanker


def main():
    art = Path(os.environ["EXP016_ART"]); root = art / os.environ.get("FUSION_DIR_NAME", "fusion")
    cand = pd.read_parquet(root / "candidates.parquet")
    obs = pd.read_parquet(root / "obs.parquet")
    h = Harness(); view = h.view("C2", 0); assert view.audit()
    ranker = JudgeRanker(art / "models" / "judge" / "best.pt",
                         art / "models" / "dreams" / "ssl_model.ckpt", shortlist=100)
    ranker.fit(view); rows = []
    by_obs = {q: g for q, g in obs.groupby("qid", sort=False)}
    for j, (qid, g) in enumerate(cand.groupby("qid", sort=False)):
        o = by_obs[qid]
        q = Query(qid=qid, mz=[np.asarray(x) for x in o.mz], inten=[np.asarray(x) for x in o.inten],
                  precursor_mz=o.precursor_mz.to_numpy(float), adduct=o.adduct.astype(str).tolist(),
                  polarity=o.polarity.to_numpy(int), ce_ev=o.ce_ev.to_numpy(float),
                  instrument=o.instrument.astype(str).tolist(), neutral_mass=np.full(len(o), np.nan), source=[])
        zq = ranker._query(q)
        zm = ranker._molecules(g.key.astype(str).tolist(), g.smiles.astype(str).tolist())
        score = (zm @ zq).float().cpu().numpy()
        rows.extend((qid, key, float(sc)) for key, sc in zip(g.key, score))
        if (j + 1) % 100 == 0: print(f"judge fusion queries {j+1}", flush=True)
    pd.DataFrame(rows, columns=["qid", "key", "judge_score"]).to_parquet(root / "judge_scores.parquet", index=False)
    print(f"wrote rows={len(rows)}", flush=True)


if __name__ == "__main__": main()
