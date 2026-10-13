"""EXP020 Part A: per (molecule, formula-hypothesis) label-free features on BENCH.

For every BENCH molecule: median neutral mass of its spectra (the pipeline's target), the +-10 ppm window of the universe (single-fragment neutral
structures), the formulas present in it and, per formula: universe counts (all / train library / pipeline pool / COCONUT / NP / PubChem; NOT the harness has_spectra flag, which every BENCH truth carries), popularity, mass error, rank-weighted votes from
R's final list, the PubChem channel list, engine 2's list and the base list (all taken from the G1i instrumented run), and the intensity fraction of the peaks explained
by sub-formulas of the adduct ion (two tolerances). Labels are NOT read here.

    python a1_features.py [--limit N]  ->  $D20/cand/hyp_features.parquet, $D20/cand/hyp_meta.parquet
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402
import formula_lib as FL  # noqa: E402

chem = FL.chem
_G: dict = {}
MAX_EXPLAIN = 400
VOTE_OFFSET = 3.0


def load_inputs():
    te = pd.read_parquet(C.BENCH / "test.parquet")
    te["nm"] = chem.neutral_mass(te.precursor_mz.values.astype(float), te.adduct.values)
    spectra: dict = {}
    for r in te.itertuples(index=False):
        spectra.setdefault(str(r.molecule_id), []).append(dict(
            mz=np.asarray(r.ms2_mzs, float), it=np.asarray(r.ms2_normalized_intensities, float), prec=float(r.precursor_mz), adduct=r.adduct,
            positive=(r.ionization_mode == "positive"), nm=float(r.nm)))
    d = pickle.load(open(C.G1_RUN / "exp018_pre_dump.pkl", "rb"))
    res = pickle.load(open(C.D19 / "cache/resolver_g1i.pkl", "rb"))
    rl = json.loads((C.D19 / "eval/lists/R.json").read_text())
    lists = {}
    for mid in spectra:
        lists[mid] = {"R": rl.get(mid, []), "PC": (d["PC_PRE"].get(mid) or {}).get("pc", []), "ENG": (d["ENG"].get(mid) or {}).get("smiles", [])[:40],
                      "BASE": (d["BASE_PRE"].get(mid) or [[]])[0][:60]}
    return spectra, lists, res["formula"]


def init(spectra, lists, form_of):
    _G.update(spectra=spectra, lists=lists, form_of=form_of, idx=FL.Index())


def formula_of(smiles: str):
    f = _G["form_of"].get(smiles)
    if f is None:
        from rdkit import Chem
        from rdkit.Chem.rdMolDescriptors import CalcMolFormula
        try:
            f = CalcMolFormula(Chem.MolFromSmiles(smiles))
        except Exception:
            f = None
    return f


def one(mid: str):
    idx, spectra = _G["idx"], _G["spectra"][mid]
    nms = np.array([s["nm"] for s in spectra], float)
    nms = nms[np.isfinite(nms)]
    meta = dict(molecule_id=mid, n_spectra=len(spectra), nm_median=np.nan, nm_spread_ppm=np.nan, win_ppm=np.nan, n_window=0, n_neutral=0, n_formulas=0)
    if not len(nms):
        return meta, []
    target = float(np.median(nms))
    meta.update(nm_median=target, nm_spread_ppm=float((nms.max() - nms.min()) / target * 1e6))
    ppm = 10.0
    a, b = idx.window(target, ppm)
    if b <= a:
        ppm = 30.0
        a, b = idx.window(target, ppm)
    meta.update(win_ppm=ppm, n_window=b - a)
    if b <= a:
        return meta, []
    fid = np.asarray(idx.fid[a:b]); fl = np.asarray(idx.flags[a:b]); fl2 = np.asarray(idx.flags2[a:b]); mass = np.asarray(idx.mass[a:b])
    ok = (fl2 & FL.FLAG2_ELIG) > 0
    meta["n_neutral"] = int(ok.sum())
    if not ok.any():
        return meta, []
    pop = (np.log1p(np.asarray(idx.sid[a:b])) + np.log1p(np.asarray(idx.pmid[a:b])))
    df = pd.DataFrame(dict(fid=fid[ok], fl=fl[ok], fl2=fl2[ok], mass=mass[ok], pop=pop[ok]))
    g = df.groupby("fid")
    h = pd.DataFrame(dict(
        n_cand=g.size(), n_train=g.fl2.apply(lambda x: int(((x & FL.FLAG2_TRAIN) > 0).sum())), n_pool=g.fl2.apply(lambda x: int(((x & FL.FLAG2_POOL) > 0).sum())), n_coco=g.fl.apply(lambda x: int(((x & FL.FLAG_COCONUT) > 0).sum())),
        n_np=g.fl.apply(lambda x: int(((x & FL.FLAG_NP) > 0).sum())), n_pubchem=g.fl.apply(lambda x: int(((x & FL.FLAG_PUBCHEM) > 0).sum())),
        mass=g.mass.first(), pop_max=g.pop.max(), pop_sum=g.pop.apply(lambda x: float(np.expm1(x).sum()))))
    h["err_ppm"] = (h.mass - target) / target * 1e6
    h = h.reset_index()
    h["formula"] = [idx.formulas[i] for i in h.fid]
    meta["n_formulas"] = len(h)
    # votes
    pos = {f: i for i, f in enumerate(h.formula)}
    for name, lst in _G["lists"][mid].items():
        v = np.zeros(len(h)); c = np.zeros(len(h), int)
        for r, smi in enumerate(lst, 1):
            f = formula_of(smi)
            j = pos.get(f)
            if j is not None:
                v[j] += 1.0 / (VOTE_OFFSET + r); c[j] += 1
        h[f"v_{name}"] = v; h[f"c_{name}"] = c
    # sub-formula explanation (top MAX_EXPLAIN by votes, then by candidate count)
    for col in ("expl_int5", "expl_cnt5", "expl_int10", "expl_cnt10", "n_adduct_impossible"):
        h[col] = np.nan
    order = np.lexsort((-h.n_cand.values, -(h.v_R + h.v_PC + h.v_ENG + h.v_BASE).values))[:MAX_EXPLAIN]
    for i in order:
        cnt = FL.parse_formula_cached(h.formula.iat[i])
        if cnt is None:
            continue
        fi5, fc5, n5, bad = FL.explained_fraction(cnt, spectra, ppm=5.0, abs_da=0.001)
        fi10, fc10, _, _ = FL.explained_fraction(cnt, spectra, ppm=10.0, abs_da=0.002)
        h.iloc[i, h.columns.get_loc("expl_int5")] = fi5 if fi5 is not None else np.nan
        h.iloc[i, h.columns.get_loc("expl_cnt5")] = fc5 if fc5 is not None else np.nan
        h.iloc[i, h.columns.get_loc("expl_int10")] = fi10 if fi10 is not None else np.nan
        h.iloc[i, h.columns.get_loc("expl_cnt10")] = fc10 if fc10 is not None else np.nan
        h.iloc[i, h.columns.get_loc("n_adduct_impossible")] = bad
    h.insert(0, "molecule_id", mid)
    return meta, h.to_dict("records")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args()
    t0 = time.time()
    spectra, lists, form_of = load_inputs()
    mids = sorted(spectra)[: a.limit or None]
    metas, rows = [], []
    with Pool(a.procs, initializer=init, initargs=(spectra, lists, form_of)) as pool:
        for i, (m, r) in enumerate(pool.imap_unordered(one, mids, chunksize=2)):
            metas.append(m); rows.extend(r)
            if (i + 1) % 100 == 0:
                print(f"{i+1}/{len(mids)} {time.time()-t0:.0f}s rows {len(rows)}", flush=True)
    out = C.D20 / "cand"
    out.mkdir(parents=True, exist_ok=True)
    suffix = f"_limit{a.limit}" if a.limit else ""
    pd.DataFrame(rows).to_parquet(out / f"hyp_features{suffix}.parquet")
    pd.DataFrame(metas).to_parquet(out / f"hyp_meta{suffix}.parquet")
    print("done", len(mids), "molecules", len(rows), "hypotheses", f"{time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
