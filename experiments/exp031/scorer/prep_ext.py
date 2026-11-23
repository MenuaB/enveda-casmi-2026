"""EXP031 scorer: a training cache with molecules the competition's training set does not hold (cache/ext1).

The public kit trains on train.parquet only (`external_paths: []`); its prepare.py has an external-data path that nobody used. This file adds, to our cache of
train.parquet (cache/full, row for row the public bundle's), the spectra of EXTERNAL-ONLY identities from the three reference libraries we already hold:

    1  gnps_full   snapshots/exp031-extlib-gnps-full   (the .505 chain's overlay library: 93 % GNPS MULTIPLEX-SYNTHESIS-LIBRARY)   rows naming NIST left out
    2  massbank    EXP029 snapshots/exp029-massbank    (MassBank, MS2 rows)
    3  gnps_wide   libs/gnps_wide                      (the rest of GNPS's reference libraries, built without NIST libraries by build_gnps_wide.py)

Rules:
  - the competition rows are a byte-identical prefix of every array (peaks, metadata, spectrum order); a molecule of train.parquet keeps exactly its own spectra,
    so the only change for the trainer is that new molecules join the pool (as positives and as hard negatives);
  - identity = the kit's `features.structure` (stereo-stripped tautomer-canonical InChIKey14); an external row whose identity is in train.parquet is skipped;
  - each row goes through the kit's own `peaks` / `metadata` and its duplicate rule (sha256 of identity + model input), first source wins;
  - no NIST: gnps_full rows whose library name contains "nist" are left out (117 rows of GNPS-NIST14-MATCHES); gnps_wide was built without NIST libraries;
  - nothing of the competition's test set is read.
Licences (recorded in data_audit.json): gnps_full is a public Kaggle dataset labelled CC BY-NC-SA 4.0 by its owner (GNPS spectra themselves: CC0); MassBank
records carry their own licences (CC BY / CC BY-SA / CC BY-NC-SA ...); GNPS reference libraries: CC0. A model trained on this cache is flagged non-commercial.

    python prep_ext.py --out .../scorer/cache/ext1 [--workers 8] [--limit 2000]      (--limit: preflight, the first N rows of each source)
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent / "kit"))
from features import metadata, peaks, structure  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
ROOT = D / "CASMI_Experiment_031/scorer"
FULL = ROOT / "cache/full"
PUBLIC_MOL = D / "CASMI_Experiment_030/inputs/n1b_mini/casmi-spectrum-model-v1/molecules.parquet"
GNPS_FULL = D / "CASMI_Experiment_031/snapshots/exp031-extlib-gnps-full"
MASSBANK = D / "CASMI_Experiment_029/snapshots/exp029-massbank/spectra.parquet"
GNPS_WIDE = D / "CASMI_Experiment_031/libs/gnps_wide/exp031_gnps_wide.parquet"
FP_BITS, MAX_PEAKS, MIN_PEAKS = 2048, 96, 3
EV = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*eV\s*$", re.I)
LICENCE = {"gnps_full": "public Kaggle dataset taeyangg4/casmi26-extlib-gnps-full, CC BY-NC-SA 4.0 as stated by its owner (GNPS library spectra: CC0)",
           "massbank": "MassBank records, each under its own licence (CC BY, CC BY-SA, CC BY-NC-SA and others); EXP029 snapshot of a public Kaggle dataset",
           "gnps_wide": "GNPS reference libraries (ALL_GNPS_NO_PROPOGATED export, CC0), libraries naming NIST left out by build_gnps_wide.py"}


def _structures(chunk: list) -> list:
    out = []
    for s in chunk:
        try:
            key, canonical, formula, mass, fp = structure(s, FP_BITS)
            out.append((s, key, canonical, formula, float(mass), np.packbits(fp.astype(np.uint8)).tobytes()))
        except Exception:                               # RDKit raises several types on odd library strings; all mean "no structure"
            out.append((s, None, None, None, None, None))
    return out


def rows_gnps_full(limit: int):
    meta = pd.read_parquet(GNPS_FULL / "ext_meta.parquet")
    mz, it = np.load(GNPS_FULL / "ext_mz.npy", mmap_mode="r"), np.load(GNPS_FULL / "ext_in.npy", mmap_mode="r")
    assert len(meta) == mz.shape[0] == it.shape[0]
    nist = meta.source_library.astype(str).str.contains("nist", case=False, na=False).values
    n = len(meta) if not limit else min(limit, len(meta))
    for i in range(n):
        if nist[i]:
            yield None
            continue
        r = meta.iloc[i]
        yield (str(r.normalized_smiles), np.asarray(mz[i]), np.square(np.asarray(it[i], dtype=np.float32)),      # stored: sqrt(intensity / max)
               float(r.precursor_mz), str(r.adduct), str(r.ionization_mode), None, str(r.source_id))


def rows_massbank(limit: int):
    pf = pq.ParquetFile(MASSBANK)
    seen = 0
    for b in pf.iter_batches(batch_size=4096, columns=["spectrum_id", "smiles", "precursor_mz", "adduct", "ion_mode", "ms_type", "collision_energy", "mzs", "intensities"]):
        for r in b.to_pandas().to_dict("records"):
            seen += 1
            if limit and seen > limit:
                return
            if str(r["ms_type"]).upper() != "MS2" or r["smiles"] is None:
                yield None
                continue
            m = EV.match(str(r["collision_energy"]))                     # a plain "NN eV" only; ramps, NCE and percentages stay unknown
            yield (str(r["smiles"]), r["mzs"], r["intensities"], r["precursor_mz"], str(r["adduct"]), str(r["ion_mode"]), float(m.group(1)) if m else None,
                   str(r["spectrum_id"]))


def rows_gnps_wide(limit: int):
    pf = pq.ParquetFile(GNPS_WIDE)
    seen = 0
    for b in pf.iter_batches(batch_size=4096):
        for r in b.to_pandas().to_dict("records"):
            seen += 1
            if limit and seen > limit:
                return
            if "nist" in str(r["library"]).lower():
                yield None
                continue
            yield (str(r["smiles"]), r["mzs"], r["intensities"], r["precursor_mz"], str(r["adduct"]), str(r["ion_mode"]), None, str(r["spectrum_id"]))


SOURCES = [("gnps_full", rows_gnps_full), ("massbank", rows_massbank), ("gnps_wide", rows_gnps_wide)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    assert not (a.out / "spectra.parquet").exists(), "the cache exists; choose a new folder"
    a.out.mkdir(parents=True, exist_ok=True)

    mol0 = pd.read_parquet(FULL / "molecules.parquet")
    pub = pd.read_parquet(PUBLIC_MOL)
    assert len(mol0) == len(pub) and all((mol0[c].values == pub[c].values).all() for c in ("key", "smiles", "formula", "mass")), "cache/full differs from the public table"
    spec0 = pd.read_parquet(FULL / "spectra.parquet")
    comp = set(mol0.key)
    print(f"competition: {len(mol0)} molecules, {len(spec0)} spectra {time.time()-t0:.0f}s", flush=True)

    # 1. distinct structure strings of the external sources
    uniq: dict = {}
    for name, fn in SOURCES:
        for r in fn(a.limit):
            if r is not None:
                uniq.setdefault(r[0], None)
        print(f"  {name}: distinct strings so far {len(uniq)} {time.time()-t0:.0f}s", flush=True)
    todo = list(uniq)
    chunks = [todo[i:i + 500] for i in range(0, len(todo), 500)]
    cache: dict = {}
    with ProcessPoolExecutor(a.workers) as ex:
        for n, part in enumerate(ex.map(_structures, chunks)):
            for s, key, canonical, formula, mass, packed in part:
                cache[s] = None if key is None else (key, canonical, formula, mass, packed)
            if n % 50 == 0:
                print(f"  structures {min((n+1)*500, len(todo))}/{len(todo)} {time.time()-t0:.0f}s", flush=True)
    print(f"structures done; invalid {sum(v is None for v in cache.values())} {time.time()-t0:.0f}s", flush=True)

    # 2. the kit's row loop over external-only identities
    molecules: dict = {}
    rows: list = []
    seen: set = set()
    stats: dict = {}
    with open(a.out / "ext_peaks.bin", "wb") as px, open(a.out / "ext_metadata.bin", "wb") as mx:
        for si, (name, fn) in enumerate(SOURCES, start=1):
            c: collections.Counter = collections.Counter()
            new_ids: set = set()
            adducts: collections.Counter = collections.Counter()
            for r in fn(a.limit):
                c["input_rows"] += 1
                if r is None:
                    c["left_out_by_rule"] += 1
                    continue
                s, mzs, its, precursor, adduct, mode, ce, sid = r
                st = cache.get(s)
                if st is None:
                    c["invalid_structure"] += 1
                    continue
                key, canonical, formula, mass, packed = st
                if key in comp:
                    c["identity_in_train_parquet"] += 1
                    continue
                try:
                    precursor = float(precursor)
                    if not np.isfinite(precursor) or precursor <= 0:
                        c["invalid_precursor"] += 1
                        continue
                    pk, length = peaks(mzs, its, precursor, MAX_PEAKS)
                    if length < MIN_PEAKS:
                        c["too_few_peaks"] += 1
                        continue
                    mt, ai = metadata(precursor, adduct, mode, ce)
                    digest = hashlib.sha256(key.encode() + pk.astype("<f2").tobytes() + mt.astype("<f4").tobytes() + bytes([ai])).digest()
                    if digest in seen:
                        c["duplicate_model_input"] += 1
                        continue
                    seen.add(digest)
                    if key not in molecules:
                        molecules[key] = (canonical, formula, mass, np.unpackbits(np.frombuffer(packed, dtype=np.uint8))[:FP_BITS])
                    pk.astype("<f2").tofile(px)
                    mt.astype("<f4").tofile(mx)
                    rows.append((key, length, ai, si, "", sid, f"ext:{name}"))
                    c["accepted"] += 1
                    new_ids.add(key)
                    adducts[adduct if ai else "other"] += 1
                except (ValueError, TypeError, OverflowError):
                    c["invalid_spectrum"] += 1
            stats[name] = {"source_index": si, **dict(c), "identities_with_accepted_spectra": len(new_ids), "adducts": dict(adducts.most_common(12)), "licence": LICENCE[name]}
            print(f"  {name}: {json.dumps(stats[name])} {time.time()-t0:.0f}s", flush=True)
    assert rows, "no external row accepted"

    # 3. the joined cache: competition rows first, unchanged
    keys = sorted(comp | set(molecules))
    lookup = {k: i for i, k in enumerate(keys)}
    old = mol0.set_index("key")
    split = dict(zip(pub.key, pub.split))
    mol = pd.DataFrame([(k, old.smiles[k], old.formula[k], float(old.mass[k]), split[k]) if k in comp else (k, *molecules[k][:3], "train") for k in keys],
                       columns=["key", "smiles", "formula", "mass", "split"])
    fp0 = np.load(FULL / "fingerprints.npy", mmap_mode="r")
    fps = np.zeros((len(keys), FP_BITS), np.uint8)
    idx0 = np.array([lookup[k] for k in mol0.key.values])
    fps[idx0] = np.asarray(fp0)
    for k, v in molecules.items():
        fps[lookup[k]] = v[3]
    np.save(a.out / "fingerprints.npy", fps)
    ext = pd.DataFrame(rows, columns=["key", "length", "adduct_id", "source", "original_molecule_id", "original_spectrum_id", "ingest_lib"])
    spec = pd.concat([spec0[list(ext.columns)], ext], ignore_index=True)
    spec["mol_idx"] = spec.key.map(lookup).astype(np.int64)
    spec["split"] = spec.key.map(dict(zip(mol.key, mol.split)))
    assert (spec.source.values[:len(spec0)] == 0).all() and (spec.source.values[len(spec0):] > 0).all()
    for name, width, dt in (("peaks.bin", MAX_PEAKS * 4, "<f2"), ("metadata.bin", 4, "<f4")):
        shutil.copyfile(FULL / name, a.out / name)
        with open(a.out / name, "ab") as dst, open(a.out / f"ext_{name}", "rb") as src:
            shutil.copyfileobj(src, dst, 8 << 20)
        (a.out / f"ext_{name}").unlink()
        assert (a.out / name).stat().st_size == len(spec) * width * np.dtype(dt).itemsize, name
    mol.to_parquet(a.out / "molecules.parquet", index=False)
    spec.to_parquet(a.out / "spectra.parquet", index=False)
    by_mol = spec.groupby("mol_idx").size()
    audit = {"cache": a.out.name, "base": "cache/full (train.parquet, equal to the public v80 run's audit)", "competition_spectra": int(len(spec0)),
             "competition_molecules": int(len(mol0)), "external_spectra": int(len(ext)), "external_only_molecules": int(len(molecules)),
             "spectra": int(len(spec)), "molecules": int(len(mol)), "sources": stats,
             "spectra_per_molecule_median": {"competition": float(by_mol[idx0].median()), "external": float(by_mol[[lookup[k] for k in molecules]].median())},
             "rule": "external rows only for identities absent from train.parquet; competition rows are a byte-identical prefix; no NIST; no test data read",
             "identity": "stereo-stripped tautomer-canonical InChIKey14 (the kit's features.structure, RDKit 2026.03.3)", "limit": a.limit,
             "licence_flag": "non-commercial (competition data CC BY-NC 4.0; gnps_full labelled CC BY-NC-SA 4.0; MassBank records partly NC)",
             "seconds": round(time.time() - t0, 1)}
    (a.out / "data_audit.json").write_text(json.dumps(audit, indent=1) + "\n")
    print(json.dumps(audit, indent=1), flush=True)
    print("PREP_EXT_DONE", flush=True)


if __name__ == "__main__":
    main()
