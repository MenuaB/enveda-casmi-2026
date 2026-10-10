#!/usr/bin/env python3
"""Forward search burden for c3time queries: for each edit e, take NP seeds (pre-cutoff COCONUT/LOTUS/NPAtlas) whose formula is F - delta_e,
apply e forward, count distinct products with formula F. usage: reach_burden.py MODE SHARD NSHARDS"""
import os, sys, json, re, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, pandas as pd
from collections import Counter
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolDescriptors
from casmi_harness import paths, edits
from casmi_harness.harness import post_cutoff_universe_mask, C3_CUTOFF_FILE
RDLogger.DisableLog("rdApp.*")
mode, shard, nsh = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
def parse(f): return Counter({el: int(n or 1) for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", f)})
def fmt(c):
    s = ""
    for el in sorted(c, key=lambda e: (e != "C", e != "H", e)) :
        if c[el] > 0: s += el + (str(c[el]) if c[el] > 1 else "")
    return s
qs = pd.read_parquet(paths.HARNESS + f"/reach_queries_{mode}.parquet").iloc[shard::nsh]
U = pd.read_parquet(paths.UNIVERSE + "/universe.parquet", columns=["key", "smiles", "formula", "in_coconut_2021", "in_coconut_2022", "in_lotus_2022", "in_npatlas", "npatlas_year", "first_cid", "in_coconut_2026"])
if mode == "c3time":
    info = json.load(open(C3_CUTOFF_FILE)); keep = ~post_cutoff_universe_mask(type("X", (), {"df": U})(), info)
    seeds = U[keep & (U.in_coconut_2021 | U.in_coconut_2022 | U.in_lotus_2022 | U.in_npatlas).to_numpy()]
else:
    seeds = U[(U.in_coconut_2026 | U.in_lotus_2022 | U.in_npatlas).to_numpy()]
# canonical formula string via our own fmt to match regardless of RDKit's Hill ordering
seeds = seeds.assign(f2=seeds.formula.map(lambda f: fmt(parse(f)))); by_f = seeds.groupby("f2").smiles.apply(list).to_dict()
rows = []; t0 = time.time()
for r in qs.itertuples():
    F = parse(r.formula); per = {}; allp = set()
    for name, (fw, rv, delta) in edits.EDITS.items():
        P = F.copy()
        for el, n in delta.items(): P[el] -= n
        if any(v < 0 for v in P.values()): continue
        bucket = by_f.get(fmt(P), [])[:3000]
        prods = set()
        for s in bucket:
            for p in edits.forward_products(s, {name}, limit=60):
                m = Chem.MolFromSmiles(p)
                if m is not None and parse(rdMolDescriptors.CalcMolFormula(m)) == F: prods.add(p)
        per[name] = len(prods); allp |= prods
    rows.append(dict(key=r.key, burden=len(allp), n_edits_nonzero=sum(1 for v in per.values() if v), per_edit=json.dumps(per), truth_in=r.smiles in allp))
pd.DataFrame(rows).to_parquet(paths.HARNESS + f"/reach/burden_{mode}_{shard:03d}.parquet"); print("done", mode, shard, len(rows), f"{time.time()-t0:.0f}s")
