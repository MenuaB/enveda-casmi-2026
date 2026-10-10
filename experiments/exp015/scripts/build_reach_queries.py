#!/usr/bin/env python3
"""Query sets for the reachability study: c3time (all C3-time queries), c3del (mass-matched deleted-answer controls), c3abs (absent from PubChem)."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, pandas as pd
from casmi_harness import paths, design
from casmi_harness.harness import post_cutoff_mask
S = pd.read_parquet(paths.HARNESS + "/structures.parquet"); info = json.load(open(paths.HARNESS + "/c3_time_cutoff.json"))
base = S.np_like & S.mass.between(*design.QUERY_MASS) & (S.n_query_spectra > 0)
post = post_cutoff_mask(S, info)
t = S[base & post]
# controls: dated before the cutoff, NP-database members (known answers deleted), mass-matched 1:1 to c3time by nearest unused mass bin
pool = S[base & ~post & S.first_cid.notna() & S.np_db_member.astype(bool)]
rng = np.random.default_rng(0); bins = np.linspace(150, 1160, 22)
ctrl = []
for lo, hi in zip(bins[:-1], bins[1:]):
    n = int(t.mass.between(lo, hi).sum()); p = pool[pool.mass.between(lo, hi)]
    ctrl.append(p.sample(min(n, len(p)), random_state=int(lo)) if n else p.iloc[:0])
ctrl = pd.concat(ctrl)
absn = S[base & S.first_cid.isna() & ~S.in_pubchem.fillna(False).astype(bool)].sample(350, random_state=1)
cols = ["key", "smiles", "formula", "mass"]
for name, d in (("c3time", t), ("c3del", ctrl), ("c3abs", absn)):
    d[cols].to_parquet(paths.HARNESS + f"/reach_queries_{name}.parquet"); print(name, len(d), "median mass", d.mass.median())
print("c3time sources:", t.sources.str.split("|").explode().value_counts().head(6).to_dict(), "panels", t.panel.value_counts().to_dict())
