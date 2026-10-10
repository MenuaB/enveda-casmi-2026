#!/usr/bin/env python3
"""Approximate graph-edit reach: for each query, the 10 most ECFP4-similar structures in the regime-appropriate NP seed set, then an
MCS-based edit-distance UPPER bound  d = (nA + nB - 2*mcsAtoms) + (bA + bB - 2*mcsBonds)  (heavy atoms + bonds that differ; 2 s MCS timeout).
This bounds, not equals, MCES distance. usage: mces_bound.py MODE   (c3time|c3del|c3abs)"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, pandas as pd
from multiprocessing import Pool
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import AllChem, rdFMCS
from casmi_harness import paths
from casmi_harness.harness import post_cutoff_universe_mask, C3_CUTOFF_FILE
RDLogger.DisableLog("rdApp.*")
mode = sys.argv[1]
qs = pd.read_parquet(paths.HARNESS + f"/reach_queries_{mode}.parquet")
U = pd.read_parquet(paths.UNIVERSE + "/universe.parquet", columns=["key", "smiles", "in_coconut_2021", "in_coconut_2022", "in_lotus_2022", "in_npatlas", "npatlas_year", "first_cid", "in_coconut_2026"])
if mode == "c3time":
    info = json.load(open(C3_CUTOFF_FILE)); keep = ~post_cutoff_universe_mask(type("X", (), {"df": U})(), info)
    seeds = U[keep & (U.in_coconut_2021 | U.in_coconut_2022 | U.in_lotus_2022 | U.in_npatlas).to_numpy()]
else:
    seeds = U[(U.in_coconut_2026 | U.in_lotus_2022 | U.in_npatlas).to_numpy()]
seeds = seeds[~seeds.key.isin(set(qs.key))].reset_index(drop=True)      # a deleted answer is never its own neighbour
def fp(s):
    m = Chem.MolFromSmiles(s); return AllChem.GetMorganFingerprintAsBitVect(m, 2, 2048) if m else None
def bound(args):
    qs_, ns_ = args; a, b = Chem.MolFromSmiles(qs_), Chem.MolFromSmiles(ns_)
    if a is None or b is None: return 999
    r = rdFMCS.FindMCS([a, b], timeout=2, ringMatchesRingOnly=True, completeRingsOnly=False, atomCompare=rdFMCS.AtomCompare.CompareElements, bondCompare=rdFMCS.BondCompare.CompareOrder)
    return (a.GetNumAtoms() + b.GetNumAtoms() - 2 * r.numAtoms) + (a.GetNumBonds() + b.GetNumBonds() - 2 * r.numBonds)
if __name__ == "__main__":
    with Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 8))) as p:
        sf = p.map(fp, seeds.smiles.tolist(), chunksize=2000)
    ok = [i for i, f in enumerate(sf) if f is not None]; sf = [sf[i] for i in ok]; sd = seeds.iloc[ok].reset_index(drop=True)
    jobs, meta = [], []
    for q in qs.itertuples():
        sims = np.array(DataStructs.BulkTanimotoSimilarity(fp(q.smiles), sf)); top = np.argsort(-sims)[:10]
        for t in top: jobs.append((q.smiles, sd.smiles[t])); meta.append((q.key, float(sims[t])))
    with Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 8))) as p:
        d = p.map(bound, jobs, chunksize=4)
    df = pd.DataFrame(meta, columns=["key", "tanimoto"]).assign(bound=d)
    res = df.groupby("key").agg(min_bound=("bound", "min"), max_tanimoto=("tanimoto", "max")).reset_index()
    res.to_parquet(paths.HARNESS + f"/reach/mces_{mode}.parquet"); print(mode, len(res), res.min_bound.describe().to_dict(), {k: float((res.min_bound <= k).mean()) for k in (2, 4, 6, 8, 12)})
