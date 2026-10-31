"""EXP026 Part A0, phase 1 (CPU): sample the SHADOW molecules, formula hypotheses, candidate sets.

PLAN.md A0.1 with the readings fixed in DECISIONS.md (2026-11-01). Labels are used ONLY to place the truth in the candidate set and to count formula recall; the hypotheses,
the decoys and the Mirror inputs never see the truth structure beyond its official key.

    python a0_pretest_sets.py [--n 300] [--seed 26] [--procs 16] [--limit 0]

Writes manifests/pretest_molecules.json (the sample) and $D26/pretest/sets.pkl (per molecule: candidate SMILES, keys, prior, flags, truth position, subsets) and
$D26/pretest/items.json (Mirror runner items: one per molecule and spectrum).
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

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp025/stage"))
import noh_stage as S  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
SHADOW = D / "CASMI_Experiment_018/shadow_v1"
DUMP = D / "CASMI_Experiment_018/runs/shadow_f3/exp017_stage_dump.pkl"
D26 = D / "CASMI_Experiment_026/pretest"
UIDX = D / "CASMI_Experiment_020/universe_idx"
CFG = dict(
    universe=str(D / "CASMI_Experiment_020/kaggle/exp020-universe-v1"),
    fp_bits=str(D / "CASMI_Experiment_012/assets/casmi26-v2-pool/fp_bits.npy"),
    v3code=str(D / "CASMI_Experiment_012/assets/casmi26-v3-models/code"),
    formula_model=str(REPO / "experiments/exp020/manifests/formula_score_T.json"),
)
FLAG_CAT = S.FLAG_COCONUT | S.FLAG_NP
N_DECOY = 99
_K: dict = {}


def formula_counts(f: str):
    return S._G["chem"].parse_formula(f)


def one(arg):
    i, mid, truth_key, truth_formula, seed = arg
    try:
        r = S.formula_scores(mid)
        if r is None:
            return dict(mid=mid, error="no window / formulas")
        h, a, b, target = r
        s = h.fscore.to_numpy()
        order = np.argsort(-s, kind="stable")
        p = np.exp(s[order] - s[order].max())
        p /= p.sum()
        k = int(min(3, np.searchsorted(np.cumsum(p), 0.99) + 1))
        sel = h.iloc[order[:k]]
        tc = formula_counts(truth_formula)
        hyp_counts = [formula_counts(f) for f in h.formula.iloc[order]]
        t_rank = next((j + 1 for j, c in enumerate(hyp_counts) if c == tc), None)     # rank of the truth formula among ALL hypotheses (None = not in the window)
        out = dict(mid=mid, formulas=sel.formula.tolist(), k=k, truth_formula_rank=t_rank, truth_in_hyp=bool(t_rank is not None and t_rank <= k), n_hyp=int(len(h)))
        U = S._G["U"]
        if "key" not in _K:
            _K["key"] = np.load(UIDX / "key.npy", mmap_mode="r")
        fid = np.asarray(U.fid[a:b])
        fl = np.asarray(U.flags[a:b])
        okm = ((fl & S.FLAG_ELIG) > 0) & np.isin(fid, sel.fid.values)
        rows = a + np.flatnonzero(okm)
        out["n_full"] = int(len(rows))
        if not len(rows):
            out["status"] = "no candidates"
            return out
        keys = np.array([x.decode() for x in np.asarray(_K["key"][rows])])
        hit = np.flatnonzero(keys == truth_key)
        out["truth_in_set"] = bool(len(hit))
        if not len(hit):
            out["status"] = "truth not retrievable" if out["truth_in_hyp"] else "truth formula not in hypotheses"
            return out
        t_i = int(hit[0])
        rng = np.random.default_rng([seed, i])
        perm = rng.permutation(len(rows))
        dec = [int(j) for j in perm if int(j) != t_i][:N_DECOY]            # decoy order = the shuffle order; the 40-subsample is the first 39 of it
        sub40_dec = set(dec[:39])
        members = np.array([t_i] + dec)
        shuf = rng.permutation(len(members))
        members = members[shuf]
        sel_rows = rows[members]
        out.update(status="ok", smiles=U.smiles(sel_rows), keys=keys[members].tolist(), pop=np.asarray(U.pop[sel_rows]).astype(float), cat=((np.asarray(U.flags[sel_rows]) & FLAG_CAT) > 0),
                   in_pool=((np.asarray(U.flags[sel_rows]) & S.FLAG_POOL) > 0), truth_pos=int(np.flatnonzero(members == t_i)[0]),
                   sub40=np.array([(int(m) == t_i) or (int(m) in sub40_dec) for m in members]), n_set=int(len(members)))
        return out
    except Exception as e:
        return dict(mid=mid, error=repr(e)[:300])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=26)
    ap.add_argument("--procs", type=int, default=16)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    D26.mkdir(parents=True, exist_ok=True)
    strata = pd.read_parquet(SHADOW / "strata.parquet")
    labels = pd.read_parquet(SHADOW / "labels.parquet").set_index("molecule_id")
    pool = sorted(strata[(strata.adduct_group == "waterloss_only") & (~strata.mirror_seen.astype(bool))].molecule_id.astype(str))
    assert len(pool) == 712, len(pool)
    rng = np.random.default_rng(a.seed)
    sample = sorted(rng.choice(pool, size=a.n, replace=False).tolist())
    man = dict(seed=a.seed, n=a.n, pool_size=len(pool), criteria="strata.adduct_group == 'waterloss_only' and mirror_seen == False (CASMI_Experiment_018/shadow_v1)", molecules=sample)
    (REPO / "experiments/exp026/manifests/pretest_molecules.json").write_text(json.dumps(man, indent=1))
    if a.limit:
        sample = sample[: a.limit]
    te = pd.read_parquet(SHADOW / "test.parquet")
    sys.path.insert(0, CFG["v3code"])
    from casmi import chem
    te = te.copy()
    te["nm"] = chem.neutral_mass(te.precursor_mz.values.astype(float), te.adduct.values)
    keep = set(sample)
    te = te[te.molecule_id.astype(str).isin(keep)].copy()
    spectra = {}
    for r in te.itertuples(index=False):
        spectra.setdefault(str(r.molecule_id), []).append(dict(mz=np.asarray(r.ms2_mzs, float), it=np.asarray(r.ms2_normalized_intensities, float), prec=float(r.precursor_mz), adduct=r.adduct,
                                                              positive=(r.ionization_mode == "positive"), nm=float(r.nm)))
    dump = pickle.load(open(DUMP, "rb"))
    base, pcd, eng = dump["BASE"], dump["PC"], dump["ENG"]
    lists = {mid: {"PC": (pcd.get(mid) or {}).get("pc", []), "ENG": ((eng.get(mid) or {}).get("smiles") or [])[:40], "BASE": list((base.get(mid) or [[]])[0][:60])} for mid in sample}
    args = [(i, mid, str(labels.loc[mid, "truth_key"]), str(labels.loc[mid, "formula"]), a.seed) for i, mid in enumerate(sample)]
    res = {}
    with Pool(a.procs, initializer=S.init_a, initargs=(CFG, spectra, lists, dump.get("FORM", {}), {})) as pl:
        for j, o in enumerate(pl.imap_unordered(one, args, chunksize=1), 1):
            res[o["mid"]] = o
            if j % 25 == 0:
                print(f"{j}/{len(args)} {time.time() - t0:.0f}s", flush=True)
    pickle.dump(res, open(D26 / "sets.pkl", "wb"))
    # Mirror runner items for the molecules with a scored set
    prep = {m: dict(smiles=o["smiles"]) for m, o in res.items() if o.get("status") == "ok"}
    items, sids = S.spectrum_items(te[te.molecule_id.astype(str).isin(list(prep))], prep, 4, None)
    (D26 / "items.json").write_text(json.dumps(items))
    (D26 / "sids.json").write_text(json.dumps(sids))
    st = pd.Series([o.get("status", "error") for o in res.values()]).value_counts().to_dict()
    print("status", st, "| scored sets", len(prep), "| Mirror items", len(items), "| candidates", sum(len(it["cands"]) for it in items), f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
