"""EXP028 A3/A4: the MIST-ours training index, the identity table, and the evaluation sets (G-ABS, G-NPX, G-MSG, G-HOLD).

    build_prep.py        (CPU job, harness venv; reads prep/exclusions.json written by build_exclusions.py)

Training rows (data tree `prep/`):
  train_index.parquet   one row per usable training spectrum: src (0 train.parquet, 1 MassSpecGym), row (row of train.parquet / of MassSpecGym1.5.tsv),
                        pidx (row of packed_v1 meta; -1 for MassSpecGym), key (official InChIKey14), adduct, ion (MIST ion type), formula, precursor_mz,
                        instrument_class (harness class), identity (index into identities.parquet)
  identities.parquet    key, smiles (stereo-free), formula
  drops.json            how many candidate rows each rule removed
Evaluation sets (data tree `evalsets/<set>/`: test.parquet in competition format, labels.parquet, strata.parquet; labels are never read by model code):
  g_abs   EXP027 ABS (97 query molecules, 59 identities, 282 spectra)       g_npx  EXP027 NPX (250 molecules, 1,184 spectra)
  g_msg   803 MassSpecGym test-fold molecules (seed 28, one spectrum each)  g_hold 2,000 identities of scaffold fold 0 (seed 28, one spectrum each)
Rules (DECISIONS 2, 6, 7): MIST ion vocabulary = positive ION_LST only; harmonised adduct not flagged bad; not in-source-fragment flagged; the spectrum's formula
equals the structure's formula; official key and shipped key14 outside prep/exclusions.json `all`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F401,F403
from casmi_harness import identity  # noqa: E402

POS_ION = {"[M+H]+", "[M+Na]+", "[M+K]+", "[M-H2O+H]+", "[M+NH4]+", "[M]+", "[M-2H2O+H]+"}
ELEMENTS = {"C", "H", "As", "B", "Br", "Cl", "Co", "F", "Fe", "I", "K", "N", "Na", "O", "P", "S", "Se", "Si"}   # mist.utils.VALID_ELEMENTS
MSG_ADDUCTS = {"[M+H]+", "[M+Na]+"}
TEST_COLS = ["molecule_id", "spectrum_id", "ms2_mzs", "ms2_normalized_intensities", "base_peak_intensity", "adduct", "ionization_mode", "instrument_type",
             "precursor_mz", "collision_energy_orig", "collision_energy_ev", "collision_energy_orig_units"]
EVAL = D28 / "evalsets"


def valid_formula(f) -> bool:
    import re
    if not isinstance(f, str) or not f:
        return False
    return all(e in ELEMENTS for e, _ in re.findall(r"([A-Z][a-z]?)(\d*)", f)) and "+" not in f and "-" not in f and "." not in f


def stereo_free(smi: str):
    from rdkit import Chem
    m = Chem.MolFromSmiles(smi)
    return Chem.MolToSmiles(m, isomericSmiles=False) if m is not None else None


def comp_format(rows: pd.DataFrame, mid: pd.Series) -> pd.DataFrame:
    out = pd.DataFrame({"molecule_id": mid.values, "spectrum_id": rows["spectrum_id"].values, "ms2_mzs": rows["ms2_mzs"].values,
                        "ms2_normalized_intensities": rows["ms2_normalized_intensities"].values,
                        "base_peak_intensity": rows["base_peak_intensity"].values, "adduct": rows["adduct"].values,
                        "ionization_mode": rows["ionization_mode"].values, "instrument_type": rows["instrument_type"].values,
                        "precursor_mz": rows["precursor_mz"].values, "collision_energy_orig": rows["collision_energy_orig"].values,
                        "collision_energy_ev": rows["collision_energy_ev"].values, "collision_energy_orig_units": rows["collision_energy_orig_units"].values})
    return out[TEST_COLS]


def main():
    identity.require_official_rdkit()
    PREP.mkdir(parents=True, exist_ok=True)
    ex = json.loads((PREP / "exclusions.json").read_text())
    E_all, E_eval = set(ex["all"]), set(ex["eval_only"])
    hold_seed = set(ex["seeds"]["HOLD_FOLD"])
    drops: dict = {}

    # ----------------------------------------------------------------------------------- train.parquet rows
    meta = pd.read_parquet(PACKED_META, columns=["spec_id", "official_key", "formula", "polarity", "adduct", "instrument_class", "precursor_mz",
                                                 "flag_adduct_bad", "flag_isf", "flag_dup_conflict", "shipped_key14"])
    meta["pidx"] = np.arange(len(meta))
    t = meta[meta.spec_id.str.startswith("train:")].copy()
    t["row"] = t.spec_id.str.slice(6).astype(np.int64)
    st = pd.read_parquet(STRUCTS, columns=["key", "smiles", "formula", "fold_scaffold"]).drop_duplicates("key").set_index("key")
    n0 = len(t)
    drops["train_rows"] = n0
    t = t[t.adduct.isin(POS_ION | {"[M+H3N+H]+"})]; drops["not_positive_ion_vocab"] = n0 - len(t); n1 = len(t)
    t = t[~t.flag_adduct_bad.fillna(False)]; drops["flag_adduct_bad"] = n1 - len(t); n1 = len(t)
    t = t[~t.flag_isf.fillna(False)]; drops["flag_isf"] = n1 - len(t); n1 = len(t)
    t = t[t.formula.map(valid_formula)]; drops["invalid_formula_or_element"] = n1 - len(t); n1 = len(t)
    t = t[t.official_key.isin(st.index)]; drops["key_not_in_structures"] = n1 - len(t); n1 = len(t)
    sf = st.formula.reindex(t.official_key).to_numpy()
    t = t[(sf == t.formula.to_numpy())]; drops["formula_differs_from_structure"] = n1 - len(t); n1 = len(t)
    ex_mask = t.official_key.isin(E_all) | t.shipped_key14.isin(E_all)
    drops["excluded_identity_all"] = int(ex_mask.sum())
    # G-HOLD candidates: fold 0 rows that clear the evaluation exclusions (everything but the hold fold itself)
    fold = st.fold_scaffold.reindex(t.official_key).to_numpy()
    hold_mask = (fold == 0) & ~(t.official_key.isin(E_eval) | t.shipped_key14.isin(E_eval)).to_numpy()
    hold_cand = t[hold_mask].copy()
    drops["hold_fold_candidate_rows"] = int(len(hold_cand))
    t = t[~ex_mask]
    t["src"] = 0
    t["ion"] = t.adduct.replace({"[M+NH4]+": "[M+H3N+H]+", "[M-2H2O+H]+": "[M-H4O2+H]+"})
    t["smiles"] = st.smiles.reindex(t.official_key).to_numpy()
    tr_cols = ["src", "row", "pidx", "official_key", "adduct", "ion", "formula", "precursor_mz", "instrument_class", "smiles"]
    train_rows = t.rename(columns={})[tr_cols]

    # ----------------------------------------------------------------------------------- MassSpecGym train-fold rows
    msg = pd.read_csv(MSG_TSV, sep="\t", usecols=["identifier", "mzs", "intensities", "smiles", "formula", "precursor_mz", "adduct", "instrument_type", "fold"])
    msg["row"] = np.arange(len(msg))
    keys = pd.read_parquet(PREP / "msg_keys.parquet").drop_duplicates("smiles").set_index("smiles")
    msg["official_key"] = keys.okey.reindex(msg.smiles).to_numpy()
    msg["ikey14"] = keys.ikey14.reindex(msg.smiles).to_numpy()
    m0 = len(msg)
    drops["msg_rows"] = m0
    mt = msg[(msg.fold == "train") & msg.adduct.isin(MSG_ADDUCTS) & msg.official_key.notna() & msg.formula.map(valid_formula)].copy()
    drops["msg_not_train_fold_or_adduct_or_key"] = m0 - len(mt)
    mex = mt.official_key.isin(E_all) | mt.ikey14.isin(E_all)
    drops["msg_train_excluded_identity"] = int(mex.sum())
    mt = mt[~mex]
    mt["src"], mt["pidx"], mt["ion"] = 1, -1, mt.adduct
    mt["instrument_class"] = mt.instrument_type.str.lower().replace({"orbitrap": "Orbitrap", "qtof": "QTOF"})
    mt["smiles"] = mt.smiles.map(stereo_free)
    mt = mt[mt.smiles.notna()]
    msg_rows = mt[tr_cols]

    allr = pd.concat([train_rows, msg_rows], ignore_index=True)
    ident = allr.groupby("official_key", sort=True).agg(smiles=("smiles", "first"), formula=("formula", "first")).reset_index().rename(columns={"official_key": "key"})
    ident["identity"] = np.arange(len(ident))
    allr["identity"] = ident.set_index("key").identity.reindex(allr.official_key).to_numpy()
    allr = allr.rename(columns={"official_key": "key"}).drop(columns=["smiles"])
    allr.to_parquet(PREP / "train_index.parquet", index=False)
    ident.to_parquet(PREP / "identities.parquet", index=False)
    drops["train_index_rows"] = int(len(allr))
    drops["train_index_rows_by_src"] = allr.src.value_counts().to_dict()
    drops["train_index_identities"] = int(len(ident))
    drops["train_index_by_ion"] = allr.ion.value_counts().to_dict()
    drops["train_index_by_instrument"] = allr.instrument_class.value_counts().to_dict()

    # ----------------------------------------------------------------------------------- G-ABS / G-NPX (EXP027 fixtures, read-only copies)
    for name, sub, filt in (("g_abs", "cat2abs", "ABS"), ("g_npx", "npx", "NPX")):
        out = EVAL / name
        out.mkdir(parents=True, exist_ok=True)
        strata = pd.read_parquet(PROXY27 / sub / "strata.parquet")
        mids = set(strata.loc[strata.set == filt, "molecule_id"])
        test = pd.read_parquet(PROXY27 / sub / "test.parquet")
        test = test[test.molecule_id.isin(mids)].reset_index(drop=True)
        labels = pd.read_parquet(PROXY27 / sub / "labels.parquet")
        labels = labels[labels.molecule_id.isin(mids)].reset_index(drop=True)
        strata = strata[strata.molecule_id.isin(mids)].reset_index(drop=True)
        test.to_parquet(out / "test.parquet", index=False)
        labels.to_parquet(out / "labels.parquet", index=False)
        strata.to_parquet(out / "strata.parquet", index=False)
        write_json(out / "manifest.json", {"source": str(PROXY27 / sub), "molecules": len(mids), "spectra": len(test), "identities": int(labels.truth_key.nunique()),
                                           "source_sha256": {f: sha256(PROXY27 / sub / f) for f in ("test.parquet", "labels.parquet", "strata.parquet")},
                                           "adduct_mix": test.adduct.value_counts().to_dict()})
        print(name, len(mids), len(test), labels.truth_key.nunique(), flush=True)

    # ----------------------------------------------------------------------------------- G-MSG
    rng = np.random.default_rng(SEED)
    mtest = msg[(msg.fold == "test") & msg.official_key.notna()].copy()
    ukeys = np.array(sorted(mtest.official_key.unique()))
    pick = set(rng.choice(ukeys, size=803, replace=False).tolist())
    g = mtest[mtest.official_key.isin(pick)].sort_values("row", kind="mergesort").drop_duplicates("official_key", keep="first")
    mz = [np.array([float(x) for x in s.split(",")]) for s in g.mzs]
    it = [np.array([float(x) for x in s.split(",")]) for s in g.intensities]
    rows = pd.DataFrame({"spectrum_id": g.identifier.values, "ms2_mzs": [list(a) for a in mz], "ms2_normalized_intensities": [list(b / b.max()) for b in it],
                         "base_peak_intensity": [float(b.max()) for b in it], "adduct": g.adduct.values, "ionization_mode": "positive",
                         "instrument_type": g.instrument_type.values, "precursor_mz": g.precursor_mz.values, "collision_energy_orig": "", "collision_energy_ev": [[] for _ in range(len(g))],
                         "collision_energy_orig_units": "unknown"})
    # MassSpecGym 1.5 carries collision_energy as a number; keep it in the competition columns
    ce = pd.read_csv(MSG_TSV, sep="\t", usecols=["collision_energy"]).collision_energy.reindex(g.row).to_numpy()
    rows["collision_energy_orig"] = [f"{c}" for c in ce]
    rows["collision_energy_ev"] = [[float(c)] if np.isfinite(c) else [] for c in ce]
    rows["collision_energy_orig_units"] = "eV"
    mid = pd.Series([f"msg_{i:04d}" for i in range(len(g))])
    out = EVAL / "g_msg"
    out.mkdir(parents=True, exist_ok=True)
    comp_format(rows, mid).to_parquet(out / "test.parquet", index=False)
    pd.DataFrame({"molecule_id": mid.values, "truth_key": g.official_key.values, "truth_smiles": g.smiles.values, "formula": g.formula.values,
                  "mass": np.nan, "msg_identifier": g.identifier.values, "msg_row": g.row.values}).to_parquet(out / "labels.parquet", index=False)
    pd.DataFrame({"molecule_id": mid.values, "n_spectra": 1, "adduct": g.adduct.values}).to_parquet(out / "strata.parquet", index=False)
    write_json(out / "manifest.json", {"molecules": len(g), "spectra": len(g), "seed": SEED, "test_molecules_available": int(len(ukeys)), "msg_tsv_sha256": sha256(MSG_TSV)})
    print("g_msg", len(g), flush=True)

    # ----------------------------------------------------------------------------------- G-HOLD
    hold_cand = hold_cand[hold_cand.adduct.isin(POS_ION | {"[M+H3N+H]+"})]
    hk = np.array(sorted(hold_cand.official_key.unique()))
    sel = rng.choice(hk, size=min(2000, len(hk)), replace=False)
    chosen = []
    for k, grp in hold_cand[hold_cand.official_key.isin(set(sel))].groupby("official_key", sort=True):
        chosen.append(grp.iloc[int(rng.integers(len(grp)))])
    hc = pd.DataFrame(chosen).sort_values("row")
    full = pq.ParquetFile(str(TRAIN_PARQUET)).read(columns=["ms2_mzs", "ms2_normalized_intensities", "base_peak_intensity", "adduct", "ionization_mode", "instrument_type",
                                                          "precursor_mz", "collision_energy_orig", "collision_energy_ev", "collision_energy_orig_units"])
    tbl = full.take(hc.row.to_numpy()).to_pandas()
    tbl["spectrum_id"] = [f"train:{r}" for r in hc.row]
    mid = pd.Series([f"hold_{i:04d}" for i in range(len(hc))])
    out = EVAL / "g_hold"
    out.mkdir(parents=True, exist_ok=True)
    comp_format(tbl, mid).to_parquet(out / "test.parquet", index=False)
    smi = st.smiles.reindex(hc.official_key).to_numpy()
    pd.DataFrame({"molecule_id": mid.values, "truth_key": hc.official_key.values, "truth_smiles": smi, "formula": hc.formula.values, "mass": np.nan,
                  "train_row": hc.row.values}).to_parquet(out / "labels.parquet", index=False)
    pd.DataFrame({"molecule_id": mid.values, "n_spectra": 1, "adduct": hc.adduct.values, "instrument_class": hc.instrument_class.values}).to_parquet(out / "strata.parquet", index=False)
    write_json(out / "manifest.json", {"molecules": len(hc), "spectra": len(hc), "seed": SEED, "fold": "harness fold_scaffold == 0, outside prep/exclusions.json eval_only",
                                      "candidates_rows": drops["hold_fold_candidate_rows"], "candidate_identities": int(len(hk))})
    drops["g_hold"] = {"molecules": int(len(hc)), "adduct": hc.adduct.value_counts().to_dict(), "instrument": hc.instrument_class.value_counts().to_dict()}
    print("g_hold", len(hc), flush=True)
    write_json(MAN / "prep_drops.json", drops)
    write_json(PREP / "drops.json", drops)
    print(json.dumps(drops, indent=1, default=str))


if __name__ == "__main__":
    main()
