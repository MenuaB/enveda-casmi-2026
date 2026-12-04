"""EXP031 SUSPECT: can the GNPS nearest-neighbour suspect library give the analog channel parents it does not find itself? The defining measurement.

Source: Bittremieux et al., "Open access repository-scale propagated nearest neighbor suspect spectral library for untargeted metabolomics" (Nat Commun 2023);
Zenodo 10.5281/zenodo.8282733, `GNPS-SUSPECTLIST.mgf` (729,155,748 bytes, md5 698e692eaeb37696e6521b5f67485414), CC0. 87,916 measured spectra of UNKNOWN
compounds (GNPS living data of 2020-11-17), each named "Suspect related to <reference compound> ... with delta m/z D ... [adduct]". A record carries no
structure: the reference compound is a NAME. Names are resolved against the GNPS reference export already on disk (ALL_GNPS_NO_PROPOGATED.mgf); every GNPS
library whose name contains "nist" is left out there (user rule), so a suspect whose reference is only in such a library stays unresolved and is not used.

The idea under test (an outside note supplied by the user, 12-04): a query that directly matches a suspect's spectrum inherits the suspect's reference as a
parent for the edit rules, a second route to a parent beside the channel's own modified-cosine search. What decides it: on held-out molecules, how often does
that route produce a parent whose edits give the exact structure, and how often is that parent one the channel's own 8 (or 32) parents do not already hold.
A control replaces each matched suspect's parent by the parent of another suspect with the same mass shift.

Panels (structures and spectra of train.parquet only; labels for scoring only; no test data):
  np     the 250 natural products of the host's example library (host instrument); all are in older public libraries too, so by construction few can be suspects
  new    molecules whose only source is the 2024 library `pluskal_ms2`: structures that were not GNPS references when the suspect library was built

    suspect_route.py build   --suspects FILE.mgf --gnps FILE.mgf --module-dir DIR --out DIR
    suspect_route.py measure --index DIR --module-dir DIR --lib-prefix DIR/analog_lib --train FILE --out FILE.json [--new N] [--seed S]

Both MGF files are untrusted downloaded text: read as text only. The pinned analog module is public code, imported from a private copy. CPU, one process.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np
import pandas as pd

ADDUCT_TAIL = re.compile(r"\s+\[?\d*M\s*[+-][A-Za-z0-9+\-]*\]?\d*[+-]?$")
SUSPECT = re.compile(r"^Suspect related to (.*) \(predicted molecular formula: ([^()]*)\) with delta m/z (-?[0-9.]+) \((.*)\) (\[[^\[\]]+\]\d*[+-])$")
PREC_TOL = 0.2          # a suspect's PEPMASS is a rounded consensus value
MIN_COS, MIN_MATCH, TOP_SUSPECTS = 0.70, 6, 8


def norm_name(s: str) -> str:
    s = " ".join(str(s).strip().split())
    for _ in range(3):
        s = ADDUCT_TAIL.sub("", s)
    return s.lower()


def records(path):
    """(header dict, peaks list) per MGF record; text only."""
    head, peaks, on = {}, [], False
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            if line == "BEGIN IONS":
                head, peaks, on = {}, [], True
            elif line == "END IONS":
                if on:
                    yield head, peaks
                on = False
            elif on:
                if "=" in line and not line[:1].isdigit():
                    k, v = line.split("=", 1)
                    head[k] = v
                elif line:
                    t = line.split()
                    if len(t) >= 2:
                        try:
                            peaks.append((float(t[0]), float(t[1])))
                        except ValueError:
                            pass


def use_module(module_dir, work):
    src = Path(work) / "analog_src"
    shutil.copytree(module_dir, src, dirs_exist_ok=True)
    sys.path.insert(0, str(src))
    import analog_core as ac
    return ac


def build(a):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ac = use_module(a.module_dir, out / "_work")
    t0 = time.time()
    # reference names -> structure, from the GNPS export without propagated entries; no NIST-named library
    names, libs, nist = defaultdict(Counter), Counter(), 0
    smi_ok = {}
    with open(a.gnps, "r", encoding="utf-8", errors="replace") as f:
        head = {}
        for line in f:
            if line.startswith("BEGIN IONS"):
                head = {}
            elif line.startswith(("NAME=", "SMILES=", "INCHI=", "ORGANISM=")):
                k, v = line.rstrip("\n").split("=", 1)
                head[k] = v
            elif line.startswith("END IONS"):
                lib = head.get("ORGANISM", "")
                if "nist" in lib.lower():
                    nist += 1
                    continue
                smi = head.get("SMILES", "").strip()
                if smi in ("", "N/A", "n/a", "NA"):
                    continue
                if smi not in smi_ok:
                    m = Chem.MolFromSmiles(smi)
                    smi_ok[smi] = (Chem.MolToInchiKey(m)[:14], Chem.MolToSmiles(m)) if m is not None else None
                if smi_ok[smi] is None:
                    continue
                names[norm_name(head.get("NAME", ""))][smi_ok[smi]] += 1
                libs[lib] += 1
    name_to = {n: c.most_common(1)[0][0] for n, c in names.items() if n}
    ambiguous = sum(1 for c in names.values() if len(c) > 1)
    # suspects
    meta, prec, offs, mzl, itl, bad, dec = [], [], [0], [], [], 0, Counter()
    for head, peaks in records(a.suspects):
        m = SUSPECT.match(head.get("NAME", ""))
        try:
            pm = float(head.get("PEPMASS", "nan").split()[0])
        except ValueError:
            pm = float("nan")
        if m is None or not np.isfinite(pm) or not peaks:
            bad += 1
            continue
        dec[len(head.get("PEPMASS", "").split()[0].partition(".")[2])] += 1
        mz, it = ac.top_peaks([p[0] for p in peaks], [p[1] for p in peaks], pm)
        if len(mz) < 3:
            bad += 1
            continue
        parent = name_to.get(norm_name(m.group(1)))
        meta.append((head.get("SPECTRUMID", ""), m.group(5), head.get("IONMODE", ""), m.group(1), m.group(2), float(m.group(3)), parent[0] if parent else None, parent[1] if parent else None))
        prec.append(pm); mzl.append(mz); itl.append(it); offs.append(offs[-1] + len(mz))
    df = pd.DataFrame(meta, columns=["spectrum_id", "adduct", "ion_mode", "parent_name", "formula", "delta", "parent_key", "parent_smiles"])
    df["precursor"] = prec
    df.to_parquet(out / "suspects.parquet", index=False)
    np.savez(out / "suspects.npz", prec=np.array(prec), off=np.array(offs, np.int64), mz=np.concatenate(mzl), it=np.concatenate(itl))
    rec = {"suspects": int(len(df)), "unreadable_records": bad, "adducts": dict(df.adduct.value_counts().head(12)), "pepmass_decimals": {str(k): int(v) for k, v in sorted(dec.items())},
           "parent_names": int(df.parent_name.nunique()), "suspects_with_a_resolved_parent": int(df.parent_key.notna().sum()), "resolved_parent_structures": int(df.parent_key.nunique()),
           "gnps_reference_records_used": int(sum(libs.values())), "gnps_records_in_nist_named_libraries_left_out": nist, "gnps_names": len(name_to), "gnps_names_with_more_than_one_structure": ambiguous,
           "gnps_libraries": dict(libs.most_common(12)), "source": "10.5281/zenodo.8282733 GNPS-SUSPECTLIST.mgf (CC0)", "seconds": round(time.time() - t0, 1)}
    rec = json.loads(json.dumps(rec, default=int))
    (out / "BUILD.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1), flush=True)


def measure(a):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors, rdMolDescriptors
    RDLogger.DisableLog("rdApp.*")
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    ac = use_module(a.module_dir, out.parent / "_work_measure")
    import analog_gen as ag
    t0 = time.time()
    lib = ac.library_from_npz(a.lib_prefix)
    sidx = {k: i for i, k in enumerate(lib.structs.ik14)}
    sus = pd.read_parquet(Path(a.index) / "suspects.parquet")
    z = np.load(Path(a.index) / "suspects.npz")
    s_prec, s_off, s_mz, s_it = z["prec"], z["off"], z["mz"], z["it"]
    by_adduct = {}
    for ad, idx in sus.groupby("adduct").indices.items():
        idx = np.asarray(idx)
        idx = idx[np.argsort(s_prec[idx])]
        by_adduct[ad] = (idx, s_prec[idx])
    pmass = {}
    for smi in sus.parent_smiles.dropna().unique():
        m = Chem.MolFromSmiles(smi)
        pmass[smi] = Descriptors.ExactMolWt(m) if m is not None else None
    rng = np.random.default_rng(a.seed)
    # control pool: parents of suspects with the same adduct and the same mass shift (to 0.01)
    has = sus[sus.parent_smiles.notna()]
    shift_pool = {k: g.parent_smiles.tolist() for k, g in has.groupby([has.adduct, has.delta.round(2)])}

    cols = ["ingest_lib", "inchikey14", "normalized_smiles", "adduct", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities", "base_peak_intensity"]
    src = pd.read_parquet(Path(a.train).resolve(), columns=["ingest_lib", "inchikey14"])
    libs_of = src.groupby("inchikey14").ingest_lib.agg(lambda x: frozenset(x))
    new_keys = sorted(libs_of.index[libs_of.map(lambda s: s == frozenset({"pluskal_ms2"}))])
    pick = set(rng.choice(new_keys, size=min(a.new, len(new_keys)), replace=False)) if a.new else set()
    del src
    tr = pd.read_parquet(Path(a.train).resolve(), columns=cols, filters=[("ingest_lib", "in", ["enveda-np-examples", "pluskal_ms2"])])
    tr = tr[(tr.ingest_lib == "enveda-np-examples") | tr.inchikey14.isin(pick)].sort_values("base_peak_intensity", ascending=False)
    ac.TOP_NEIGHBOURS = 32
    gen_cache = {}

    def products(smi, delta):
        """Keys of the structures the public edit rules make from this parent at this mass shift."""
        k = (smi, round(delta, 3))
        if k not in gen_cache:
            keys = set()
            for path in ag.edit_paths(delta, 0.006):
                for s in ag.generate(smi, path):
                    kk = ac.ik14(s)
                    if kk:
                        keys.add(kk)
            gen_cache[k] = keys
            if len(gen_cache) > 50000:
                gen_cache.clear()
        return gen_cache[k]

    rows = []
    groups = list(tr.groupby(["ingest_lib", "inchikey14"], sort=False))
    for n, ((panel, key), g) in enumerate(groups):
        row = {"panel": "np" if panel == "enveda-np-examples" else "new", "key": key}
        try:
            smi = g.normalized_smiles.iloc[0]
            mol = Chem.MolFromSmiles(smi)
            tkey, tform = ac.ik14(smi), rdMolDescriptors.CalcMolFormula(mol)
            q = []
            for r in g.itertuples(index=False):
                m, i = ac.top_peaks(r.ms2_mzs, r.ms2_normalized_intensities, r.precursor_mz)
                if len(m) >= 3:
                    q.append((r.adduct, float(r.precursor_mz), m, i))
            q = q[:ac.MAX_QUERY_SPECTRA]
            ex = sidx.get(key, -1)
            # the channel's own parents (structure masked), and the first of them whose edits give the structure
            nb = ac.neighbours(lib, q, exclude_struct=ex) if q else []
            own_keys = [lib.structs.ik14[int(p[0])] for p in nb]
            first = None
            for k, p in enumerate(nb):
                if tkey in products(lib.structs.smiles[int(p[0])], float(p[3])):
                    first = k + 1
                    break
            row.update({"scans": len(q), "own_parents": len(nb), "own_first_reaching_parent": first})
            # suspects that the query matches directly
            best = {}
            for ad, p, qm, qi in q:
                if ad not in by_adduct or ad not in ac.ADDUCT_MASS:
                    continue
                idx, precs = by_adduct[ad]
                lo, hi = np.searchsorted(precs, [p - PREC_TOL, p + PREC_TOL])
                for j in idx[lo:hi]:
                    sc, nm = ac.modcos(qm, qi, s_mz[s_off[j]:s_off[j + 1]], s_it[s_off[j]:s_off[j + 1]], 0.0, ac.FRAG_TOL)
                    if nm >= MIN_MATCH and sc >= MIN_COS and sc > best.get(int(j), (0,))[0]:
                        best[int(j)] = (float(sc), int(nm), p - ac.ADDUCT_MASS[ad], ad)
            top = sorted(best.items(), key=lambda kv: -kv[1][0])[:TOP_SUSPECTS]
            row.update({"suspect_matches": len(top), "best_suspect_cos": top[0][1][0] if top else None,
                        "suspect_formula_equals": int(sum(sus.formula.iat[j] == tform for j, _ in top)), "suspects_with_parent": 0,
                        "suspect_reach": False, "suspect_reach_parent_not_in_own_8": False, "suspect_reach_parent_not_in_own_32": False, "control_reach": False,
                        "suspect_parents_not_in_own_32": 0})
            for j, (sc, nm, mt, ad) in top:
                ps, pk = sus.parent_smiles.iat[j], sus.parent_key.iat[j]
                if ps is None or pmass.get(ps) is None or pk == tkey:
                    continue
                row["suspects_with_parent"] += 1
                row["suspect_parents_not_in_own_32"] += int(pk not in own_keys)
                if tkey in products(ps, mt - pmass[ps]):
                    row["suspect_reach"] = True
                    row["suspect_reach_parent_not_in_own_8"] |= pk not in own_keys[:8]
                    row["suspect_reach_parent_not_in_own_32"] |= pk not in own_keys
                pool = shift_pool.get((ad, round(float(sus.delta.iat[j]), 2)), [])
                if pool:
                    cs = pool[int(rng.integers(len(pool)))]
                    if pmass.get(cs) is not None and ac.ik14(cs) != tkey and tkey in products(cs, mt - pmass[cs]):
                        row["control_reach"] = True
        except Exception as e:  # noqa: BLE001 - one molecule must not stop the measurement
            row["error"] = repr(e)[:200]
        rows.append(row)
        if (n + 1) % 100 == 0:
            print(f"{n + 1}/{len(groups)} molecules, {time.time() - t0:.0f}s", flush=True)
    d = pd.DataFrame(rows)
    d.to_parquet(out.with_suffix(".parquet"), index=False)
    rec = {"suspects": int(len(sus)), "suspects_with_a_resolved_parent": int(sus.parent_smiles.notna().sum()), "thresholds": {"precursor_da": PREC_TOL, "cosine": MIN_COS, "matched_peaks": MIN_MATCH, "suspects_kept": TOP_SUSPECTS},
           "panels": {}, "seconds": round(time.time() - t0, 1)}
    for panel, g in d.groupby("panel"):
        ok = g[g.error.isna()] if "error" in g else g
        f = ok.own_first_reaching_parent
        rec["panels"][panel] = {
            "molecules": int(len(g)), "errors": int(len(g) - len(ok)),
            "own_channel": {"with_a_parent": int((ok.own_parents > 0).sum()), "reached_by_parents_1_8": int((f <= 8).sum()), "reached_only_by_parents_9_32": int((f > 8).sum())},
            "suspect_route": {"with_a_matching_suspect": int((ok.suspect_matches > 0).sum()), "with_a_matching_suspect_of_the_same_formula": int((ok.suspect_formula_equals > 0).sum()),
                              "with_a_matching_suspect_that_has_a_parent": int((ok.suspects_with_parent > 0).sum()), "with_a_suspect_parent_outside_the_own_32": int((ok.suspect_parents_not_in_own_32 > 0).sum()),
                              "reached": int(ok.suspect_reach.sum()), "reached_and_not_by_own_parents_1_8": int((ok.suspect_reach & ~(f <= 8)).sum()),
                              "reached_and_not_by_own_parents_1_32": int((ok.suspect_reach & f.isna()).sum()),
                              "reached_through_a_parent_outside_the_own_8": int(ok.suspect_reach_parent_not_in_own_8.sum()), "control_reached": int(ok.control_reach.sum())}}
    out.write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "measure"])
    ap.add_argument("--suspects"); ap.add_argument("--gnps"); ap.add_argument("--module-dir", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--index"); ap.add_argument("--lib-prefix"); ap.add_argument("--train")
    ap.add_argument("--new", type=int, default=800); ap.add_argument("--seed", type=int, default=31)
    a = ap.parse_args()
    (build if a.cmd == "build" else measure)(a)


if __name__ == "__main__":
    main()
