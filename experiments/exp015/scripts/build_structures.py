#!/usr/bin/env python3
"""Per-structure table for structures with spectra: NP-likeness, Murcko generic scaffold, folds, NP-like flag, panels' source tags.
Runs on a CPU node. Output: harness_v1/structures.parquet"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
import numpy as np, pandas as pd
from multiprocessing import Pool
from casmi_harness import paths
from casmi_harness.identity import murcko_generic_key
from rdkit import Chem, RDConfig, RDLogger
import os as _os
RDLogger.DisableLog("rdApp.*")
sys.path.append(_os.path.join(RDConfig.RDContribDir, "NP_Score")); import npscorer
_fs = npscorer.readNPModel()
def f(smi):
    mol = Chem.MolFromSmiles(smi)
    if mol is None: return (None, None)
    try: sc = npscorer.scoreMol(mol, _fs)
    except Exception: sc = None
    return (sc, murcko_generic_key(smi))
if __name__ == "__main__":
    out = paths.HARNESS; os.makedirs(out, exist_ok=True)
    pk = pd.read_parquet(__import__("casmi_harness.packed",fromlist=["x"]).PACKED + "/meta.parquet", columns=["official_key", "source", "instrument_class", "polarity", "adduct", "flag_adduct_bad", "flag_isf", "adduct_alt", "spec_id", "precursor_mz"])
    uni = pd.read_parquet(paths.UNIVERSE + "/universe.parquet", columns=["key", "smiles", "formula", "mass", "n_frag", "first_cid", "first_date", "pmid", "patent", "sid", "in_coconut_2026", "in_coconut_2022", "in_coconut_2021", "in_lotus_2022", "in_npatlas", "npatlas_year", "in_pubchemlite", "in_pubchem"])
    keys = pk.official_key.dropna().unique()
    st = pd.DataFrame({"key": keys}).merge(uni, on="key", how="left")
    with Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 16))) as p:
        r = p.map(f, st.smiles.fillna("").tolist(), chunksize=500)
    st["np_likeness"] = [x[0] for x in r]; st["scaffold"] = [x[1] for x in r]
    g = pk.groupby("official_key")
    st = st.merge(pd.DataFrame({"n_spectra": g.size(), "n_sources": g.source.nunique(), "sources": g.source.agg(lambda s: "|".join(sorted(set(s)))),
                                "has_timstof": g.instrument_class.agg(lambda s: (s == "timsTOF").any()),
                                "is_np_examples": g.source.agg(lambda s: s.str.contains("np-examples").any())}).reset_index().rename(columns={"official_key": "key"}), on="key")
    st.to_parquet(out + "/structures_raw.parquet"); print(len(st))
