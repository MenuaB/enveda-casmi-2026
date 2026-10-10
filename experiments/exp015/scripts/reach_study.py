#!/usr/bin/env python3
"""Class-3 reachability (PLAN F). usage: reach_study.py MODE SHARD NSHARDS   MODE in {c3time, c3del}
For each query: retro-parents at 1 and 2 edit steps, official-key lookup in the (regime-appropriate) universe.
Output: harness_v1/reach/{mode}_{shard}.parquet with per-query results."""
import os, sys, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, pandas as pd
from casmi_harness import paths, edits, design
from casmi_harness.identity import official_key
from casmi_harness.harness import post_cutoff_universe_mask, C3_CUTOFF_FILE

MAX_P1, MAX_P2 = 400, 6000
mode, shard, nsh = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
out = paths.HARNESS + "/reach"; os.makedirs(out, exist_ok=True)
qs = pd.read_parquet(paths.HARNESS + f"/reach_queries_{mode}.parquet")        # key, smiles, formula, mass, np_seed_ok?
qs = qs.iloc[shard::nsh]
U = pd.read_parquet(paths.UNIVERSE + "/universe.parquet", columns=["key", "in_coconut_2021", "in_coconut_2022", "in_lotus_2022", "in_npatlas", "npatlas_year", "first_cid", "in_coconut_2026"])
if mode == "c3time":
    info = json.load(open(C3_CUTOFF_FILE)); keep = ~post_cutoff_universe_mask(type("X", (), {"df": U})(), info)
    nseed = keep & (U.in_coconut_2021 | U.in_coconut_2022 | U.in_lotus_2022 | U.in_npatlas).to_numpy()
else:                       # c3del: whole modern universe minus the truth itself
    keep = np.ones(len(U), dtype=bool); nseed = (U.in_coconut_2026 | U.in_lotus_2022 | U.in_npatlas).to_numpy()
ukeys = np.sort(U.key.to_numpy()[keep].astype("S14")); nkeys = np.sort(U.key.to_numpy()[nseed].astype("S14"))
def has(arr, k):
    b = k.encode(); i = np.searchsorted(arr, b); return i < len(arr) and arr[i] == b
rows = []
t0 = time.time()
for r in qs.itertuples():
    p1 = edits.retro_parents(r.smiles); k1 = {}
    for s, e in list(p1.items())[:MAX_P1]:
        k = official_key(s)
        if k and k != r.key: k1.setdefault(k, (s, e))
    hit1 = [(k, e) for k, (s, e) in k1.items() if has(ukeys, k) and (mode != "c3del" or k != r.key)]
    hit1_np = [e for k, (s, e) in k1.items() if has(nkeys, k)]
    hit2, hit2_np = [], []
    if not hit1:
        seen = set(k1); n2 = 0
        for k, (s, e) in list(k1.items())[:MAX_P1]:
            for s2, e2 in edits.retro_parents(s).items():
                if n2 >= MAX_P2: break
                k2 = official_key(s2); n2 += 1
                if k2 and k2 != r.key and k2 not in seen:
                    seen.add(k2)
                    if has(ukeys, k2): hit2.append((e, e2))
                    if has(nkeys, k2): hit2_np.append((e, e2))
    rows.append(dict(key=r.key, n_parents1=len(k1), reach1=bool(hit1), reach1_np=bool(hit1_np), reach2=bool(hit1 or hit2), reach2_np=bool(hit1_np or hit2_np),
                     edits1="|".join(sorted({e for _, e in hit1})), edits2="|".join(sorted({"+".join(x) for x in hit2}))[:300]))
pd.DataFrame(rows).to_parquet(out + f"/{mode}_{shard:03d}.parquet"); print("done", mode, shard, len(rows), f"{time.time()-t0:.0f}s")
