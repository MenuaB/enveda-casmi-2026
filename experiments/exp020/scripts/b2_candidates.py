"""EXP020 B2: the same-formula candidate sets of BENCH molecules, with the fingerprint score of the PubChem channel and a popularity prior.

Per molecule (label-free): formulas chosen by the Part A score (posterior coverage rule), every neutral single-fragment universe structure inside the +-10 ppm window of the
median neutral mass with one of those formulas, its SMILES, whether it is in the pipeline pool (pool_meta keys), the channel's raw fingerprint score fz = fp[bits].z
(the PubChem channel's pass-2 quantity, computed for ALL candidates), its pass-1 ECFP4-only score fp1, and the popularity term log1p(sid)+log1p(pmid).

    python b2_candidates.py [--limit N] [--procs P] [--post-cum 0.95] [--kmax 3]   ->  $D20/cand/mol/<molecule_id>.parquet, $D20/cand/form_sel.parquet
"""
from __future__ import annotations

import argparse
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402
import formula_lib as FL  # noqa: E402

chem = FL.chem
_G: dict = {}


def select_formulas(h: pd.DataFrame, post_cum: float, kmax: int) -> pd.DataFrame:
    rows = []
    for mid, g in h.groupby("molecule_id", sort=False):
        s = np.where(g.half.values == "T", g.fscore_cv.values, g.fscore.values)
        order = np.argsort(-s, kind="stable")
        p = np.exp(s[order] - s[order].max())
        p /= p.sum()
        k = int(min(kmax, np.searchsorted(np.cumsum(p), post_cum) + 1))
        for r, j in enumerate(order[:k], 1):
            rows.append(dict(molecule_id=mid, rank=r, fid=int(g.fid.iat[j]), formula=g.formula.iat[j], posterior=float(p[r - 1]), n_cand=int(g.n_cand.iat[j]), k=k))
    return pd.DataFrame(rows)


def init(logits: dict, form_sel: pd.DataFrame, nm: dict, reuse: bool = False):
    idx = FL.Index(load_keys=True)
    f = pq.ParquetFile(C.UNIVERSE)
    sizes = [f.metadata.row_group(i).num_rows for i in range(f.metadata.num_row_groups)]
    bits = np.load("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/casmi26-v2-pool/fp_bits.npy")
    sel_e = np.where(bits < 4096)[0]
    off = np.cumsum([0, 4096, 4096, 2048, 2048, 2048, 2048, 167])    # ecfp4, ecfp6, fcfp4, rdk6, ap, tt, maccs
    blk = [np.where((bits >= off[i]) & (bits < off[i + 1]))[0] for i in range(7)]
    _G.update(blk=blk, idx=idx, pf=f, starts=np.r_[0, np.cumsum(sizes)], bits=bits, sel_e=sel_e, raw_e=bits[sel_e], z=logits, fs=form_sel.groupby("molecule_id"), nm=nm, rg={}, reuse=reuse)


def smiles_of(rows: np.ndarray) -> list:
    starts = _G["starts"]
    out = [None] * len(rows)
    g_of = np.searchsorted(starts, rows, "right") - 1
    for g in np.unique(g_of):
        sel = np.flatnonzero(g_of == g)
        if _G["rg"].get("g") != g:
            _G["rg"] = dict(g=g, col=_G["pf"].read_row_group(int(g), columns=["smiles"]).column("smiles").to_pylist())
        col = _G["rg"]["col"]
        for i in sel:
            out[i] = col[rows[i] - starts[g]]
    return out


def one(mid: str):
    idx = _G["idx"]
    if mid not in _G["z"] or mid not in _G["nm"]:
        return mid, 0, "no logits or mass"
    fs = _G["fs"].get_group(mid) if mid in _G["fs"].groups else None
    if fs is None:
        return mid, 0, "no formula"
    if _G["reuse"]:
        f = C.D20 / f"cand/mol/{mid}.parquet"
        if f.exists():
            have = set(pd.read_parquet(f, columns=["fid"]).fid.unique().tolist())
            if have == set(fs.fid.tolist()):
                return mid, -1, "ok"
    target = _G["nm"][mid]
    a, b = idx.window(target, 10.0)
    if b <= a:
        a, b = idx.window(target, 30.0)
    fid = np.asarray(idx.fid[a:b]); fl2 = np.asarray(idx.flags2[a:b])
    ok = ((fl2 & FL.FLAG2_ELIG) > 0) & np.isin(fid, fs.fid.values)
    rows = a + np.flatnonzero(ok)
    if not len(rows):
        return mid, 0, "no candidates"
    smis = smiles_of(rows)
    z = _G["z"][mid]
    bits, raw_e, sel_e = _G["bits"], _G["raw_e"], _G["sel_e"]
    z_e = z[sel_e]
    fz = np.full(len(rows), -np.inf, np.float32); fp1 = np.full(len(rows), -np.inf, np.float32)
    fzb = np.full((len(rows), 7), -np.inf, np.float32)      # per fingerprint block: sum_b over selected bits of z * fp  (fz = sum of the 7; fp1 = block 0)
    blk = _G["blk"]
    for i, s in enumerate(smis):
        fp = chem.raw_fingerprint(s)
        if fp is None:
            continue
        v = fp[bits].astype(np.float32) * z
        fzb[i] = [float(v[b_].sum()) for b_ in blk]
        fz[i] = float(v.sum())
        fp1[i] = fzb[i, 0]
    keys = np.asarray(idx.key[rows])
    f2 = np.asarray(idx.flags2[rows])
    in_pool = (f2 & FL.FLAG2_POOL) > 0
    pop = np.log1p(np.asarray(idx.sid[rows])) + np.log1p(np.asarray(idx.pmid[rows]))
    lp = dict(zip(fs.fid.values.tolist(), np.log(np.clip(fs.posterior.values, 1e-6, 1.0)).tolist()))
    df = pd.DataFrame(dict(row=rows.astype(np.int64), lpf=np.array([lp[int(f)] for f in np.asarray(idx.fid[rows])], np.float32), smiles=smis, key=[k.decode() for k in keys], fid=np.asarray(idx.fid[rows]), fz=fz, fp1=fp1, **{f"fzb{j}": fzb[:, j] for j in range(7)}, pop=pop.astype(np.float32),
                           in_pool=in_pool, in_train=((f2 & FL.FLAG2_TRAIN) > 0)))
    out = C.D20 / "cand/mol"
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / f"{mid}.parquet.tmp"
    df.to_parquet(tmp)
    tmp.replace(out / f"{mid}.parquet")
    return mid, len(df), "ok"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--procs", type=int, default=16)
    ap.add_argument("--post-cum", type=float, default=0.99)
    ap.add_argument("--kmax", type=int, default=3)
    ap.add_argument("--logits", default="fp_logits.npz")
    ap.add_argument("--reuse", action="store_true", help="skip molecules whose existing candidate file already has exactly the selected formulas")
    a = ap.parse_args()
    t0 = time.time()
    h = pd.read_parquet(C.D20 / "cand/hyp_scored.parquet")
    fs = select_formulas(h, a.post_cum, a.kmax)
    fs.to_parquet(C.D20 / "cand/form_sel.parquet")
    L = np.load(C.D20 / "cand" / a.logits)
    logits = {str(m): z for m, z in zip(L["mids"], L["Z"])}
    te = pd.read_parquet(C.BENCH / "test.parquet", columns=["molecule_id", "precursor_mz", "adduct"])
    te["nm"] = chem.neutral_mass(te.precursor_mz.values.astype(float), te.adduct.values)
    nm = {str(m): float(np.nanmedian(g.nm.values)) for m, g in te.groupby("molecule_id")}
    mids = sorted(logits, key=lambda m: nm.get(m, 0.0))   # mass order: consecutive molecules hit the same universe row group
    if a.limit:
        mids = mids[: a.limit]
    done = 0
    with Pool(a.procs, initializer=init, initargs=(logits, fs, nm, a.reuse)) as pool:
        for mid, n, msg in pool.imap(one, mids, chunksize=4):
            done += 1
            if msg != "ok":
                print("WARN", mid, msg, flush=True)
            if done % 50 == 0:
                print(f"{done}/{len(mids)} {time.time()-t0:.0f}s", flush=True)
    print("done", done, f"{time.time()-t0:.0f}s", "formulas selected:", len(fs), "mean k", fs.groupby("molecule_id").k.first().mean())


if __name__ == "__main__":
    main()
