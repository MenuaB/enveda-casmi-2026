"""EXP031: the public learned prior next to ours. Local A/B only: nothing written here is for upload.

The public files (ishankarnick/casmi26-vt0 and casmi26-vtlp, CC-BY-NC-SA-4.0) are untrusted data: loaded with allow_pickle=False and mmap, never
executed. Our own prior (vt_own_prior.py) does not read them; this script only compares afterwards. No test-set file is read.

  --reindex   the public vt_lp_e1.npy brought onto OUR row order. Our tier and the public tier hold the same 47,702,392 SMILES strings in a different
              order inside equal-mass runs, so the map is one-to-one by exact SMILES. Writes vt_own/ab_public_prior/vt_lp_e1_on_own.npy (float16) and
              README.json; checks: the multiset of values equals the public file's, and 100,000 sampled rows, joined again by SMILES through the mass
              run (not through the hash map), carry the public value.
  --report    our vt_lp_own1.npy against it: Pearson and Spearman over all rows, the yardstick (public g1 against public e1), and for 400 pool-mass
              targets (window -3.0 .. +4.6 ppm, as the reader's) how often the two priors pick the same top row and how much their top 5 overlap.
              Writes vt_own/ab_public_prior/COMPARE_PRIOR.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_vt_own as B  # noqa: E402
import vt_own_compare as C  # noqa: E402

PUB_LP = B.D31 / "untrusted/vt_public/casmi26-vtlp"
AB, V1, LP1, WORK = B.ROOT / "ab_public_prior", B.ROOT / "v1", B.ROOT / "lp1", B.ROOT / "lp1_work"
MAP = WORK / "own_row_to_public_row.npy"          # intermediate, deleted with the work folder


def pub(name):
    return np.load(PUB_LP / name, allow_pickle=False, mmap_mode="r")


def reindex(a):
    t0 = time.time(); AB.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    O = B.read_tier(V1); T = B.read_tier(C.PUB); N = len(O["mass"]); lp = np.asarray(pub("vt_lp_e1.npy")); assert lp.dtype == np.float16 and lp.shape == (N,) and len(T["mass"]) == N
    ho, hp = C.row_hashes(O), C.row_hashes(T); assert len(np.unique(ho)) == N and len(np.unique(hp)) == N, "duplicate SMILES (or a hash collision)"
    _, io, ip = np.intersect1d(ho, hp, assume_unique=True, return_indices=True); assert len(io) == N, "the two tiers do not hold the same SMILES"
    to_pub = np.empty(N, np.int32); to_pub[io] = ip; out = lp[to_pub]; del ho, hp, io, ip
    np.save(AB / "vt_lp_e1_on_own.npy", out); np.save(MAP, to_pub)
    print(f"map made, {time.time() - t0:.0f}s", flush=True)
    same_multiset = bool(np.array_equal(np.sort(out.view(np.uint16)), np.sort(lp.view(np.uint16))))
    rows = np.sort(np.random.default_rng(a.seed).choice(N, a.sample, replace=False)); ok = 0; cur = None; W = {}
    for r in rows:                                   # an independent join: the public rows of the same mass, searched for the SMILES itself
        r = int(r); s = B.tier_rows(O, r, r + 1)[0]; w = C.run(T, float(O["mass"][r]), 1e-9)
        if w != cur:
            cur = w; W = {x: w[0] + i for i, x in enumerate(B.tier_rows(T, w[0], w[1]))}
        j = W.get(s); ok += j is not None and lp[j].view(np.uint16) == out[r].view(np.uint16) and j == int(to_pub[r])
    readme = dict(
        file="vt_lp_e1_on_own.npy", rows=N, dtype="float16", order="the row order of vt_own/v1",
        what="the public learned prior vt_lp_e1.npy (Kaggle dataset ishankarnick/casmi26-vtlp) with its values moved onto our row order by exact SMILES",
        derived_from=dict(dataset="ishankarnick/casmi26-vtlp", file="vt_lp_e1.npy", sha256=B.sha256(PUB_LP / "vt_lp_e1.npy"), licence="CC-BY-NC-SA-4.0",
                          row_order_of="ishankarnick/casmi26-vt0 (CC-BY-NC-SA-4.0)"),
        use="LOCAL COMPARISON ONLY (A/B of our own prior against the public one). NOT FOR UPLOAD, not part of any dataset we publish. "
            "It is a derivative of a CC-BY-NC-SA file and keeps that licence.",
        method="rows of the two tiers joined one-to-one by exact SMILES string (47,702,392 of 47,702,392); value[own row] = public value[public row]",
        checks=dict(multiset_of_values_equals_public_file=same_multiset, sampled_rows=int(len(rows)), sampled_rows_with_the_public_value=int(ok)),
        tier_manifest_sha256=B.sha256(V1 / "MANIFEST.json"), sha256=B.sha256(AB / "vt_lp_e1_on_own.npy"), bytes=(AB / "vt_lp_e1_on_own.npy").stat().st_size,
        made_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), made_by="experiments/exp031/scripts/vt_own_prior_compare.py --reindex")
    (AB / "README.json").write_text(json.dumps(readme, indent=1)); print(json.dumps(readme["checks"]), f"{time.time() - t0:.0f}s", flush=True)
    assert same_multiset and ok == len(rows)


def corr(x, y):
    from scipy.stats import rankdata
    x = np.asarray(x, np.float64); y = np.asarray(y, np.float64)
    return dict(pearson=float(np.corrcoef(x, y)[0, 1]), spearman=float(np.corrcoef(rankdata(x), rankdata(y))[0, 1]))


def report(a):
    import pandas as pd
    t0 = time.time(); O = B.read_tier(V1); N = len(O["mass"]); own = np.load(LP1 / "vt_lp_own1.npy"); e1 = np.load(AB / "vt_lp_e1_on_own.npy"); to_pub = np.load(MAP)
    assert own.shape == e1.shape == (N,) and np.array_equal(np.asarray(pub("vt_lp_e1.npy"))[to_pub[:100000]], e1[:100000])
    g1 = np.asarray(pub("vt_lp_g1.npy"))[to_pub]
    st = lambda x: dict(mean=float(np.mean(x, dtype=np.float64)), sd=float(np.std(x, dtype=np.float64)))  # noqa: E731
    res = dict(rows=N, own=st(own), public_e1=st(e1), public_g1=st(g1), own_vs_public_e1=corr(own, e1), own_vs_public_g1=corr(own, g1), yardstick_public_g1_vs_public_e1=corr(g1, e1))
    print({k: res[k] for k in ("own_vs_public_e1", "own_vs_public_g1", "yardstick_public_g1_vs_public_e1")}, f"{time.time() - t0:.0f}s", flush=True)
    # windows: the same 400 pool-mass targets as in the tier comparison (pool masses 120 .. 1100 with a few ppm of jitter; no test data)
    pm = pd.read_parquet(B.POOL_DIR / "pool_meta.parquet", columns=["mass"]).mass.to_numpy(); rng = np.random.default_rng(11)
    tg = rng.choice(pm[(pm > 120) & (pm < 1100)], 400, replace=False) * (1 + rng.uniform(-3e-6, 3e-6, 400)); m = O["mass"]; LO, HI = -3.0, 4.6
    out = {k: [] for k in ("e1", "g1", "g1_e1")}; sizes = []; rho = []
    for x in tg:
        a0 = int(np.searchsorted(m, x / (1 + HI * 1e-6), "left")); b0 = int(np.searchsorted(m, x / (1 + LO * 1e-6), "right"))
        if b0 - a0 < 2:
            continue
        sizes.append(b0 - a0); k = min(5, b0 - a0)
        top = {n: np.argsort(-v[a0:b0].astype(np.float32), kind="stable")[:k] for n, v in (("own", own), ("e1", e1), ("g1", g1))}
        for n, (p, q) in (("e1", ("own", "e1")), ("g1", ("own", "g1")), ("g1_e1", ("g1", "e1"))):
            out[n].append((top[p][0] == top[q][0], len(set(top[p].tolist()) & set(top[q].tolist())) / k))
        rho.append(corr(own[a0:b0], e1[a0:b0])["spearman"] if b0 - a0 >= 10 else np.nan)
    w = lambda n: dict(same_top1=float(np.mean([t for t, _ in out[n]])), mean_top5_overlap=float(np.mean([o for _, o in out[n]])))  # noqa: E731
    res["windows"] = dict(targets=400, used=len(sizes), median_rows=float(np.median(sizes)), max_rows=int(max(sizes)), own_vs_public_e1=w("e1"), own_vs_public_g1=w("g1"),
                          yardstick_public_g1_vs_public_e1=w("g1_e1"), mean_spearman_inside_window_own_vs_e1=float(np.nanmean(rho)))
    res["inputs"] = dict(own_prior_sha256=B.sha256(LP1 / "vt_lp_own1.npy"), public_e1_on_own_sha256=B.sha256(AB / "vt_lp_e1_on_own.npy"))
    res["note"] = "comparison only: the public prior is not used anywhere in vt_own_prior.py"; res["seconds"] = round(time.time() - t0, 1)
    (AB / "COMPARE_PRIOR.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res["windows"]), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reindex", action="store_true"); ap.add_argument("--report", action="store_true")
    ap.add_argument("--sample", type=int, default=100000); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    if a.reindex:
        reindex(a)
    if a.report:
        report(a)


if __name__ == "__main__":
    main()
