"""EXP031: our own virtual tier (build_vt_own.py) against the public one (ishankarnick/casmi26-vt0).

The public arrays are untrusted data: loaded with allow_pickle=False and mmap only; nothing below `untrusted/` is imported or executed.
No test-set file is read. Identity = InChIKey block 1 of the row's SMILES (build_vt_own.raw_key), the key both tiers turn out to be unique by.

  vt_own_compare.py --preflight SHARD.npz     records of a (sample) shard: are they rows of the public tier? (pool identities must be absent)
  vt_own_compare.py --full                    every row of both tiers by exact SMILES; 200,000 sampled rows per side by identity; the rows only one
                                              side has, sorted into reasons; rows per transform; npar / mask / mass / order agreement on the shared rows;
                                              share of rows whose metric key (tautomer-canonical) is a pool key. Writes <aux>/COMPARE_PUBLIC.json
  vt_own_compare.py --logodds                 our own per-transform route table (<aux>/TF_LOGODDS.json) next to the public runner's TF_LOGODDS
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True     # set before any import below: no __pycache__ anywhere

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_vt_own as B  # noqa: E402

PUB = B.D31 / "untrusted/vt_public/casmi26-vt0"
_S: dict = {}


def run(t, mass, tol=0.0):
    return int(np.searchsorted(t["mass"], mass - tol, "left")), int(np.searchsorted(t["mass"], mass + tol, "right"))


def _keys(smis):
    return [B.raw_key(s)[0] or "" for s in smis]


def _score_init(code_dir):
    B.load_table(code_dir)                      # the staged copy only (asserts it is not an input root), puts it on sys.path
    from casmi import chem
    _S["chem"] = chem


def _score_keys(smis):
    return [_S["chem"].score_key(s) or "" for s in smis]


def _pub_has(task):
    """Is identity k among the public rows a0..b0? (their keys are computed here, in a worker)"""
    k, a0, b0 = task
    return k in _keys(B.tier_rows(_S["T"], a0, b0))


def keys_of(P, smis, n=500):
    return [k for part in P.imap(_keys, [smis[i:i + n] for i in range(0, len(smis), n)]) for k in part]


def preflight(a):
    z = np.load(a.preflight, allow_pickle=False); key, code, mass, tfm, slen, blob = (z[c] for c in ("key", "code", "mass", "tfmask", "slen", "smiles"))
    st = np.cumsum(slen.astype(np.int64)) - slen; raw = blob.tobytes(); R = len(key)
    pk = set(np.load(Path(a.aux) / "pool_rawkey.npy").tolist()); PUB = Path(a.public); T = B.read_tier(PUB); names = json.loads((PUB / "vt_tf_names.json").read_text())
    assert names == B.load_table(a.code_dir)[0], "transform names differ from the public tier's"
    rng = np.random.default_rng(0); pick = np.sort(rng.choice(R, min(R, a.n), replace=False)); c = Counter(records=R, checked=len(pick)); cache = {}; todo = []
    B._init(None, 64)
    for r in pick:
        s = raw[st[r]:st[r] + slen[r]].decode("ascii"); m = float(mass[r]); inpool = bytes(key[r]) in pk
        if m not in cache:
            a0, b0 = run(T, m); cache[m] = (a0, {x: a0 + i for i, x in enumerate(B.tier_rows(T, a0, b0))} if b0 > a0 else {})
        a0, W = cache[m]; row = W.get(s)
        if inpool:
            c["pool_identity"] += 1; c["pool_identity_in_public"] += row is not None
            continue
        if row is not None:
            c["present_same_mass_bits"] += 1
            c["mask_bits_missing_in_public"] += bool(int(tfm[r]) & ~int(T["tfmask"][row]))
        else:
            a1, b1 = run(T, m, 2e-6)
            if s in B.tier_rows(T, a1, b1):
                c["present_mass_differs_in_last_bits"] += 1
            else:
                todo.append((s, bytes(key[r]).decode(), m, int(code[r])))
    c["absent"] = len(todo); ex = []
    for s, k, m, cd in todo[:a.max_absent]:                 # absent: does the public tier hold the same identity under another SMILES?
        a1, b1 = run(T, m, 2e-6)
        if b1 - a1 > 4000:
            c["absent_unchecked_large_run"] += 1; continue
        if any(B.raw_key(x)[0] == k for x in B.tier_rows(T, a1, b1)):
            c["absent_same_identity_other_smiles"] += 1
        else:
            c["absent_unexplained"] += 1; ex.append((s, cd >> B.P_SHIFT, (cd >> B.T_SHIFT) & 0xFF, cd & 0xFFF))
    print(json.dumps(dict(c), indent=1)); print("unexplained examples (smiles, parent row, transform, match):", ex[:8])


def row_hashes(t):
    """One 64-bit hash of the SMILES bytes per row (Python's bytes hash: constant inside one process)."""
    N = len(t["mass"]); off = np.asarray(t["off"]).astype(np.int64); out = np.empty(N, np.int64); step = 1 << 20
    for a0 in range(0, N, step):
        b0 = min(N, a0 + step); raw = bytes(t["smiles"][off[a0]:off[b0]]); o = (off[a0:b0 + 1] - off[a0]).tolist()
        out[a0:b0] = [hash(raw[o[i]:o[i + 1]]) for i in range(b0 - a0)]
    return out


def one(t, r):
    return B.tier_rows(t, int(r), int(r) + 1)[0]


def full(a):
    import multiprocessing as mp
    t0 = time.time(); own_dir = Path(a.out); aux = Path(a.aux); PUB = Path(a.public); O = B.read_tier(own_dir); T = B.read_tier(PUB); No, Np = len(O["mass"]), len(T["mass"])
    names = json.loads((own_dir / "vt_tf_names.json").read_text()); names_p = json.loads((PUB / "vt_tf_names.json").read_text())
    okey = np.load(aux / "vt_key.npy", mmap_mode="r"); ofirst = np.load(aux / "vt_first.npy", mmap_mode="r"); pool_raw = set(np.load(aux / "pool_rawkey.npy").tolist())
    res = dict(rows_own=No, rows_public=Np, transform_names_equal=names == names_p,
               dtypes_equal={k: str(O[k].dtype) == str(T[k].dtype) for k in O}, smiles_bytes=dict(own=int(len(O["smiles"])), public=int(len(T["smiles"]))))
    ho, hp = row_hashes(O), row_hashes(T); assert len(np.unique(ho)) == No and len(np.unique(hp)) == Np, "duplicate SMILES (or a hash collision)"
    _, io, ip = np.intersect1d(ho, hp, assume_unique=True, return_indices=True); nc = len(io)
    only_o = np.setdiff1d(np.arange(No), io, assume_unique=True); only_p = np.setdiff1d(np.arange(Np), ip, assume_unique=True)
    res["exact_smiles"] = dict(shared=nc, own_only=len(only_o), public_only=len(only_p), share_of_public_we_have=nc / Np, share_of_own_they_have=nc / No)
    print("exact SMILES", res["exact_smiles"], f"{time.time() - t0:.0f}s", flush=True)
    s = np.argsort(io); io, ip = io[s], ip[s]
    mo, mp_ = np.asarray(O["mass"])[io], np.asarray(T["mass"])[ip]; no, np_ = np.asarray(O["npar"])[io], np.asarray(T["npar"])[ip]
    to, tp = np.asarray(O["tfmask"])[io], np.asarray(T["tfmask"])[ip]
    res["shared_rows"] = dict(mass_bitwise_equal=float((mo == mp_).mean()), mass_max_abs_diff=float(np.abs(mo - mp_).max()), npar_equal=float((no == np_).mean()),
                              npar_own_larger=float((no > np_).mean()), npar_public_larger=float((no < np_).mean()), tfmask_equal=float((to == tp).mean()),
                              same_relative_order=float((np.diff(ip) > 0).mean()) if nc > 1 else 1.0, public_pc_mean=float(np.asarray(T["pc"])[ip].mean()))
    res["identical_arrays"] = {k: bool(No == Np and str(O[k].dtype) == str(T[k].dtype) and len(O[k]) == len(T[k]) and np.array_equal(np.asarray(O[k]) if k != "smiles" else O[k][:1 << 26], np.asarray(T[k]) if k != "smiles" else T[k][:1 << 26]))
                               for k in ("mass", "off", "npar", "tfmask", "smiles")}
    fn = ["vt_mass.npy", "vt_off.npy", "vt_smiles.npy", "vt_npar.npy", "vt_tfmask.npy", "vt_pc.npy", "vt_tf_names.json"]
    res["file_sha256"] = {f: dict(own=B.sha256(own_dir / f), public=B.sha256(PUB / f)) for f in fn}
    res["files_byte_identical"] = {f: v["own"] == v["public"] for f, v in res["file_sha256"].items()}
    op, pp = np.asarray(O["pc"])[io], np.asarray(T["pc"])[ip]
    res["shared_rows"].update(pc_equal=float((op == pp).mean()), pc_own_mean=float(op.mean()), pc_own_only=int(((op == 1) & (pp == 0)).sum()), pc_public_only=int(((op == 0) & (pp == 1)).sum()))
    res["rows_by_transform"] = {n: dict(own=int(((np.asarray(O["tfmask"]) >> np.uint64(i)) & np.uint64(1)).sum()),
                                        public=int(((np.asarray(T["tfmask"]) >> np.uint64(names_p.index(n))) & np.uint64(1)).sum()) if n in names_p else None) for i, n in enumerate(names)}
    res["npar"] = dict(own=dict(mean=float(np.asarray(O["npar"]).mean()), max=int(np.asarray(O["npar"]).max()), gt1=float((np.asarray(O["npar"]) > 1).mean())),
                       public=dict(mean=float(np.asarray(T["npar"]).mean()), max=int(np.asarray(T["npar"]).max()), gt1=float((np.asarray(T["npar"]) > 1).mean())))
    res["public_pc_mean"] = float(np.asarray(T["pc"]).mean())
    print("shared rows", res["shared_rows"], f"{time.time() - t0:.0f}s", flush=True)
    in_o = np.zeros(No, bool); in_o[io] = True; in_p = np.zeros(Np, bool); in_p[ip] = True
    _S["T"] = T; B._init(None, 64)
    rng = np.random.default_rng(a.seed); P = mp.get_context("fork").Pool(B._workers(), initializer=B._init, initargs=(None, 64))

    def own_has(k, m):                          # identity k among our rows of mass m
        a0, b0 = run(O, m, 2e-6)
        return b0 > a0 and (np.asarray(okey[a0:b0]) == k.encode()).any()

    def pub_has(rows, cap=6000):                # for our rows: is the identity among the public rows of that mass? (None: run too large to check)
        out = [False] * len(rows); tasks = []; at = []
        for i, r in enumerate(rows):
            a0, b0 = run(T, float(O["mass"][r]), 2e-6)
            if b0 - a0 > cap:
                out[i] = None
            elif b0 > a0:
                tasks.append((bytes(okey[r]).decode(), a0, b0)); at.append(i)
        for i, h in zip(at, P.imap(_pub_has, tasks, chunksize=4)):
            out[i] = bool(h)
        return out

    # 200,000 sampled rows per side, by identity
    sp = np.sort(rng.choice(Np, min(Np, a.sample), replace=False)); so = np.sort(rng.choice(No, min(No, a.sample), replace=False))
    kp = keys_of(P, [one(T, r) for r in sp]); mp_s = np.asarray(T["mass"])[sp]
    hit_p = np.array([bool(k) and own_has(k, float(m)) for k, m in zip(kp, mp_s)])
    res["sample_public"] = dict(n=len(sp), we_have_by_identity=float(hit_p.mean()), we_have_by_exact_smiles=float(in_p[sp].mean()), no_key=int(sum(not k for k in kp)),
                                identity_is_pool_structure=int(sum(k.encode() in pool_raw for k in kp if k)))
    miss_o = so[~in_o[so]]; chk = miss_o[:a.max_residual]
    alt = pub_has(chk)
    n_alt = sum(1 for x in alt if x); n_unk = sum(1 for x in alt if x is None); f_alt = n_alt / max(1, len(chk) - n_unk)
    res["sample_own"] = dict(n=len(so), they_have_by_exact_smiles=float(in_o[so].mean()), not_by_smiles=len(miss_o), of_those_checked=len(chk), same_identity_other_smiles=n_alt,
                             unchecked_large_run=n_unk, they_have_by_identity_estimate=float(in_o[so].mean() + (1 - in_o[so].mean()) * f_alt))
    print("samples", res["sample_public"], res["sample_own"], f"{time.time() - t0:.0f}s", flush=True)
    # the rows only one side has, by reason
    rp = only_p if len(only_p) <= a.max_residual else np.sort(rng.choice(only_p, a.max_residual, replace=False)); c = Counter(); ex = []
    kk = keys_of(P, [one(T, r) for r in rp])
    for r, k in zip(rp, kk):
        m = float(T["mass"][r])
        w = "no_key" if not k else "pool_identity" if k.encode() in pool_raw else "we_have_identity_other_smiles" if own_has(k, m) else "we_do_not_have"
        c[w] += 1
        if w == "we_do_not_have" and len(ex) < 40:
            tf = int(T["tfmask"][r]); ex.append(dict(smiles=one(T, r), mass=m, npar=int(T["npar"][r]), transforms=[n for i, n in enumerate(names_p) if (tf >> i) & 1]))
    res["public_only"] = dict(rows=len(only_p), checked=len(rp), reasons=dict(c), examples=ex)
    ro = only_o if len(only_o) <= a.max_residual else np.sort(rng.choice(only_o, a.max_residual, replace=False)); c = Counter(); ex = []; byt = Counter()
    for r, h in zip(ro, pub_has(ro)):
        m = float(O["mass"][r])
        w = "unchecked_large_run" if h is None else "they_have_identity_other_smiles" if h else "they_do_not_have"
        c[w] += 1
        if w == "they_do_not_have":
            cd = int(ofirst[r]); byt[names[(cd >> B.T_SHIFT) & 0xFF]] += 1
            if len(ex) < 40:
                ex.append(dict(smiles=one(O, r), mass=m, npar=int(O["npar"][r]), parent_row=cd >> B.P_SHIFT, transform=names[(cd >> B.T_SHIFT) & 0xFF], match=cd & 0xFFF))
    res["own_only"] = dict(rows=len(only_o), checked=len(ro), reasons=dict(c), they_do_not_have_by_first_transform=dict(byt), examples=ex)
    P.close(); P.join()
    print("residuals", res["public_only"]["reasons"], res["own_only"]["reasons"], f"{time.time() - t0:.0f}s", flush=True)
    # metric key (tautomer-canonical): rows the reader drops at read time because their key is a pool key
    import pandas as pd
    pool_score = set(pd.read_parquet(Path(a.pool_dir) / "pool_meta.parquet", columns=["key"]).key.astype(object).tolist())
    with mp.get_context("fork").Pool(B._workers(), initializer=_score_init, initargs=(a.code_dir,)) as P2:
        for side, t, n in (("own", O, No), ("public", T, Np)):
            rows = np.sort(rng.choice(n, min(n, a.score_sample), replace=False)); smis = [one(t, r) for r in rows]
            ks = [k for part in P2.imap(_score_keys, [smis[i:i + 100] for i in range(0, len(smis), 100)]) for k in part]
            res[f"metric_key_{side}"] = dict(n=len(ks), no_key=int(sum(not k for k in ks)), key_is_pool_key=float(np.mean([k in pool_score for k in ks])))
    res["seconds"] = round(time.time() - t0, 1)
    (aux / a.report).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("rows_by_transform", "public_only", "own_only", "file_sha256")}, indent=1), flush=True)


# the public runner's table (vt_runner.py, TF_LOGODDS: "log-odds that a product of transform t is itself a known pool structure (measured on the tier)"), copied as data
PUBLIC_TF_LOGODDS = [0.3349, 0.012, -0.5537, 1.5497, 0.8356, 0.4212, 0.9076, 1.1692, 0.7372, -2.5843, 0.8339, -0.707, -0.4079, -1.5684, -3.6609, -1.2318, -1.8971, -2.153,
                     -1.303, 2.864, 0.7239, 0.5063, 1.513, -1.8454, -0.5629, -2.5182, -0.2552, -1.5874, -1.9209, -1.8493, -1.686, -1.3101, 2.9383, 2.6771, 2.7168, 2.4284,
                     3.7848, 4.179, 4.0729, 4.0958, 3.4503, 4.0102, 3.9344, 2.7271, 3.4293]


def logodds(a):
    """Our own route table: ln(pool structures among the products of transform t / other products of t) minus the same over all products."""
    own_dir = Path(a.out); aux = Path(a.aux); names = json.loads((own_dir / "vt_tf_names.json").read_text())
    tf = np.asarray(np.load(own_dir / "vt_tfmask.npy", mmap_mode="r")); z = np.load(aux / "pool_hits.npz")
    o = np.argsort(z["pool_row"], kind="stable"); pr = z["pool_row"][o]; st = np.flatnonzero(np.r_[True, pr[1:] != pr[:-1]])
    pos_tf = np.bitwise_or.reduceat(z["tfmask"][o], st); N, P = len(tf), len(pos_tf); base = np.log(P / N); out = {}
    for t, n in enumerate(names):
        neg = int(((tf >> np.uint64(t)) & np.uint64(1)).sum()); pos = int(((pos_tf >> np.uint64(t)) & np.uint64(1)).sum())
        out[n] = dict(pool=pos, other=neg, logodds=round(float(np.log(max(pos, 0.5) / max(neg, 0.5)) - base), 4), public=PUBLIC_TF_LOGODDS[t])
    d = np.array([v["logodds"] - v["public"] for v in out.values()])
    res = dict(tier_rows=N, pool_structures_derived=P, base_rate=P / (P + N), max_abs_diff_to_public=float(np.abs(d).max()), mean_diff_to_public=float(d.mean()), table=out)
    (aux / "TF_LOGODDS.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "table"}), flush=True)
    print("own:", [v["logodds"] for v in out.values()], flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--preflight"); ap.add_argument("--full", action="store_true"); ap.add_argument("--logodds", action="store_true")
    ap.add_argument("--out", default=str(B.ROOT / "v1")); ap.add_argument("--aux", default=None)
    ap.add_argument("--pool-dir", default=str(B.POOL_DIR)); ap.add_argument("--code-dir", default=str(B.CODE_DIR))
    ap.add_argument("--n", type=int, default=30000); ap.add_argument("--max-absent", type=int, default=300)
    ap.add_argument("--sample", type=int, default=200000); ap.add_argument("--max-residual", type=int, default=20000); ap.add_argument("--score-sample", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--public", default=str(PUB)); ap.add_argument("--report", default="COMPARE_PUBLIC.json")
    a = ap.parse_args(); a.aux = a.aux or a.out.rstrip("/") + "_aux"
    if a.preflight:
        preflight(a)
    if a.full:
        full(a)
    if a.logodds:
        logodds(a)


if __name__ == "__main__":
    main()
