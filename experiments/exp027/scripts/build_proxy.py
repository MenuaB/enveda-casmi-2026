"""EXP027 Part Q: build the proxy fixtures (PLAN.md section 2, Q1-Q3). Labels stay in separate files and are never mounted.

    build_proxy.py sets    NPX + CAT2/ABS fixtures (test.parquet, sample_submission.csv, labels*.parquet, strata.parquet, manifest.json)
    build_proxy.py train   proxy/npx/competition_train/train.parquet = train.parquet minus the 1,184 enveda-np-examples rows

NPX   = the 250 molecules of the train library `enveda-np-examples` (1,184 timsTOF spectra, rows 2,538,424..2,539,607 = the last rows of train.parquet).
        Queries are those spectra; the mounted train for the NPX run drops them. Their spectra from riken / gnps / massbank / mona / pluskal / msdial / drug_plus /
        masaryk stay (class 1: identity known, matched across instruments). Learned layers (sanpier, fpnet-full1, fold-safe FPNet) saw these identities.
CAT2  = SHADOW `pool_coconut` (112) + BENCH `POOL` (112): identities absent from train.parquet (class 2).
ABS   = SHADOW `absent` (38) + BENCH `ABSENT` (59): identities no system can score (class 3).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from casmi_harness import identity  # noqa: E402
from casmi_harness.design import h32  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
TRAIN = D / "CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet"
VISIBLE = D / "CASMI_Experiment_017/kaggle_served_competition"
SHADOW = D / "CASMI_Experiment_018/shadow_v1"
BENCH = D / "CASMI_Experiment_019/bench_v1"
OUT = D / "CASMI_Experiment_027/proxy"
SEED = 27
NPX_LIB = "enveda-np-examples"
TEST_COLS = ["molecule_id", "spectrum_id", "ms2_mzs", "ms2_normalized_intensities", "base_peak_intensity", "adduct", "ionization_mode", "instrument_type",
             "precursor_mz", "collision_energy_orig", "collision_energy_ev", "collision_energy_orig_units"]
CORE = {"[M+H]+", "[M-H]-"}
VISIBLE_ADDUCTS = {"[M+CH2O2-H]-", "[M+Cl]-", "[M+H]+", "[M+K]+", "[M+NH4]+", "[M+Na]+", "[M-H]-"}


def sample_submission(path: Path, mol_ids) -> None:
    pd.DataFrame({"molecule_id": list(mol_ids), "smiles": ["CCO;" * 24 + "CCO"] * len(list(mol_ids))}).to_csv(path, index=False)


def adduct_group(a: set) -> str:
    return "core" if a & CORE else ("v7_other" if a & VISIBLE_ADDUCTS else "waterloss_only")


def finish(out: Path, test: pd.DataFrame, labels: pd.DataFrame, labels_spec: pd.DataFrame, strata: pd.DataFrame, manifest: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    test = test.copy()
    test["_o1"] = test.molecule_id.map(lambda m: h32(f"{SEED}:order:{m}"))
    test["_o2"] = test.spectrum_id.map(lambda m: h32(f"{SEED}:sorder:{m}"))
    test = test.sort_values(["_o1", "_o2"]).drop(columns=["_o1", "_o2"]).reset_index(drop=True)
    assert list(test.columns) == TEST_COLS, list(test.columns)
    test.to_parquet(out / "test.parquet", index=False)
    mol_order = list(dict.fromkeys(test.molecule_id))
    sample_submission(out / "sample_submission.csv", mol_order)
    labels.to_parquet(out / "labels.parquet", index=False)
    labels_spec.to_parquet(out / "labels_spectra.parquet", index=False)
    strata["n_spectra"] = strata.molecule_id.map(test.groupby("molecule_id").size())
    ad = test.groupby("molecule_id").adduct.agg(set)
    strata["adduct_group"] = strata.molecule_id.map(ad).map(adduct_group)
    strata["adducts"] = strata.molecule_id.map(ad).map(lambda a: "|".join(sorted(a)))
    strata.to_parquet(out / "strata.parquet", index=False)
    manifest.update(molecules=len(mol_order), spectra=len(test), adduct_mix=test.adduct.value_counts(normalize=True).round(4).to_dict(),
                    adduct_group=strata.adduct_group.value_counts().to_dict(), instrument_mix=test.instrument_type.value_counts().to_dict(),
                    polarity_mix=test.ionization_mode.value_counts().to_dict(), spectra_per_molecule_mean=round(float(strata.n_spectra.mean()), 3))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str))


def used_ids() -> tuple[set, set]:
    mids, sids = set(), set()
    for p in (VISIBLE, SHADOW, BENCH):
        t = pd.read_parquet(p / "test.parquet", columns=["molecule_id", "spectrum_id"])
        mids |= set(t.molecule_id)
        sids |= set(t.spectrum_id)
    return mids, sids


def build_cat2_abs() -> dict:
    sh_s, be_s = pd.read_parquet(SHADOW / "strata.parquet"), pd.read_parquet(BENCH / "strata.parquet")
    sh_t, be_t = pd.read_parquet(SHADOW / "test.parquet"), pd.read_parquet(BENCH / "test.parquet")
    sh_l, be_l = pd.read_parquet(SHADOW / "labels.parquet"), pd.read_parquet(BENCH / "labels.parquet")
    sh_ls, be_ls = pd.read_parquet(SHADOW / "labels_spectra.parquet"), pd.read_parquet(BENCH / "labels_spectra.parquet")
    parts = [("CAT2", "SHADOW", sh_s[sh_s.stratum_truth == "pool_coconut"], sh_t, sh_l, sh_ls),
             ("CAT2", "BENCH", be_s[be_s.stratum == "POOL"], be_t, be_l, be_ls),
             ("ABS", "SHADOW", sh_s[sh_s.stratum_truth == "absent"], sh_t, sh_l, sh_ls),
             ("ABS", "BENCH", be_s[be_s.stratum == "ABSENT"], be_t, be_l, be_ls)]
    tests, labs, lspecs, strata = [], [], [], []
    for pset, origin, st, t, l, ls in parts:
        ids = set(st.molecule_id)
        tests.append(t[t.molecule_id.isin(ids)])
        lab = l[l.molecule_id.isin(ids)].copy()
        labs.append(lab)
        lsp = ls[ls.molecule_id.isin(ids)].copy()
        lspecs.append(lsp.assign(origin=origin))
        keep = st[["molecule_id", "np_like", "np_db_member", "np_likeness", "in_pubchem", "in_coconut_2026", "in_pipeline_pool", "scaffold"]].copy()
        keep["set"], keep["origin"] = pset, origin
        keep["truth_key"] = keep.molecule_id.map(lab.set_index("molecule_id").truth_key)
        strata.append(keep)
    test = pd.concat(tests, ignore_index=True)
    labels = pd.concat(labs, ignore_index=True)
    labels_spec = pd.concat(lspecs, ignore_index=True)
    strata = pd.concat(strata, ignore_index=True)
    problems = []
    if labels.molecule_id.duplicated().any():
        problems.append("molecule id collision between SHADOW and BENCH")
    # SHADOW and BENCH select the same identities (EXP027 DECISIONS 12): one identity can appear as a timsTOF query (SHADOW) and an Orbitrap query (BENCH).
    # Both stay as separate queries (different molecule ids and spectra); `cluster` = truth_key is the unit the bootstrap must resample. A key may never sit in CAT2 and ABS.
    strata["cluster"] = strata.truth_key
    cross = set(strata[strata.set == "CAT2"].truth_key) & set(strata[strata.set == "ABS"].truth_key)
    if cross:
        problems.append(f"{len(cross)} truth keys in both CAT2 and ABS")
    within = labels.assign(set=labels.molecule_id.map(strata.set_index("molecule_id").set)).groupby(["set", "truth_key"]).size()
    if (within > 2).any():
        problems.append("a truth key appears more than twice within a set")
    if test.spectrum_id.duplicated().any():
        problems.append("spectrum id collision")
    n_ids = {s: int(strata[strata.set == s].molecule_id.nunique()) for s in ("CAT2", "ABS")}
    n_clusters = {s: int(strata[strata.set == s].truth_key.nunique()) for s in ("CAT2", "ABS")}
    manifest = {"sets": n_ids, "independent_identities": n_clusters, "origins": strata.groupby(["set", "origin"]).size().rename("n").reset_index().to_dict("records"),
                "problems": problems, "sources": {"SHADOW": str(SHADOW), "BENCH": str(BENCH)}}
    if problems:
        raise RuntimeError(problems)
    finish(OUT / "cat2abs", test, labels, labels_spec, strata, manifest)
    return manifest


def build_npx() -> dict:
    identity.require_official_rdkit()
    tb = pq.read_table(TRAIN)
    lib = tb["ingest_lib"].to_numpy(zero_copy_only=False)
    rows = np.where(lib == NPX_LIB)[0]
    n_all = tb.num_rows
    contiguous_tail = bool(rows.min() == n_all - len(rows) and rows.max() == n_all - 1 and len(rows) == rows.max() - rows.min() + 1)
    q = tb.take(pa.array(rows)).to_pandas()
    uniq = sorted(q.normalized_smiles.unique())
    key_of = {s: identity.official_key(s) for s in uniq}
    q["official_key"] = q.normalized_smiles.map(key_of)
    bad = int(q.official_key.isna().sum())
    if bad:
        raise RuntimeError(f"{bad} NPX spectra without an official key")
    mids_used, sids_used = used_ids()
    ids = {}
    for k in sorted(q.official_key.unique()):
        mid = "m_" + hashlib.sha256(f"exp027-npx:{SEED}:{k}".encode()).hexdigest()[:6]
        if mid in mids_used or mid in ids.values():
            raise RuntimeError(f"molecule id collision {mid}")
        ids[k] = mid
    q["molecule_id"] = q.official_key.map(ids)
    q["train_row"] = rows
    q["spectrum_id"] = ["s_" + hashlib.sha256(f"exp027-npx:{SEED}:{r}".encode()).hexdigest()[:8] for r in rows]
    if set(q.spectrum_id) & sids_used or q.spectrum_id.duplicated().any():
        raise RuntimeError("spectrum id collision")
    test = q[TEST_COLS].copy()
    lab_rows = q.groupby("molecule_id").agg(truth_key=("official_key", "first"), truth_smiles=("normalized_smiles", "first"),
                                            formula=("molecular_formula", "first")).reset_index()
    lab_rows["mass"] = lab_rows.truth_smiles.map(lambda s: identity.mol_props(s)[1])
    labels_spec = q[["molecule_id", "spectrum_id", "train_row", "ingest_lib"]].rename(columns={"train_row": "store_spec_id"})
    # library presence of the same molecules in other train libraries (identity by official key of the train row's SMILES is not available for 2.5M rows; shipped inchikey14 is used here and flagged)
    others = tb.select(["ingest_lib", "inchikey14"]).to_pandas()
    mine = set(q.inchikey14)
    o = others[(others.ingest_lib != NPX_LIB) & others.inchikey14.isin(mine)]
    per_lib = o.groupby("ingest_lib").size().to_dict()
    has_other = q.groupby("molecule_id").inchikey14.first().isin(set(o.inchikey14))
    strata = lab_rows[["molecule_id", "truth_key"]].copy()
    strata["set"], strata["origin"] = "NPX", "train/enveda-np-examples"
    mol_ik = q.groupby("molecule_id").inchikey14.first()
    strata["other_lib_spectra"] = strata.molecule_id.map(mol_ik).map(o.groupby("inchikey14").size()).fillna(0).astype(int)
    manifest = {"npx_lib": NPX_LIB, "rows": [int(rows.min()), int(rows.max())], "n_rows": int(len(rows)), "contiguous_tail_of_train": contiguous_tail,
                "train_rows_total": int(n_all), "filtered_train_rows": int(n_all - len(rows)), "molecules": int(len(lab_rows)),
                "molecules_with_other_library_spectra": int(has_other.sum()), "other_library_rows_by_lib": {k: int(v) for k, v in per_lib.items()},
                "other_library_identity_by": "shipped inchikey14 (listing only; the 250 official keys are what the labels file holds)",
                "byte_identical_peak_lists_outside_npx": "0 (checked 2026-11-02: signature (n_peaks, sum mz, sum intensity) over rows before the tail, no match)",
                "source": str(TRAIN)}
    if not contiguous_tail:
        raise RuntimeError("NPX rows are not the contiguous tail of train.parquet; use the blanking path")
    finish(OUT / "npx", test, lab_rows, labels_spec, strata, manifest)
    return manifest


def build_filtered_train() -> dict:
    out = OUT / "npx" / "competition_train"
    out.mkdir(parents=True, exist_ok=True)
    pf = pq.ParquetFile(TRAIN)
    n_all = pf.metadata.num_rows
    lib = pq.read_table(TRAIN, columns=["ingest_lib"])["ingest_lib"].to_numpy(zero_copy_only=False)
    rows = np.where(lib == NPX_LIB)[0]
    keep = int(rows.min())
    assert keep == n_all - len(rows)
    writer = None
    written = 0
    for g in range(pf.num_row_groups):
        t = pf.read_row_group(g)
        take = min(t.num_rows, keep - written)
        if take <= 0:
            break
        if take < t.num_rows:
            t = t.slice(0, take)
        if writer is None:
            writer = pq.ParquetWriter(out / "train.parquet", pf.schema_arrow, compression="zstd")
        writer.write_table(t)
        written += t.num_rows
    writer.close()
    chk = pq.ParquetFile(out / "train.parquet")
    res = {"rows": chk.metadata.num_rows, "expected": keep, "ok": bool(chk.metadata.num_rows == keep), "path": str(out / "train.parquet"),
           "row_groups": chk.num_row_groups, "sha256": hashlib.sha256((out / "train.parquet").read_bytes()).hexdigest()}
    (out / "filtered_train_manifest.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["sets", "train"])
    a = ap.parse_args()
    if a.part == "sets":
        print(json.dumps({"cat2abs": build_cat2_abs(), "npx": build_npx()}, indent=1, default=str))
    else:
        print(json.dumps(build_filtered_train(), indent=1))
