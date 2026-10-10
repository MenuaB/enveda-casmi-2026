#!/usr/bin/env python
"""Freeze fold-internal training and fold-0 evaluation shortlists for fusion."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from casmi_harness.counts import draw_counts
from casmi_harness.harness import Harness
from experiments.exp016.arm_c.prior import LearnedPrior


def add_query(h, view, prior, q, qid, sidx, split, panel, universe, draw, shortlist,
              candidates, queries, obs):
    c = h.candidates(q, view, universe=universe)
    truth = str(h.ds.S.key.iloc[sidx])
    score = prior.scores(q, c)
    order = np.asarray(prior.rank(q, c))
    take = order[:min(shortlist, len(order))]
    truth_pos = np.flatnonzero(c.keys[order] == truth)
    truth_rank = int(truth_pos[0]) + 1 if len(truth_pos) else 0
    smiles = c.U.smiles_of(c.idx[take])
    for pos, i, smi in zip(range(len(take)), take, smiles):
        candidates.append({"qid": qid, "key": str(c.keys[i]), "smiles": str(smi),
                           "prior_score": float(score[i]), "prior_rank": int(pos + 1),
                           "label": int(c.keys[i] == truth)})
    queries.append({"qid": qid, "split": split, "panel": panel, "universe": universe,
                    "draw": int(draw), "sidx": int(sidx), "truth": truth, "n_spec": int(q.n),
                    "n_cands": int(len(c)), "in_cands": bool((c.keys == truth).any()),
                    "prior_truth_rank": truth_rank,
                    "truth_in_top25": bool(0 < truth_rank <= 25),
                    "truth_in_top100": bool(0 < truth_rank <= 100),
                    "truth_in_top300": bool(0 < truth_rank <= 300),
                    "truth_in_shortlist": bool((c.keys[take] == truth).any())})
    for j, (mz, inten) in enumerate(zip(q.mz, q.inten)):
        obs.append({"qid": qid, "spec_idx": j, "adduct": str(q.adduct[j]),
                    "polarity": int(q.polarity[j]), "instrument": str(q.instrument[j]),
                    "precursor_mz": float(q.precursor_mz[j]), "ce_ev": float(q.ce_ev[j]),
                    "mz": np.asarray(mz).tolist(), "inten": np.asarray(inten, dtype=float).tolist()})


def main():
    art = Path(os.environ["EXP016_ART"])
    out = art / os.environ.get("FUSION_DIR_NAME", "fusion"); out.mkdir(parents=True, exist_ok=True)
    shortlist = int(os.environ.get("FUSION_SHORTLIST", "100"))
    h = Harness(); view = h.view("C2", 0); assert view.audit()
    prior = LearnedPrior(art / "models" / os.environ.get("PRIOR_MODEL_NAME", "prior_v1")); prior.fit(view)
    ds, s = h.ds, h.ds.S; rng = np.random.default_rng(16)
    candidates, queries, obs = [], [], []
    # Fold-internal validation structures; no fold-0 query identity is eligible.
    train = view.train_structures()
    elig = train[(s.n_query_spectra.to_numpy()[train] > 0) & s.mass.between(157, 1159).to_numpy()[train]]
    internal = [i for i in elig if int(hashlib.sha256(str(s.key.iloc[i]).encode()).hexdigest()[:8], 16) % 20 == 0]
    internal = rng.choice(np.asarray(internal), size=min(500, len(internal)), replace=False)
    train_mask = view.train_spectra_mask()
    for j, st in enumerate(internal):
        rows = ds.spectra_of(int(st))
        if not np.all(train_mask[rows]): raise RuntimeError("fusion internal row outside train_spectra_mask")
        q, _ = h.make_query(int(st), 3, rng, view)
        add_query(h, view, prior, q, f"train_{st}", int(st), "train", "INTERNAL", "full", 0, shortlist,
                  candidates, queries, obs)
    # Exact sampling convention used by Harness.evaluate for max_queries=120, folds=[0].
    for universe in ("full", "pool"):
        for panel in ("HOST", "EXT"):
            qs = view.query_structs[s.panel.to_numpy()[view.query_structs] == panel]
            if len(qs) > 121:
                qs = np.sort(np.random.default_rng(33).choice(qs, size=121, replace=False))
            avail = np.asarray([int(ds.s_query_ok[ds.spectra_of(int(st))].sum()) for st in qs])
            for draw in range(5):
                draw_rng = np.random.default_rng(16_000 + draw)
                ns = draw_counts(len(qs), 3, 16_000 + draw, avail)
                for st, n in zip(qs, ns):
                    q, _ = h.make_query(int(st), int(n), draw_rng, view)
                    qid = f"eval_{universe}_{panel}_{st}_{draw}"
                    add_query(h, view, prior, q, qid, int(st), "eval", panel, universe, draw, shortlist,
                              candidates, queries, obs)
    cdf, qdf, odf = pd.DataFrame(candidates), pd.DataFrame(queries), pd.DataFrame(obs)
    cdf.to_parquet(out / "candidates.parquet", index=False)
    qdf.to_parquet(out / "queries.parquet", index=False)
    odf.to_parquet(out / "obs.parquet", index=False)
    recall = {}
    for (split, universe, panel), g in qdf.groupby(["split", "universe", "panel"], sort=False):
        recall[f"{split}:{universe}:{panel}"] = {
            "25": float(g.truth_in_top25.mean()),
            "100": float(g.truth_in_top100.mean()),
            "300": float(g.truth_in_top300.mean()),
        }
    receipt = {"fold": 0, "audit_passed": True, "internal_queries": int((qdf.split == "train").sum()),
               "eval_queries": int((qdf.split == "eval").sum()), "candidate_rows": int(len(cdf)),
               "internal_shortlist_recall": float(qdf[qdf.split == "train"].truth_in_shortlist.mean()),
               "eval_shortlist_recall": float(qdf[qdf.split == "eval"].truth_in_shortlist.mean()),
               "shortlist_recall": recall, "shortlist": shortlist}
    manifest = os.environ.get("FUSION_DATA_MANIFEST", "fusion_data.json")
    (art / "manifests" / manifest).write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == "__main__": main()
