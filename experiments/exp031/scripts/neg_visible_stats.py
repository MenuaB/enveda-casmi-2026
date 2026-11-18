"""EXP031: how many of N1b's visible lists would a "reference spectrum does not match" rule touch? No labels are read.

For every visible molecule and each of its first K candidates (N1b's own visible lists, the fixture), the references of the candidate's own structure
(InChIKey14) are collected from the competition's training table and from the overlay's libraries (same ion mode, precursor within the overlay's 10 ppm window of
one of the molecule's spectra), and the best overlay cosine is kept. The script prints, per rank band, how many candidates have references at all and how their
best cosine is distributed, and how many lists a demotion rule would change. It answers "is this a no-op" (a slot check); it does not judge the idea.

    python neg_visible_stats.py --out .../neg_visible.json
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from rdkit import Chem, RDLogger

from neg_evidence_stats import calc_cosine, load_refs

RDLogger.DisableLog("rdApp.*")
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
COMP = D / "CASMI_Experiment_030/inputs/n1b_visible/competitions/enveda-CASMI26-molecule-id-mass-spectra"
FIX = D / "CASMI_Experiment_030/package/n1b/fixture_n1b/fixture_N1B.csv"
BANDS = ((0.0, 0.1), (0.1, 0.3), (0.3, 0.5), (0.5, 0.8), (0.8, 1.01))


def key14(smi: str) -> str:
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return ""
    try:
        return Chem.MolToInchiKey(m)[:14]
    except Exception:
        return ""


def band(c: float) -> str:
    for lo, hi in BANDS:
        if lo <= c < hi:
            return f"{lo:.1f}-{min(hi, 1.0):.1f}"
    return "?"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=25)
    ap.add_argument("--test", type=Path, default=COMP / "test.parquet", help="the query table the lists belong to")
    ap.add_argument("--lists", type=Path, default=FIX, help="a submission-format file with real visible lists (the N1b fixture is a one-structure dummy)")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    t0 = time.time()
    te = pd.read_parquet(a.test)
    queries: dict[str, list] = {}
    for r in te.itertuples(index=False):
        m, it, p = np.asarray(r.ms2_mzs, dtype=np.float64), np.asarray(r.ms2_normalized_intensities, dtype=np.float64), float(r.precursor_mz)
        ok = (m > 0) & (it > 0) & (m <= p + 0.5)
        m, it = m[ok], it[ok]
        o = np.argsort(m)
        queries.setdefault(str(r.molecule_id), []).append((m[o], it[o], p, 1 if "pos" in str(r.ionization_mode).lower() else -1))
    sub = pd.read_csv(a.lists, dtype=str, keep_default_na=False)
    lists = {mid: [s for s in smi.split(";") if s][: a.k] for mid, smi in zip(sub.molecule_id, sub.smiles)}
    keys = {mid: [key14(s) for s in ls] for mid, ls in lists.items()}
    wanted = {k for ks in keys.values() for k in ks if k}
    print(f"lists {len(lists)} candidate structures {len(wanted)} {time.time()-t0:.0f}s", flush=True)

    # the training table: rows of a wanted structure, by row group (spectra are read only for those rows)
    pf = pq.ParquetFile(COMP / "train.parquet")
    tr_refs: dict[str, list] = {}
    n_rows = 0
    for g in range(pf.metadata.num_row_groups):
        head = pf.read_row_group(g, columns=["inchikey14", "ionization_mode", "precursor_mz", "ingest_lib"]).to_pandas()
        idx = np.flatnonzero(head.inchikey14.isin(wanted).values)
        if not len(idx):
            continue
        spec = pf.read_row_group(g, columns=["ms2_mzs", "ms2_normalized_intensities"]).take(idx).to_pandas()
        for i, (mz, it) in zip(idx, zip(spec.ms2_mzs, spec.ms2_normalized_intensities)):
            m, v = np.asarray(mz, dtype=np.float64), np.asarray(it, dtype=np.float64)
            ok = (m > 0) & (v > 0)
            m, v = m[ok], v[ok]
            if len(m) < 3:
                continue
            o = np.argsort(m)
            h = head.iloc[i]
            tr_refs.setdefault(h.inchikey14, []).append((1 if "pos" in str(h.ionization_mode).lower() else -1, float(h.precursor_mz), m[o], v[o], "T:" + str(h.ingest_lib)))
            n_rows += 1
    print(f"training spectra of candidate structures {n_rows} ({len(tr_refs)} structures) {time.time()-t0:.0f}s", flush=True)
    lib_refs: dict[str, list] = {}
    for mode, prec, m, v, k, src in load_refs():
        if k in wanted:
            lib_refs.setdefault(k, []).append((mode, prec, m, v, src))
    print(f"library spectra of candidate structures {sum(map(len, lib_refs.values()))} ({len(lib_refs)} structures) {time.time()-t0:.0f}s", flush=True)

    def best(mid: str, k: str, pool: dict) -> tuple[float, int, str] | None:
        """Best cosine between the molecule's spectra and the structure's references at the same precursor and mode; None when there is no such reference."""
        out = None
        for qm, qi, qp, qmode in queries.get(mid, []):
            tol = qp * 10e-6 + 0.002
            for mode, prec, m, v, src in pool.get(k, ()):
                if mode != qmode or abs(prec - qp) > tol:
                    continue
                cos, n = calc_cosine(qm, qi, m, v)
                if out is None or cos > out[0]:
                    out = (cos, n, src)
        return out

    rows = []
    for mid, ks in keys.items():
        for rank, k in enumerate(ks, 1):
            if not k:
                continue
            bt, bl = best(mid, k, tr_refs), best(mid, k, lib_refs)
            if bt is None and bl is None:
                continue
            both = max([b for b in (bt, bl) if b is not None], key=lambda b: b[0])
            rows.append(dict(mid=mid, rank=rank, train=None if bt is None else round(bt[0], 4), lib=None if bl is None else round(bl[0], 4), best=round(both[0], 4), src=both[2]))
    df = pd.DataFrame(rows, columns=["mid", "rank", "train", "lib", "best", "src"])
    res: dict = {"lists_file": str(a.lists), "lists": len(lists), "k": a.k, "candidates_with_a_reference": len(df), "seconds": round(time.time() - t0, 1)}
    for name, lo, hi in (("rank1", 1, 1), ("rank2-5", 2, 5), ("rank6-10", 6, 10), ("rank11-25", 11, 25)):
        d = df[(df["rank"] >= lo) & (df["rank"] <= hi)]
        res[name] = {"with_reference": len(d), "with_training_reference": int(d.train.notna().sum()), "with_library_reference": int(d.lib.notna().sum()),
                     "best_cosine": dict(sorted(Counter(band(c) for c in d.best).items())), "source_of_best": dict(Counter(s.split(":")[0] + ":" + s.split(":")[-1] for s in d.src).most_common(6))}
    for t in (0.2, 0.3, 0.5):
        bad = df[df.best < t]
        r1 = set(bad[bad["rank"] == 1].mid)
        top5 = set(bad[bad["rank"] <= 5].mid)
        res[f"rule_below_{t}"] = {"contradicted_candidates": len(bad), "lists_with_contradicted_rank1": len(r1), "lists_with_a_contradicted_candidate_in_top5": len(top5),
                                  "lists_with_any": int(bad.mid.nunique())}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out.with_suffix(".csv"), index=False)
    a.out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1), flush=True)


if __name__ == "__main__":
    main()
