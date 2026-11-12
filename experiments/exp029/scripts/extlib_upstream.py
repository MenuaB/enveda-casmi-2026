"""EXP029 Part B: upstream attribution of takumuhata/casmi26-extlib, which carries no source / library / licence column (the dataset says only "GNPS+MassBank+MoNA merged").

    extlib_upstream.py [--out manifests/extlib_upstream.json] [--workers N]

Every extlib row (precursor m/z, ion mode, up to 128 peaks) is matched against three public reference sets, read as data:
  G  GNPS ALL_GNPS_NO_PROPOGATED.mgf (downloaded 2026-11-12 from external.gnps2.org; its ORGANISM field is the GNPS library, e.g. GNPS-LIBRARY, MASSBANK, MONA, GNPS-NIST14-MATCHES)
  M  samartalwar's MassBank-harmonized spectra.parquet (MassBank records with institution and licence)
  N  MoNA's MSnLib export (local, 2026-10-06)
Candidates: same ion mode (when known), |precursor difference| <= 0.02 Da. Similarity: cosine of square-root intensities over the 30 most intense peaks of each spectrum, each query peak
paired with its nearest reference peak within 0.02 Da. A row is attributed to the best-scoring reference when that cosine is >= .95 with >= 3 matched peaks; otherwise "unattributed".
The GNPS library of the best GNPS match is recorded too, and every library name containing "NIST" is listed with its row count (Rule B1 reads those names).
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
LIBS = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/libs")
EXT = LIBS / "takumuhata__casmi26-extlib"
MB = LIBS / "samartalwar__casmi-2026-spectral-library-massbankharmonized/spectra.parquet"
GNPS = LIBS / "upstream/ALL_GNPS_NO_PROPOGATED.mgf"
MONA = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/mona/MoNA-export-MSnLib-json.zip")
TOP, TOL, PTOL, COS, KMIN = 30, 0.02, 0.02, 0.95, 3


def top_peaks(mz, it) -> tuple[np.ndarray, np.ndarray]:
    mz, it = np.asarray(mz, dtype=np.float64), np.asarray(it, dtype=np.float64)
    ok = (mz > 0) & (it > 0)
    mz, it = mz[ok], it[ok]
    if len(mz) > TOP:
        k = np.argsort(-it, kind="stable")[:TOP]
        mz, it = mz[k], it[k]
    o = np.argsort(mz)
    w = np.sqrt(it[o])
    return mz[o].astype(np.float32), (w / (np.linalg.norm(w) + 1e-12)).astype(np.float32)


def mode_of(text) -> int:
    t = str(text).lower()
    return 1 if t.startswith("p") or "+" in t else (-1 if t.startswith("n") or "-" in t else 0)


def load_gnps(path: Path = GNPS) -> pd.DataFrame:
    rows, cur, peaks = [], {}, []
    with open(path, "r", errors="replace") as f:
        for line in f:
            line = line.strip()
            if line == "BEGIN IONS":
                cur, peaks = {}, []
            elif line == "END IONS":
                try:
                    pm = float(cur.get("PEPMASS", "0").split()[0])
                except ValueError:
                    pm = 0.0
                if pm > 0 and len(peaks) >= 3:
                    a = np.array(peaks, dtype=np.float64)
                    mz, w = top_peaks(a[:, 0], a[:, 1])
                    rows.append(("G", cur.get("ORGANISM", ""), cur.get("SPECTRUMID", ""), pm, mode_of(cur.get("IONMODE", "")), mz, w))
            elif "=" in line and not line[0].isdigit():
                k, v = line.split("=", 1)
                cur[k] = v
            elif line and (line[0].isdigit()):
                p = line.split()
                if len(p) >= 2:
                    try:
                        peaks.append((float(p[0]), float(p[1])))
                    except ValueError:
                        pass
    return pd.DataFrame(rows, columns=["set", "library", "ref_id", "prec", "mode", "mz", "w"])


def load_massbank() -> pd.DataFrame:
    df = pd.read_parquet(MB, columns=["spectrum_id", "source_institution", "precursor_mz", "ion_mode", "mzs", "intensities"])
    rows = []
    for r in df.itertuples(index=False):
        mz, w = top_peaks(r.mzs, r.intensities)
        if len(mz) >= 3 and r.precursor_mz and r.precursor_mz > 0:
            rows.append(("M", "MassBank:" + str(r.source_institution), str(r.spectrum_id), float(r.precursor_mz), mode_of(r.ion_mode), mz, w))
    return pd.DataFrame(rows, columns=["set", "library", "ref_id", "prec", "mode", "mz", "w"])


def load_mona() -> pd.DataFrame:
    z = zipfile.ZipFile(MONA)
    recs = json.loads(z.read(z.namelist()[0]))
    rows = []
    for r in recs:
        md = {m.get("name"): m.get("value") for m in r.get("metaData", [])}
        try:
            prec = float(md.get("precursor m/z"))
        except (TypeError, ValueError):
            continue
        pk = [p.split(":") for p in str(r.get("spectrum", "")).split()]
        try:
            a = np.array([(float(x), float(y)) for x, y in pk], dtype=np.float64)
        except ValueError:
            continue
        if len(a) < 3:
            continue
        mz, w = top_peaks(a[:, 0], a[:, 1])
        lib = (r.get("library") or {}).get("library", "MoNA")
        rows.append(("N", "MoNA:" + str(lib), str(r.get("id")), prec, mode_of(md.get("ionization mode", "")), mz, w))
    return pd.DataFrame(rows, columns=["set", "library", "ref_id", "prec", "mode", "mz", "w"])


def cosine(qm, qw, rm, rw) -> tuple[float, int]:
    j = np.searchsorted(rm, qm)
    best = np.full(len(qm), -1)
    dist = np.full(len(qm), np.inf)
    for cand in (j - 1, j):
        ok = (cand >= 0) & (cand < len(rm))
        d = np.where(ok, np.abs(rm[np.clip(cand, 0, len(rm) - 1)] - qm), np.inf)
        better = d < dist
        best[better], dist[better] = cand[better], d[better]
    hit = dist <= TOL
    if not hit.any():
        return 0.0, 0
    return float((qw[hit] * rw[best[hit]]).sum()), int(hit.sum())


REF: dict | None = None
PREC: np.ndarray | None = None


def init(path: str) -> None:
    global REF, PREC
    df = pd.read_pickle(path)
    REF = {c: df[c].tolist() for c in ("set", "library", "ref_id", "mode", "mz", "w")}
    PREC = df.prec.to_numpy()


def work(chunk: list) -> list:
    out = []
    for i, prec, mode, mz, w in chunk:
        lo, hi = np.searchsorted(PREC, prec - PTOL), np.searchsorted(PREC, prec + PTOL, side="right")
        best = {}
        for j in range(lo, hi):
            rmode = REF["mode"][j]
            if mode and rmode and rmode != mode:
                continue
            c, k = cosine(mz, w, REF["mz"][j], REF["w"][j])
            s = REF["set"][j]
            if k >= KMIN and c > best.get(s, (0.0,))[0]:
                best[s] = (c, REF["library"][j], REF["ref_id"][j])
        out.append((i, {s: v for s, v in best.items()}))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REPO / "experiments/exp029/manifests/extlib_upstream.json")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("EXP029_WORKERS", 8)))
    ap.add_argument("--cos", type=float, default=COS, help="attribution bar (default .95; a looser bar names the library of near matches)")
    ap.add_argument("--gnps", type=Path, default=GNPS, help="GNPS export (default: ALL_GNPS_NO_PROPOGATED.mgf; ALL_GNPS.mgf adds the propagated libraries)")
    a = ap.parse_args()
    cos_bar = a.cos
    meta = pd.read_parquet(EXT / "ext_meta.parquet", columns=["precursor_mz", "ionization_mode", "adduct", "instrument_type"])
    mz_all = np.load(EXT / "ext_mz.npy", mmap_mode="r")
    in_all = np.load(EXT / "ext_in.npy", mmap_mode="r")
    g, m, n = load_gnps(a.gnps), load_massbank(), load_mona()
    ref = pd.concat([g, m, n], ignore_index=True).sort_values("prec", kind="stable").reset_index(drop=True)
    tmp = LIBS / f"upstream/ref_index_{a.gnps.stem}.pkl"
    ref.to_pickle(tmp)
    sizes = {"GNPS_ALL": len(g), "MassBank_harmonized": len(m), "MoNA_MSnLib": len(n)}
    gnps_libs = Counter(g.library)
    print("reference sets", sizes, flush=True)
    items = []
    for i, r in enumerate(meta.itertuples(index=False)):
        qm, qw = top_peaks(mz_all[i], in_all[i])
        items.append((i, float(r.precursor_mz), mode_of(r.ionization_mode), qm, qw))
    chunks = [items[k:k + 2000] for k in range(0, len(items), 2000)]
    res = {}
    with ProcessPoolExecutor(a.workers, initializer=init, initargs=(str(tmp),)) as ex:
        for done, part in enumerate(ex.map(work, chunks)):
            res.update(dict(part))
            if done % 10 == 0:
                print(f"chunks {done + 1}/{len(chunks)}", flush=True)
    family = Counter()
    by_lib = Counter()
    by_gnps_lib_any = Counter()
    nist_rows = Counter()
    best_cos = []
    for i in range(len(meta)):
        b = res.get(i, {})
        hits = {s: v for s, v in b.items() if v[0] >= cos_bar}
        if "G" in b and b["G"][0] >= cos_bar:
            by_gnps_lib_any[b["G"][1]] += 1
        if not hits:
            family["unattributed"] += 1
            best_cos.append(max([v[0] for v in b.values()], default=0.0))
            continue
        s, (c, lib, rid) = max(hits.items(), key=lambda kv: kv[1][0])
        fam = {"M": "MassBank", "N": "MoNA"}.get(s)
        if s == "G":
            u = lib.upper()
            fam = "MassBank (GNPS mirror)" if "MASSBANK" in u else ("MoNA (GNPS mirror)" if u.startswith("MONA") else "GNPS")
        family[fam] += 1
        by_lib[lib] += 1
        for s2, v in hits.items():
            if "NIST" in str(v[1]).upper():
                nist_rows[v[1]] += 1
    un = np.array(best_cos)
    out = {"reference_sets": sizes, "gnps_mgf": str(a.gnps), "params": dict(top_peaks=TOP, peak_tol_da=TOL, precursor_tol_da=PTOL, cosine_min=a.cos, matched_min=KMIN),
           "rows": len(meta), "upstream_family": dict(family.most_common()), "best_library": dict(by_lib.most_common(80)),
           "gnps_library_of_best_gnps_match": dict(by_gnps_lib_any.most_common(80)),
           "rows_matching_a_library_named_nist": dict(nist_rows), "gnps_libraries_in_reference_set": dict(gnps_libs.most_common()),
           "unattributed_best_cosine_quantiles": {q: float(np.quantile(un, q)) for q in (0.1, 0.5, 0.9)} if len(un) else {},
           "unattributed_by_instrument": dict(Counter(meta.instrument_type.astype(str)[[i for i in range(len(meta)) if not {s: v for s, v in res.get(i, {}).items() if v[0] >= cos_bar}]]).most_common(20)),
           "unattributed_by_adduct": dict(Counter(meta.adduct.astype(str)[[i for i in range(len(meta)) if not {s: v for s, v in res.get(i, {}).items() if v[0] >= cos_bar}]]).most_common(20))}
    a.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: out[k] for k in ("reference_sets", "rows", "upstream_family", "rows_matching_a_library_named_nist")}, indent=1))
    print(json.dumps(out["best_library"], indent=0)[:3000])


if __name__ == "__main__":
    main()
