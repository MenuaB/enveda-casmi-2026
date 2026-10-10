#!/usr/bin/env python3
"""Choose the C3-time PubChem CID cutoff: 300-800 test-like NP queries with spectra that did not exist before it. Writes harness_v1/c3_time_cutoff.json."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, pandas as pd
from casmi_harness import paths, design
from casmi_harness.harness import post_cutoff_mask
S = pd.read_parquet(paths.HARNESS + "/structures.parquet")
U = pd.read_parquet(paths.UNIVERSE + "/universe.parquet", columns=["first_cid", "first_date"]).dropna(subset=["first_cid", "first_date"]).sort_values("first_cid")
U["first_date"] = pd.to_datetime(U.first_date)
cm = U.first_date.cummax().to_numpy(); fc = U.first_cid.to_numpy()
base = S.np_like & S.mass.between(*design.QUERY_MASS) & (S.n_query_spectra > 0)
rows = []
for d in pd.date_range("2019-01-01", "2026-06-01", freq="MS"):
    cid = float(fc[min(np.searchsorted(cm, np.datetime64(d)), len(fc) - 1)])
    info = dict(cutoff_cid=cid, cutoff_date=str(d.date()), cutoff_year=int(d.year))
    n = int((base & post_cutoff_mask(S, info)).sum()); rows.append((d, cid, n))
df = pd.DataFrame(rows, columns=["date", "cid", "n_queries"]); print(df.to_string())
ok = df[(df.n_queries >= 300) & (df.n_queries <= 800) & (df.date >= "2022-10-01")]
pick = ok.iloc[-1] if len(ok) else df.iloc[(df.n_queries - 500).abs().argsort().iloc[0]]   # latest cutoff that still gives 300-800 queries (after LOTUS-frozen date)
info = dict(cutoff_cid=float(pick.cid), cutoff_date=str(pick.date.date()), cutoff_year=int(pick.date.year), n_queries=int(pick.n_queries), within_300_800=bool(300 <= pick.n_queries <= 800),
            note="queries: NP-like, 157-1159 Da, >=1 test-like spectrum, no pre-cutoff PubChem CID and not in COCONUT 2021/2022, LOTUS 2022 or pre-cutoff NPAtlas")
json.dump(info, open(paths.HARNESS + "/c3_time_cutoff.json", "w"), indent=1); print(info)
