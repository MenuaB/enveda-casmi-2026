"""EXP031: the site-aware analogue transfer inside a library MASS WINDOW, on training molecules only (CPU, at most 8 workers).

site_dev.py compares the position alternatives of one parent. This one puts the truth where a novel derivative would stand in the chain: among ALL rows of
our library (vt_own/v1) that share its mass, each row with its own parent. A case is a pool structure B with a [M+H]+ training spectrum whose FIRST parent P
in our build's order (the parent our parent file would give its row, were B not a pool structure) has [M+H]+ training spectra. B is added to the window as
a row of P. Every row whose parent has training spectra gets
  blind   the best cosine of the query with a parent spectrum whose every peak may stay or move by the mass difference (what the tier's parent-spectrum
          evidence can see: one value per parent and mass difference)
  site    for the rows of the `--top-parents` parents with the highest blind value: the cosine with the parent spectrum transferred onto the row
          (site_transfer.py: a peak moves only when its fragment holds the changed position)
Reported: where the truth lands among the rows with a spectral parent, by blind (ties shared) and by site. Labels are used for scoring this table only.

    site_dev2.py --out DIR [--max-cases 400] [--workers 8] [--tol 0.002] [--top-parents 10]"""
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
TIER, AUX = D31 / "vt_own/v1", D31 / "vt_own/v1_aux"
sys.path.insert(0, str(Path(__file__).resolve().parent))
P_SHIFT = 20


def _init():
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")


def blind(ST, a_peaks, q_peaks, delta):
    pred = []
    for mz, i in a_peaks:
        pred.append((mz, i * 0.5))
        pred.append((mz + delta, i * 0.5))
    return ST.cosine(q_peaks, ST.merge_peaks(pred))


def work(task):
    """task = dict(case, q_peaks, mass, truth_parent, rows=[(smiles, parent row)], parents={parent row: (smiles, mass, [peaks, ...])}, top)."""
    import site_transfer as ST
    t0 = time.time()
    try:
        q, top = task["q_peaks"], task["top"]
        par = task["parents"]
        bl = {}                                   # parent row -> (blind value, the spectrum that gave it)
        for p, (psmi, pmass, specs) in par.items():
            d = task["mass"] - pmass
            best = max(((blind(ST, sp, q, d), k) for k, sp in enumerate(specs)), default=(0.0, 0))
            bl[p] = best
        rows = [(s, p) for s, p in task["rows"] if p in par]          # rows with a spectral parent; the truth is row 0
        assert rows and rows[0][1] == task["truth_parent"]
        bv = np.array([bl[p][0] for _, p in rows])
        tb = bv[0]
        rank_blind = float((bv > tb + 1e-9).sum() + ((np.abs(bv - tb) <= 1e-9).sum() + 1) / 2.0)        # ties shared: the middle of the tied block
        order = sorted(par, key=lambda p: -bl[p][0])[:top]
        site = np.full(len(rows), -1.0)
        ninf = 0
        cache = {}
        for p in order:
            idx = [i for i, (_, pp) in enumerate(rows) if pp == p]
            if not idx:
                continue
            if p not in cache:
                cache[p] = ST.Analogue(par[p][0], max_cuts=task["cuts"])
            an = cache[p]
            res = ST.score_candidates(an, par[p][2][bl[p][1]], q, [rows[i][0] for i in idx])
            for i, (s, n) in zip(idx, res):
                site[i] = -0.5 if s is None else float(s)             # a row that does not map onto its parent stays below the mapped ones
                ninf = max(ninf, n) if i == 0 else ninf
        key = site + 1e-6 * bv                                        # rows outside the top parents: below, in blind order
        tk = key[0]
        rank_site = float((key > tk + 1e-12).sum() + ((np.abs(key - tk) <= 1e-12).sum() + 1) / 2.0)
        oth = np.sort(site[1:])[::-1]
        return {"case": task["case"], "status": "ok", "rows_all": len(task["rows"]), "rows_spec": len(rows), "parents_spec": len(par),
                "top_other": float(oth[0]) if len(oth) else -1.0, "second_other": float(oth[1]) if len(oth) > 1 else -1.0,
                "truth_parent_blind": float(bl[task["truth_parent"]][0]), "best_parent_blind": float(max(v[0] for v in bl.values())),
                "truth_parent_blind_rank": int(1 + sum(1 for p in par if bl[p][0] > bl[task["truth_parent"]][0] + 1e-9)),
                "truth_blind": float(tb), "truth_site": float(site[0]), "rank_blind": rank_blind, "rank_site": rank_site, "qlib": task["qlib"],
                "n_inf": int(ninf), "seconds": round(time.time() - t0, 1)}
    except Exception as e:
        return {"case": task["case"], "status": "error: " + type(e).__name__ + " " + str(e)[:80]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-cases", type=int, default=400)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tol", type=float, default=0.002)
    ap.add_argument("--top-parents", type=int, default=10)
    ap.add_argument("--cuts", type=int, default=3)
    a = ap.parse_args()
    assert 1 <= a.workers <= 8
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    t0 = time.time()
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import site_transfer as ST
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors
    RDLogger.DisableLog("rdApp.*")

    pool = pd.read_parquet(D31 / "moat/pool_flags.parquet", columns=["key", "smiles", "mass"])
    keyv, smiv, massv = pool.key.to_numpy(), pool.smiles.to_numpy(), pool.mass.to_numpy()
    z = np.load(AUX / "pool_hits.npz")
    par, prod = z["parent"], z["pool_row"]
    data = ds.dataset(TRAIN)
    head = data.to_table(columns=["inchikey14", "adduct", "ionization_mode"]).to_pandas()
    mh = set(head.loc[(head.adduct == "[M+H]+") & (head.ionization_mode == "positive"), "inchikey14"])
    has = pool.key.isin(mh).to_numpy()
    first = pd.Series(par).groupby(prod).min()                      # the first parent of every known product, in our build's order
    cand = np.flatnonzero(has[first.index.to_numpy()] & has[first.to_numpy()] & (massv[first.to_numpy()] <= 900.0) & (massv[first.index.to_numpy()] <= 900.0))
    print(f"[dev2] known products {len(first)}, product and first parent with [M+H]+ spectra {len(cand)}, {time.time() - t0:.0f} s", flush=True)
    rng = np.random.default_rng(a.seed)
    pick = np.sort(rng.choice(cand, size=min(len(cand), a.max_cases), replace=False))
    b_rows, p_rows = first.index.to_numpy()[pick], first.to_numpy()[pick]

    vmass = np.load(TIER / "vt_mass.npy", mmap_mode="r")
    voff = np.load(TIER / "vt_off.npy", mmap_mode="r")
    vsmi = np.load(TIER / "vt_smiles.npy", mmap_mode="r")
    vfirst = np.load(AUX / "vt_first.npy", mmap_mode="r")
    cases, need = [], set()
    for b, p in zip(b_rows, p_rows):
        m = float(massv[b])
        lo, hi = np.searchsorted(vmass, m - a.tol), np.searchsorted(vmass, m + a.tol)
        prow = (np.asarray(vfirst[lo:hi]) >> np.uint64(P_SHIFT)).astype(np.int64)
        keep = np.flatnonzero(has[prow])                                              # only rows with a spectral parent are read
        rows = [(bytes(vsmi[int(voff[lo + i]):int(voff[lo + i + 1])]).decode(), int(prow[i])) for i in keep]
        cases.append({"b": int(b), "p": int(p), "mass": m, "rows_all": int(hi - lo) + 1, "rows": [(smiv[b], int(p))] + rows})
        need.add(keyv[b])
        need.update(keyv[int(r[1])] for r in cases[-1]["rows"])
    print(f"[dev2] {len(cases)} cases, windows read, {len(need)} identities need spectra, {time.time() - t0:.0f} s", flush=True)
    tab = data.to_table(columns=["inchikey14", "ingest_lib", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities", "num_peaks"],
                        filter=(pc.field("adduct") == "[M+H]+") & (pc.field("ionization_mode") == "positive") & pc.field("inchikey14").isin(sorted(need))).to_pandas()
    spec = {}
    for k, g in tab.groupby("inchikey14"):
        lst = []
        for r in g.sort_values("num_peaks", ascending=False).itertuples():
            pk = ST.clean(r.ms2_mzs, r.ms2_normalized_intensities, r.precursor_mz)
            if len(pk) >= 6:
                lst.append((str(r.ingest_lib), pk))
            if len(lst) >= 4:
                break
        spec[k] = lst
    print(f"[dev2] spectra read: {len(tab)} rows, {time.time() - t0:.0f} s", flush=True)
    tasks = []
    for c in cases:
        qs = spec.get(keyv[c["b"]], [])
        ps = spec.get(keyv[c["p"]], [])
        if not qs or not ps:
            continue
        parents = {}
        for _, p in c["rows"]:
            if p not in parents:
                sp = spec.get(keyv[p], [])
                if sp:
                    pm = Chem.MolFromSmiles(smiv[p])
                    if pm is not None:
                        parents[p] = (smiv[p], float(Descriptors.ExactMolWt(pm)), [x[1] for x in sp])
        bm = Chem.MolFromSmiles(c["rows"][0][0])
        if c["p"] not in parents or bm is None:
            continue
        tasks.append({"case": c["b"], "q_peaks": qs[0][1], "qlib": qs[0][0], "mass": float(Descriptors.ExactMolWt(bm)), "truth_parent": c["p"], "rows": c["rows"],
                      "parents": parents, "top": a.top_parents, "cuts": a.cuts, "rows_all": c["rows_all"]})
    print(f"[dev2] tasks {len(tasks)}, {time.time() - t0:.0f} s", flush=True)
    from multiprocessing import Pool
    res = []
    with Pool(a.workers, initializer=_init) as pl:
        for k, r in enumerate(pl.imap_unordered(work, tasks, chunksize=1)):
            res.append(r)
            if k % 50 == 0:
                print(f"[dev2] {k} / {len(tasks)}, {time.time() - t0:.0f} s", flush=True)
    df = pd.DataFrame(res)
    df.to_parquet(out / "cases.parquet")
    g = df[df.status == "ok"]
    summ = {"tasks": len(tasks), "status": df.status.str.slice(0, 40).value_counts().to_dict(), "seconds": round(time.time() - t0, 1)}
    if len(g):
        rr = lambda r: float(np.mean(np.where(r <= 25, 1.0 / np.maximum(r, 1.0), 0.0)))
        summ.update(ok=int(len(g)), rows_all_median=float(g.rows_all.median()), rows_spec_median=float(g.rows_spec.median()), parents_spec_median=float(g.parents_spec.median()),
                    truth_parent_in_top=round(float((g.truth_parent_blind_rank <= a.top_parents).mean()), 3), truth_parent_first=round(float((g.truth_parent_blind_rank == 1).mean()), 3),
                    mrr_blind=round(rr(g.rank_blind.to_numpy()), 4), mrr_site=round(rr(g.rank_site.to_numpy()), 4),
                    top1_blind=round(float((g.rank_blind <= 1.0).mean()), 3), top1_site=round(float((g.rank_site <= 1.0).mean()), 3),
                    top3_blind=round(float((g.rank_blind <= 3.0).mean()), 3), top3_site=round(float((g.rank_site <= 3.0).mean()), 3),
                    median_rank_blind=float(g.rank_blind.median()), median_rank_site=float(g.rank_site.median()), seconds_per_case=round(float(g.seconds.mean()), 1),
                    by_qlib={str(n): [int(len(x)), round(rr(x.rank_blind.to_numpy()), 3), round(rr(x.rank_site.to_numpy()), 3)] for n, x in g.groupby("qlib")})
    if len(g):          # a promotion test on the best site row: score >= t and a gap g to the runner-up; with the truth in the window, and with it taken out
        ts, to, so = g.truth_site.to_numpy(), g.top_other.to_numpy(), g.second_other.to_numpy()
        tab = {}
        for t_ in (0.3, 0.4, 0.5, 0.6, 0.7):
            for g_ in (0.0, 0.02, 0.05, 0.1):
                right = (ts >= t_) & (ts - to >= g_) & (ts > to)
                wrong = (to >= t_) & (to - np.maximum(ts, so) >= g_) & (to > ts)
                absent = (to >= t_) & (to - so >= g_)
                tab[f"t{t_}_g{g_}"] = [round(float(right.mean()), 3), round(float(wrong.mean()), 3), round(float(absent.mean()), 3)]
        summ["promotion_right_wrong_absent"] = tab
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1), flush=True)


if __name__ == "__main__":
    main()
