"""EXP031: is a POOR match to a candidate's own reference spectrum evidence against the candidate?

Measurement for the NEG variants, not a gate. Queries are timsTOF training spectra (ingest_lib enveda-180, the hidden set's instrument); references are the
overlay's three libraries (A extlib, B MassBank-harmonized, C the wider GNPS table). For every sampled training molecule the overlay's own cosine (same function,
same 10 ppm precursor window, same ion mode) is taken against every reference in the window, and the best cosine is kept per reference structure:

  same       references of the molecule's own structure (InChIKey14)      -> how often does the TRUE structure's reference match poorly?
  different  references of another structure at the same precursor mass   -> how often does a WRONG structure's reference match poorly?

A rule "demote a candidate whose own references all match below T" loses a right candidate with P(best < T | same) and removes a wrong one with
P(best < T | different). Pairs with cosine >= .999 are counted apart (the same spectrum in both tables).

    python neg_evidence_stats.py --molecules 4000 --out .../neg_stats.json
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
TRAIN = D / "CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet"
EXT = D / "CASMI_Experiment_030/inputs/n1b_visible/exp029-extlib"
MB = D / "CASMI_Experiment_030/inputs/n1b_visible/exp029-massbank/spectra.parquet"
GW = D / "CASMI_Experiment_031/libs/gnps_wide/exp031_gnps_wide.parquet"
THRESHOLDS = (0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)


def calc_cosine(qm, qi, rm, ri, tol=0.015):
    """The overlay cell's function, unchanged."""
    if len(qm) == 0 or len(rm) == 0:
        return 0.0, 0
    qa, ra = np.sqrt(qi), np.sqrt(ri)
    qa = qa / (np.linalg.norm(qa) + 1e-12)
    ra = ra / (np.linalg.norm(ra) + 1e-12)
    j0 = np.searchsorted(rm, qm - tol, 'left')
    j1 = np.searchsorted(rm, qm + tol, 'right')
    pairs = [(qa[i] * ra[j], i, j) for i in range(len(qm)) for j in range(j0[i], j1[i])]
    if not pairs:
        return 0.0, 0
    pairs.sort(reverse=True)
    ui, uj, s, n = set(), set(), 0.0, 0
    for p, i, j in pairs:
        if i in ui or j in uj:
            continue
        ui.add(i); uj.add(j)
        s += p; n += 1
    return float(s), n


def load_refs() -> list:
    """(mode, precursor, mz, intensity, key14, source) as the overlay cell builds them (>= 3 peaks, sorted by m/z)."""
    refs = []
    meta = pd.read_parquet(EXT / "ext_meta.parquet")
    mz_all, in_all = np.load(EXT / "ext_mz.npy", mmap_mode="r"), np.load(EXT / "ext_in.npy", mmap_mode="r")
    mass = pd.read_parquet(EXT / "ext_mass.parquet")
    if "exact_mass" in mass.columns:        # the overlay cell's own condition (the shipped table has no such column, so no row is dropped)
        meta["exact_mass"] = mass["exact_mass"].values
        meta = meta[meta.exact_mass.notna() & (meta.exact_mass > 0)]
    for idx, row in meta.iterrows():
        m, it = np.asarray(mz_all[idx], dtype=np.float64), np.asarray(in_all[idx], dtype=np.float64)
        ok = (m > 0) & (it > 0)
        m, it = m[ok], it[ok]
        if len(m) < 3:
            continue
        o = np.argsort(m)
        refs.append((1 if "pos" in str(row.ionization_mode).lower() else -1, float(row.precursor_mz), m[o], it[o], str(row.inchikey14), "A"))
    mb = pd.read_parquet(MB, columns=["smiles", "inchikey", "exact_mass", "ion_mode", "mzs", "intensities", "is_casmi_subset"])
    mb = mb[(~mb.is_casmi_subset.astype(bool)) & mb.smiles.notna()]
    for row in mb.itertuples(index=False):
        m, it = np.asarray(row.mzs, dtype=np.float64), np.asarray(row.intensities, dtype=np.float64)
        ok = (m > 0) & (it > 0)
        m, it = m[ok], it[ok]
        if len(m) < 3:
            continue
        mode = 1 if "pos" in str(row.ion_mode).lower() else -1
        o = np.argsort(m)
        refs.append((mode, float(row.exact_mass) + 1.007276 * mode, m[o], it[o], str(row.inchikey or "")[:14], "B"))
    g = pd.read_parquet(GW, columns=["inchikey14", "precursor_mz", "ion_mode", "mzs", "intensities"])
    for row in g.itertuples(index=False):
        m, it = np.asarray(row.mzs, dtype=np.float64), np.asarray(row.intensities, dtype=np.float64)
        if len(m) < 3:
            continue
        refs.append((int(row.ion_mode), float(row.precursor_mz), m, it, str(row.inchikey14), "C"))
    return refs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--molecules", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=31)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    t0 = time.time()
    refs = load_refs()
    order = np.argsort([r[1] for r in refs], kind="stable")
    refs = [refs[i] for i in order]
    prec = np.array([r[1] for r in refs])
    lib_keys = {r[4] for r in refs if r[4]}
    print(f"references {len(refs)} structures {len(lib_keys)} {time.time()-t0:.0f}s", flush=True)

    data = ds.dataset(TRAIN)
    keys = data.to_table(columns=["inchikey14"], filter=ds.field("ingest_lib") == "enveda-180").column("inchikey14").to_pandas()
    uniq = pd.Series(sorted(set(keys)))
    in_lib = uniq[uniq.isin(lib_keys)]
    rng = np.random.default_rng(a.seed)
    pick = set(rng.choice(in_lib.values, size=min(a.molecules, len(in_lib)), replace=False))
    print(f"enveda-180 molecules {len(uniq)}; with a reference of their own structure {len(in_lib)}; sampled {len(pick)}", flush=True)
    tr = data.to_table(columns=["inchikey14", "adduct", "ionization_mode", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities"],
                       filter=(ds.field("ingest_lib") == "enveda-180") & ds.field("inchikey14").isin(list(pick))).to_pandas()
    print(f"query spectra {len(tr)} {time.time()-t0:.0f}s", flush=True)

    same, diff = [], []          # one record per (molecule, reference structure)
    for key, d in tr.groupby("inchikey14", sort=True):
        best = defaultdict(lambda: [-1.0, 0, "", 0])     # reference key -> [best cosine, matched peaks at the best, source, pairs]
        for r in d.itertuples(index=False):
            m, it, p = np.asarray(r.ms2_mzs, dtype=np.float64), np.asarray(r.ms2_normalized_intensities, dtype=np.float64), float(r.precursor_mz)
            ok = (m > 0) & (it > 0) & (m <= p + 0.5)
            m, it = m[ok], it[ok]
            o = np.argsort(m)
            m, it = m[o], it[o]
            if len(m) < 3:
                continue
            mode = 1 if "pos" in str(r.ionization_mode).lower() else -1
            tol = p * 10e-6 + 0.002
            for ri in range(np.searchsorted(prec, p - tol, "left"), np.searchsorted(prec, p + tol, "right")):
                ref = refs[ri]
                if ref[0] != mode or not ref[4]:
                    continue
                cos, n = calc_cosine(m, it, ref[2], ref[3])
                b = best[ref[4]]
                b[3] += 1
                if cos > b[0]:
                    b[0], b[1], b[2] = cos, n, ref[5]
        for rk, (cos, n, src, pairs) in best.items():
            (same if rk == key else diff).append((cos, n, src, pairs))

    def table(rows: list) -> dict:
        c = np.array([r[0] for r in rows]) if rows else np.zeros(0)
        dup = c >= 0.999
        c2 = c[~dup]
        out = {"records": len(rows), "same_spectrum_cos_ge_999": int(dup.sum()), "by_source_of_best": dict(Counter(r[2] for r in rows)),
               "share_below": {str(t): round(float((c2 < t).mean()), 4) if len(c2) else None for t in THRESHOLDS},
               "median": round(float(np.median(c2)), 3) if len(c2) else None}
        for s in "ABC":
            cs = np.array([r[0] for r in rows if r[2] == s and r[0] < 0.999])
            out[f"share_below_source_{s}"] = {"records": len(cs), **{str(t): round(float((cs < t).mean()), 4) for t in (0.1, 0.2, 0.3, 0.5, 0.8)}} if len(cs) else None
        return out

    res = {"molecules_sampled": len(pick), "query_spectra": len(tr), "same": table(same), "different": table(diff), "seconds": round(time.time() - t0, 1)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1), flush=True)


if __name__ == "__main__":
    main()
