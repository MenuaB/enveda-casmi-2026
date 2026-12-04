"""EXP031: a development reading of the site-aware analogue transfer (site_transfer.py) on TRAINING molecules only. CPU, at most 8 workers.

Cases come from our own library build's record of known products (vt_own/v1_aux/pool_hits.npz): a pool structure P whose one-step product B is itself a
pool structure. A case is kept when P and B both have [M+H]+ training spectra and the transform gives at least two distinct same-mass products of P
(the position alternatives of B). The query is a measured spectrum of B, the analogue is P with one of its measured spectra (the one closest to the
query by a site-blind transfer: no label enters that choice), and every alternative is scored. Labels are used for scoring this table only.

    site_dev.py --out DIR [--max-cases N] [--workers 8] [--seed 0]
writes DIR/cases.parquet (one row per case and query spectrum) and DIR/summary.json."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
import pandas as pd

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
TRAIN = D31 / "inputs/vtown_n2vem2_mini/competitions/enveda-CASMI26-molecule-id-mass-spectra/train.parquet"
AUX, CODE = D31 / "vt_own/v1_aux", D31 / "vt_own/code"
sys.path.insert(0, str(Path(__file__).resolve().parent))

_G = {}


def _init():
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")
    sys.path.insert(0, str(CODE))
    from casmi import chem as CH, derive as DV          # our byte-identical copy of the pipeline's transform table
    import site_transfer as ST
    _G.update(CH=CH, DV=DV, ST=ST, pool=frozenset(np.load(AUX / "pool_rawkey.npy").tolist()))


def _blind(ST, a_peaks, q_peaks, delta):
    pred = []
    for mz, i in a_peaks:
        pred.append((mz, i * 0.5))
        pred.append((mz + delta, i * 0.5))
    return ST.cosine(q_peaks, ST.merge_peaks(pred))


def work(task):
    """task = (case id, parent smiles, parent spectra, product raw key, product spectra, transform names). A spectrum = (lib, instrument, peaks)."""
    from rdkit import Chem
    CH, DV, ST = _G["CH"], _G["DV"], _G["ST"]
    cid, psmi, pspec, bkey, bspec, tfs = task
    rows = []
    try:
        pm = Chem.MolFromSmiles(psmi)
        alts = {}
        for t in tfs:
            for m in DV.apply_transform(pm, t):
                s = Chem.MolToSmiles(m)
                k = CH.raw_key(s)
                if k and k not in alts:
                    alts[k] = (s, t)
        if bkey not in alts:
            return [{"case": cid, "status": "truth not regenerated"}]
        from rdkit.Chem import Descriptors
        bm = Descriptors.ExactMolWt(Chem.MolFromSmiles(alts[bkey][0]))
        keys = [k for k, (s, t) in alts.items() if abs(Descriptors.ExactMolWt(Chem.MolFromSmiles(s)) - bm) < 1e-3]
        if len(keys) < 2:
            return [{"case": cid, "status": "one product"}]
        an = ST.Analogue(psmi)
        delta = bm - an.mass
        smis = [alts[k][0] for k in keys]
        for qlib, qins, qpk in bspec:
            a_best = max(pspec, key=lambda sp: _blind(ST, sp[2], qpk, delta))
            res = ST.score_candidates(an, a_best[2], qpk, smis)
            sc = [(-1.0 if r[0] is None else float(r[0])) for r in res]
            ti = keys.index(bkey)
            rows.append({"case": cid, "status": "ok", "tf": alts[bkey][1], "n_alt": len(keys), "truth": ti, "scores": sc,
                         "known": [k.encode() in _G["pool"] or k in _G["pool"] for k in keys], "n_inf": int(res[0][1]), "n_apeaks": len(a_best[2]),
                         "n_qpeaks": len(qpk), "blind": float(_blind(ST, a_best[2], qpk, delta)), "qlib": qlib, "qins": qins, "alib": a_best[0],
                         "n_atoms": an.n, "delta": float(delta)})
    except Exception as e:                      # a case that cannot be built is counted, not hidden
        rows.append({"case": cid, "status": "error: " + type(e).__name__})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-cases", type=int, default=6000)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-atoms", type=int, default=60)
    a = ap.parse_args()
    assert 1 <= a.workers <= 8
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    t0 = time.time()
    import pyarrow.dataset as ds
    import pyarrow.compute as pc
    import site_transfer as ST

    pool = pd.read_parquet(D31 / "moat/pool_flags.parquet", columns=["key", "smiles", "mass"])
    rawkey = np.load(AUX / "pool_rawkey.npy")
    assert len(rawkey) == len(pool)
    z = np.load(AUX / "pool_hits.npz")
    names = json.loads((D31 / "vt_own/v1/vt_tf_names.json").read_text())
    data = ds.dataset(TRAIN)
    head = data.to_table(columns=["inchikey14", "adduct", "ionization_mode"]).to_pandas()
    mh = set(head.loc[(head.adduct == "[M+H]+") & (head.ionization_mode == "positive"), "inchikey14"])
    has = pool.key.isin(mh).to_numpy()
    par, prod, tfm = z["parent"], z["pool_row"], z["tfmask"]
    ok = np.flatnonzero(has[par] & has[prod] & (pool.mass.to_numpy()[par] <= 900.0))
    print(f"[dev] records {len(par)}, both with [M+H]+ spectra {len(ok)}, {time.time() - t0:.0f} s", flush=True)
    rng = np.random.default_rng(a.seed)
    pick = np.sort(rng.choice(ok, size=min(len(ok), a.max_cases), replace=False))
    need = set(pool.key.to_numpy()[par[pick]]) | set(pool.key.to_numpy()[prod[pick]])
    tab = data.to_table(columns=["inchikey14", "ingest_lib", "instrument_type", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities", "num_peaks"],
                        filter=(pc.field("adduct") == "[M+H]+") & (pc.field("ionization_mode") == "positive") & pc.field("inchikey14").isin(sorted(need))).to_pandas()
    print(f"[dev] spectra of {len(need)} identities: {len(tab)} rows, {time.time() - t0:.0f} s", flush=True)
    spec = {}
    for k, g in tab.groupby("inchikey14"):
        g = g.sort_values("num_peaks", ascending=False)
        lst, libs = [], set()
        for r in g.itertuples():
            pk = ST.clean(r.ms2_mzs, r.ms2_normalized_intensities, r.precursor_mz)
            if len(pk) >= 6:
                lst.append((str(r.ingest_lib), str(r.instrument_type), pk))
            if len(lst) >= 12:
                break
        spec[k] = lst
    keyv, smiv = pool.key.to_numpy(), pool.smiles.to_numpy()
    tasks = []
    for i in pick:
        p, b = int(par[i]), int(prod[i])
        ps, bs = spec.get(keyv[p], []), spec.get(keyv[b], [])
        if not ps or not bs:
            continue
        q, libs = [], set()
        for sp in bs:                              # up to two query spectra, from different source libraries
            if sp[0] not in libs:
                libs.add(sp[0])
                q.append(sp)
            if len(q) == 2:
                break
        rk = rawkey[b]
        rk = rk.decode() if isinstance(rk, bytes) else str(rk)
        tasks.append((int(i), smiv[p], ps[:6], rk, q, [names[t] for t in range(len(names)) if int(tfm[i]) >> t & 1]))
    print(f"[dev] cases with usable spectra on both sides: {len(tasks)}", flush=True)
    from multiprocessing import Pool
    rows = []
    with Pool(a.workers, initializer=_init) as pool_:
        for k, r in enumerate(pool_.imap_unordered(work, tasks, chunksize=8)):
            rows.extend(r)
            if k % 500 == 0:
                print(f"[dev] {k} / {len(tasks)} cases, {time.time() - t0:.0f} s", flush=True)
    df = pd.DataFrame(rows)
    df.to_parquet(out / "cases.parquet")
    summ = {"records": int(len(par)), "both_spectra": int(len(ok)), "picked": int(len(pick)), "tasks": len(tasks), "status": df.status.value_counts().to_dict(),
            "seconds": round(time.time() - t0, 1)}
    g = df[df.status == "ok"].copy()
    if len(g):
        def credit(r):
            s, t = np.asarray(r.scores, float), int(r.truth)
            top = s.max()
            return float(s[t] >= top - 1e-9) / float((s >= top - 1e-9).sum())
        g["top1"] = g.apply(credit, axis=1)
        g["chance"] = 1.0 / g.n_alt
        g["margin"] = g.apply(lambda r: float(np.sort(np.asarray(r.scores, float))[-1] - np.sort(np.asarray(r.scores, float))[-2]), axis=1)
        summ.update(rows_ok=int(len(g)), top1=round(float(g.top1.mean()), 4), chance=round(float(g.chance.mean()), 4),
                    by_n={str(n): [int(len(x)), round(float(x.top1.mean()), 3), round(float(x.chance.mean()), 3)] for n, x in g.groupby(g.n_alt.clip(upper=6))},
                    by_margin={str(m): [int((g.margin >= m).sum()), round(float(g.loc[g.margin >= m, "top1"].mean()), 3),
                                        round(float(g.loc[g.margin >= m, "chance"].mean()), 3)] for m in (0.0, 0.01, 0.02, 0.05, 0.1)},
                    by_qlib={str(n): [int(len(x)), round(float(x.top1.mean()), 3), round(float(x.chance.mean()), 3)] for n, x in g.groupby("qlib")},
                    by_tf={str(n): [int(len(x)), round(float(x.top1.mean()), 3), round(float(x.chance.mean()), 3)] for n, x in g.groupby("tf") if len(x) >= 30})
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1), flush=True)


if __name__ == "__main__":
    main()
