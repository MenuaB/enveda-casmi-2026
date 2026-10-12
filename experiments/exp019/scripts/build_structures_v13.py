#!/usr/bin/env python3
"""EXP019 A0: harness v1.3 structures_raw.parquet over packed_v2 (EXP015's build_structures.py, incremental).

Structures already in harness_v1/structures_raw.parquet keep their universe columns, NP-likeness and scaffold; only the NEW official keys
(MoNA / GNPS) are looked up in the 94M-structure universe and scored. A new key absent from the universe is in no database we hold: every
database flag False, smiles / formula / mass from the spectra store. Spectrum aggregates (n_spectra, sources, ...) are recomputed over packed_v2.
Then run experiments/exp015/scripts/finalize_structures.py with CASMI_PACKED=<packed_v2> CASMI_HARNESS=<harness_v1.3> (v1.3 query flags).
"""
from __future__ import annotations

import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import pandas as pd
import pyarrow.dataset as ds

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from rdkit import Chem, RDConfig, RDLogger  # noqa: E402

from casmi_harness import paths  # noqa: E402
from casmi_harness.identity import murcko_generic_key  # noqa: E402

RDLogger.DisableLog("rdApp.*")
sys.path.append(os.path.join(RDConfig.RDContribDir, "NP_Score"))
import npscorer  # noqa: E402

_fs = npscorer.readNPModel()
D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
UNI_COLS = ["key", "smiles", "formula", "mass", "n_frag", "first_cid", "first_date", "pmid", "patent", "sid", "in_coconut_2026", "in_coconut_2022",
            "in_coconut_2021", "in_lotus_2022", "in_npatlas", "npatlas_year", "in_pubchemlite", "in_pubchem"]
BOOL = ["in_coconut_2026", "in_coconut_2022", "in_coconut_2021", "in_lotus_2022", "in_npatlas", "in_pubchemlite", "in_pubchem"]


def f(smi):
    mol = Chem.MolFromSmiles(smi)
    if mol is None:
        return (None, None)
    try:
        sc = npscorer.scoreMol(mol, _fs)
    except Exception:
        sc = None
    return (sc, murcko_generic_key(smi))


def main():
    out = Path(os.environ.get("CASMI_HARNESS", D19 / "harness_v1.3"))
    out.mkdir(parents=True, exist_ok=True)
    meta = pd.read_parquet(D19 / "packed_v2/meta.parquet", columns=["official_key", "source", "instrument_class", "spec_id"])
    keys_all = set(meta.official_key.dropna().unique())
    raw1 = pd.read_parquet(Path(paths.ART) / "harness_v1/structures_raw.parquet")
    keep = raw1[raw1.key.isin(keys_all)].drop(columns=["n_spectra", "n_sources", "sources", "has_timstof", "is_np_examples"])
    new_keys = sorted(keys_all - set(raw1.key))
    print("keys in packed_v2", len(keys_all), "old", len(keep), "new", len(new_keys), flush=True)
    # store attributes of the new keys (stripped smiles, formula, mass) from the new shards
    import pyarrow.parquet as pq
    store = []
    for fn in ("mona_msnlib", "mona_casmi2012", "mona_casmi2016", "gnps"):
        t = pq.read_table(D19 / "spectra_v2" / f"{fn}.parquet", columns=["official_key", "smiles", "formula", "neutral_mass"]).to_pandas()
        store.append(t[t.official_key.isin(new_keys)].drop_duplicates("official_key"))
    store = pd.concat(store).drop_duplicates("official_key").rename(columns={"official_key": "key", "neutral_mass": "mass_store", "smiles": "smiles_store", "formula": "formula_store"})
    dataset = ds.dataset(Path(paths.ART) / "universe_v1/universe.parquet")
    uni = dataset.to_table(columns=UNI_COLS, filter=ds.field("key").isin(new_keys)).to_pandas()
    new = pd.DataFrame({"key": new_keys}).merge(uni, on="key", how="left").merge(store, on="key", how="left")
    in_uni = new["smiles"].notna()
    new["in_universe"] = in_uni
    new["smiles"] = new.smiles.fillna(new.smiles_store)
    new["formula"] = new.formula.fillna(new.formula_store)
    new["mass"] = new.mass.fillna(new.mass_store)
    new["n_frag"] = new.n_frag.fillna(new.smiles.str.count(r"\.") + 1)
    for c in BOOL:
        new[c] = new[c].fillna(False).astype(bool)
    new = new.drop(columns=["smiles_store", "formula_store", "mass_store"])
    with Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 8))) as p:
        r = p.map(f, new.smiles.fillna("").tolist(), chunksize=500)
    new["np_likeness"] = [x[0] for x in r]
    new["scaffold"] = [x[1] for x in r]
    st = pd.concat([keep, new.drop(columns=["in_universe"])], ignore_index=True)
    g = meta.dropna(subset=["official_key"]).groupby("official_key")
    agg = pd.DataFrame({"n_spectra": g.size(), "n_sources": g.source.nunique(), "sources": g.source.agg(lambda s: "|".join(sorted(set(s)))),
                        "has_timstof": g.instrument_class.agg(lambda s: (s == "timsTOF").any()),
                        "is_np_examples": g.source.agg(lambda s: s.str.contains("np-examples").any())}).reset_index().rename(columns={"official_key": "key"})
    st = st.merge(agg, on="key", how="inner")
    st.to_parquet(out / "structures_raw.parquet")
    new[["key", "in_universe"]].to_parquet(out / "new_keys_in_universe.parquet")
    rep = {"structures": int(len(st)), "old_reused": int(len(keep)), "new": int(len(new)), "new_in_universe": int(in_uni.sum()),
           "new_absent_from_universe": int((~in_uni).sum()), "new_in_pubchem": int(new.in_pubchem.sum()), "new_in_coconut_2026": int(new.in_coconut_2026.sum())}
    (out / "structures_raw_report.json").write_text(json.dumps(rep, indent=2) + "\n")
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
