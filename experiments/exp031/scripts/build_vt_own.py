"""EXP031: our own build of the "virtual natural-product tier" (one-step derivatives of the candidate pool).

The public tier (Kaggle dataset ishankarnick/casmi26-vt0, CC-BY-NC-SA-4.0) ships without build code. This script builds the same kind of library
from the same open inputs, with every rule written down, in the public tier's file layout, so that the public reader (vt_core._tier / window) can
load our directory unchanged.

Inputs (read only):
  pool   <pool-dir>/pool_meta.parquet   the pipeline's candidate pool (710,701 structures: train, COCONUT, LOTUS), columns key / smiles / mass
  table  <code-dir>/casmi/derive.py     the pipeline's transform table `_TRANSFORMS` (reaction SMARTS); a transform whose SMARTS repeats an earlier
                                        one is skipped (`dehexose2` = `dehexose`), which leaves 45 transforms = 45 mask bits. <code-dir> is our
                                        own byte-identical copy (vt_own/code, made by --stage-code from casmi26-v3-models/code/casmi, source
                                        and sha256 in SOURCE.json): nothing is imported from, or written into, an input root
No test-set file, no spectrum, no NIST data is read.

Rules (each one was checked against the public tier's rows on 2026-11-28, see vt_own_compare.py; none of them was chosen with the test set):
  parents      pool rows with monoisotopic mass 100 .. 1100 (--min-parent-mass, --max-parent-mass: 697,182 of the 710,701); the pool is in mass
               order, a parent's index is its pool row
  products     for every transform t, in table order: RunReactants on the parent, first product of each match, SanitizeMol, canonical SMILES;
               the same SMILES counts once; at most 64 distinct products per (parent, transform), in match order (--cap; the default of
               derive.apply_transform). One step only.
  identity     the plain InChIKey block 1 of the product SMILES (14 letters, no tautomer canonicalisation = the pipeline's chem.raw_key).
               Products without a key are dropped. NOT the metric's tautomer-canonical key (chem.score_key): the reader computes that one itself
               at read time and drops pool keys and duplicates there.
  duplicates   one row per identity. Its SMILES and mass come from the first product in (parent row, transform, match) order;
               npar = number of products with the identity, one per (parent, transform, distinct product SMILES): the public tier's count
               (its docstring says "number of pool parents"; the two differ for 0.14 % of the rows, the distinct-parent count is kept in
               aux vt_nparents.npy); tfmask bit t = some parent gives the identity by transform t.
  pool removal identities of pool structures (all 710,701 rows) are removed; they are kept aside (pool_hits.npz) as the positives of a learned prior.
  order        monoisotopic mass ascending (RDKit ExactMolWt of the first product's molecule as the reaction returns it), ties in first-product order.

Against the public tier (vt_own_compare.py --full, <out>_aux/COMPARE_PUBLIC.json): the same 47,702,392 rows, every SMILES string identical, the same
transform mask on every row. Two things we could not reproduce, neither of which the reader can see: the public order of rows INSIDE a run of equal
mass follows no rule we found (ours is the first-product order), and 1.1 % of the public masses differ from ours in the last bit (at most 2.3e-13 Da,
concentrated on the products of under 1 % of the parents).

Files written by --merge (dtypes as in the public tier): vt_mass.npy float64 (N), vt_off.npy uint64 (N+1), vt_smiles.npy uint8 (ASCII blob),
vt_npar.npy uint16 (clipped at 65535), vt_tfmask.npy uint64, vt_pc.npy uint8 (zeros: no PubChem flag is built here, see vt_own_pc.py),
vt_tf_names.json, MANIFEST.json; next to them <out>_aux/: vt_key.npy (S14 identity per row), vt_first.npy (uint64 code of the first product:
parent row << 20 | transform << 12 | match), vt_nparents.npy (uint16 distinct parents), pool_rawkey.npy, pool_hits.npz, BUILD_STATS.json.

Usage (CPU only; at most 8 worker processes):
  build_vt_own.py --stage-code                          copy casmi/{__init__,chem,derive}.py into vt_own/code (once)
  build_vt_own.py --pool-keys                           identities of the pool rows (once)
  build_vt_own.py --shard I --of N [--sample K]         one shard (I = 'env': SLURM_ARRAY_TASK_ID); parents are dealt round-robin
  build_vt_own.py --merge --of N                        all shards -> <out> (default vt_own/v1)
  build_vt_own.py --verify                              re-read <out> the way the reader does and check it
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True     # nothing is ever written next to imported code (the input roots are hash-checked by the replays)

import numpy as np  # noqa: E402

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
ASSETS = D31 / "inputs/n2m_mini/casmi26-attributed-v4g-reproduction-assets"
POOL_DIR = ASSETS / "casmi26-v2-pool"
CODE_SRC = ASSETS / "casmi26-v3-models/code"     # the pipeline's code package: read once by --stage-code, never imported from the input root
ROOT = D31 / "vt_own"
CODE_DIR = ROOT / "code"                         # our byte-identical copy of casmi/{__init__,chem,derive}.py; the build imports the table from here
STAGED = ("__init__.py", "chem.py", "derive.py")
P_SHIFT, T_SHIFT = 20, 12          # first-product code = parent row << 20 | transform << 12 | match index
LICENCES = {
    "pool": "Kaggle dataset ahmedberatozer/casmi26-v2-pool (card licence 'Other': use under the source licences, non-commercial, with attribution). "
            "Sources: CASMI 2026 competition train structures (competition rules; CC BY-NC components: NON-COMMERCIAL), COCONUT (CC BY 4.0), "
            "LOTUS (CC0 1.0 through Wikidata; the frozen Zenodo exports are CC BY 4.0).",
    "table": "Kaggle dataset ahmedberatozer/casmi26-v3-models, code/casmi/derive.py (card licence 'Other', as above; the v4g notebook code is Apache 2.0).",
    "result": "A derivative of the pool: the non-commercial restriction of the competition train structures carries over. No NIST data, no test-set data.",
}
_G: dict = {}


def sha256(path, buf=1 << 24) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(buf)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def stage_code(a):
    """Copy the three files the table needs out of the pipeline's package (read only) and record where they came from."""
    src = Path(a.code_src) / "casmi"; dst = Path(a.code_dir) / "casmi"; dst.mkdir(parents=True, exist_ok=True); rec = {}
    for f in STAGED:
        data = (src / f).read_bytes(); (dst / f).write_bytes(data)
        rec[f] = dict(source=str(src / f), sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
    (Path(a.code_dir) / "SOURCE.json").write_text(json.dumps(rec, indent=1))
    print("staged", {f: r["sha256"][:12] for f, r in rec.items()}, "->", dst, flush=True)


def staged_source(code_dir):
    """The staged copy must still be the recorded source bytes."""
    rec = json.loads((Path(code_dir) / "SOURCE.json").read_text())
    for f, r in rec.items():
        assert sha256(Path(code_dir) / "casmi" / f) == r["sha256"], f"staged {f} changed"
    return rec


def load_table(code_dir):
    """-> (names, smarts) of the pipeline's transform table, repeated SMARTS skipped."""
    code_dir = Path(code_dir).resolve()
    assert sys.dont_write_bytecode and (D31 / "inputs") not in code_dir.parents, f"never import from an input root: {code_dir}"
    staged_source(code_dir)
    sys.path.insert(0, str(code_dir))
    from casmi import derive
    names, smarts, seen = [], [], set()
    for n, (s, _delta) in derive._TRANSFORMS.items():
        if s in seen:
            continue
        seen.add(s); names.append(n); smarts.append(s)
    assert len(names) <= 64, len(names)
    return names, smarts


def load_pool(pool_dir, columns=("smiles", "mass")):
    import pandas as pd
    m = pd.read_parquet(Path(pool_dir) / "pool_meta.parquet", columns=list(columns))
    return {c: (m[c].to_numpy(np.float64) if c == "mass" else m[c].astype(object).tolist()) for c in columns}


# ---------------------------------------------------------------------------------------------------------------- workers
def _init(smarts, cap):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import AllChem, Descriptors
    RDLogger.DisableLog("rdApp.*")
    _G.update(Chem=Chem, mw=Descriptors.ExactMolWt, rxn=[AllChem.ReactionFromSmarts(s) for s in (smarts or [])], cap=cap)


def raw_key(smiles):
    """InChIKey block 1 of the SMILES as written (the pipeline's chem.raw_key), or None."""
    Chem = _G["Chem"]
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return None, None
        ik = Chem.MolToInchiKey(mol)
        return (ik[:14], mol) if ik and len(ik) >= 14 else (None, None)
    except Exception:
        return None, None


def derive_parent(smiles, st):
    """One parent -> {identity: [local code, product SMILES, mass, transform mask, products]}; the first product of an identity keeps SMILES and
    mass; products = number of (transform, distinct product SMILES) of this parent that have the identity."""
    Chem = _G["Chem"]; cap = _G["cap"]; mw = _G["mw"]
    best = {}; info = {}
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        st["parent_unparsed"] += 1
        return best
    for t, rxn in enumerate(_G["rxn"]):
        try:
            prods = rxn.RunReactants((mol,))
        except Exception:
            st["run_error"] += 1
            continue
        seen = set(); j = 0
        for p in prods:
            q = p[0]
            try:
                Chem.SanitizeMol(q); s = Chem.MolToSmiles(q)
            except Exception:
                st["unsanitisable"] += 1
                continue
            if s in seen:
                continue
            if j >= cap:                       # the 65th distinct product of this (parent, transform): not kept
                st["capped_pairs"] += 1
                break
            seen.add(s)
            if s not in info:
                info[s] = raw_key(s)[0]
            k = info[s]
            st["tf"][t] += 1
            if k is None:
                st["no_key"] += 1
            else:
                r = best.get(k)
                if r is None:                  # mass of the product molecule as the reaction returns it (the public tier's masses, to the last bit)
                    best[k] = [(t << T_SHIFT) | j, s, float(mw(q)), 1 << t, 1]
                else:
                    r[3] |= 1 << t; r[4] += 1
            j += 1
    return best


def _chunk(task):
    st = dict(parent_unparsed=0, run_error=0, unsanitisable=0, capped_pairs=0, no_key=0, tf=[0] * len(_G["rxn"]), parents=len(task))
    keys, code, mass, tfm, smi, nocc = [], [], [], [], [], []
    for p, s in task:
        for k, (c, ps, m, tm, no) in derive_parent(s, st).items():
            keys.append(k); code.append((p << P_SHIFT) | c); mass.append(m); tfm.append(tm); smi.append(ps.encode("ascii")); nocc.append(no)
    return (np.array(keys, dtype="S14"), np.array(code, np.uint64), np.array(mass, np.float64), np.array(tfm, np.uint64),
            np.array([len(x) for x in smi], np.uint32), np.frombuffer(b"".join(smi), np.uint8), np.array(nocc, np.uint16), st)


def _pool_key_chunk(smis):
    return [raw_key(s)[0] or "" for s in smis]


def _verify_row(task):
    """A tier row derived again from its first parent: same identity, SMILES, mass, transform bit and first-product code?"""
    s, key, mass, tf, c, parent = task
    kk, mol = raw_key(s); tt = (c >> T_SHIFT) & 0xFF
    again = derive_parent(parent, dict(parent_unparsed=0, run_error=0, unsanitisable=0, capped_pairs=0, no_key=0, tf=[0] * len(_G["rxn"])))
    return bool(kk is not None and kk.encode() == key and abs(float(_G["mw"](mol)) - mass) < 1e-9 and (tf >> tt) & 1
                and kk in again and again[kk][1] == s and again[kk][2] == mass and again[kk][0] == (c & ((1 << P_SHIFT) - 1)))


def _workers():
    return max(1, min(8, int(os.environ.get("SLURM_CPUS_PER_TASK", "8"))))


def _pool(smarts, cap):
    import multiprocessing as mp
    return mp.get_context("fork").Pool(_workers(), initializer=_init, initargs=(smarts, cap))


# ---------------------------------------------------------------------------------------------------------------- steps
def pool_keys(a):
    out = Path(a.aux); out.mkdir(parents=True, exist_ok=True)
    smis = load_pool(a.pool_dir, ("smiles",))["smiles"]; t0 = time.time()
    chunks = [smis[i:i + 2000] for i in range(0, len(smis), 2000)]
    with _pool(None, a.cap) as P:
        keys = [k for part in P.imap(_pool_key_chunk, chunks) for k in part]
    arr = np.array(keys, dtype="S14"); assert len(arr) == len(smis)
    np.save(out / "pool_rawkey.npy", arr)
    print(f"pool identities: {len(arr)} rows, {int((arr == b'').sum())} without a key, {len(np.unique(arr))} distinct, {time.time() - t0:.0f}s", flush=True)


def shard_path(a, i):
    tag = f"s{a.sample}_" if a.sample else ""
    return Path(a.shards) / f"shard_{tag}{i:03d}of{a.of:03d}.npz"


def parents(a, mass):
    sel = np.flatnonzero((mass >= a.min_parent_mass) & (mass <= a.max_parent_mass))
    if a.sample:                                # preflight: a seeded random subset of the parents
        sel = np.sort(np.random.default_rng(a.seed).choice(sel, a.sample, replace=False))
    return sel


def shard(a):
    i = int(os.environ["SLURM_ARRAY_TASK_ID"]) if a.shard == "env" else int(a.shard)
    assert 0 <= i < a.of, (i, a.of)
    out = shard_path(a, i); out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.with_suffix(".json").exists():
        print("exists:", out); return
    names, smarts = load_table(a.code_dir); pool = load_pool(a.pool_dir)
    mine = parents(a, pool["mass"])[i::a.of]; t0 = time.time()
    tasks = [[(int(p), pool["smiles"][p]) for p in mine[c:c + a.chunk]] for c in range(0, len(mine), a.chunk)]
    print(f"shard {i}/{a.of}: {len(mine)} parents, {len(tasks)} chunks, {_workers()} workers, {len(names)} transforms, cap {a.cap}", flush=True)
    parts = []; tot = dict(parent_unparsed=0, run_error=0, unsanitisable=0, capped_pairs=0, no_key=0, parents=0); tf = np.zeros(len(names), np.int64)
    with _pool(smarts, a.cap) as P:
        for n, r in enumerate(P.imap_unordered(_chunk, tasks)):
            st = r[-1]; parts.append(r[:-1]); tf += np.array(st.pop("tf"))
            for k, v in st.items():
                tot[k] += v
            if (n + 1) % 20 == 0 or n + 1 == len(tasks):
                print(f"  {n + 1}/{len(tasks)} chunks, {sum(len(x[0]) for x in parts)} records, {time.time() - t0:.0f}s", flush=True)
    arr = [np.concatenate([x[c] for x in parts]) if parts else np.zeros(0) for c in range(7)]
    tmp = out.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, key=arr[0], code=arr[1], mass=arr[2], tfmask=arr[3], slen=arr[4], smiles=arr[5], nocc=arr[6])
    os.replace(tmp, out)
    stats = dict(shard=i, of=a.of, sample=a.sample, seed=a.seed, cap=a.cap, min_parent_mass=a.min_parent_mass, max_parent_mass=a.max_parent_mass, records=int(len(arr[0])),
                 products_by_transform=dict(zip(names, tf.tolist())), products=int(tf.sum()), seconds=round(time.time() - t0, 1), **tot)
    out.with_suffix(".json").write_text(json.dumps(stats, indent=1))        # written last: the shard is complete
    print(json.dumps({k: v for k, v in stats.items() if k != "products_by_transform"}), flush=True)


def key_words(key):
    """S14 -> two uint64 whose (hi, lo) order is the byte order of the key."""
    kb = np.frombuffer(np.ascontiguousarray(key).tobytes(), np.uint8).reshape(-1, 14)
    hi = np.ascontiguousarray(kb[:, :8]).view(">u8").ravel().astype(np.uint64)
    lo8 = np.zeros((len(kb), 8), np.uint8); lo8[:, :6] = kb[:, 8:]
    return hi, lo8.view(">u8").ravel().astype(np.uint64)


def merge_arrays(key, code, mass, tfm, nocc, pool_key):
    """Records (one per parent and identity) -> rows. Returns dict(rep, npar, nparents, tfmask, in_pool, pool_row, order, mass_spread)."""
    R = len(key); hi, lo = key_words(key)
    perm = np.lexsort((code, lo, hi)); hs, ls = hi[perm], lo[perm]
    new = np.ones(R, bool); new[1:] = (hs[1:] != hs[:-1]) | (ls[1:] != ls[:-1])
    starts = np.flatnonzero(new); del hs, ls, hi, lo
    rep = perm[starts]                                         # first product of every identity
    nparents = np.diff(np.append(starts, R)).astype(np.int64)                                  # distinct parents of the identity
    npar = np.add.reduceat(nocc[perm].astype(np.int64), starts) if R else np.zeros(0, np.int64)  # its products, as the public tier counts them
    tf = np.bitwise_or.reduceat(tfm[perm], starts) if R else np.zeros(0, np.uint64)
    ms = mass[perm]; spread = (np.maximum.reduceat(ms, starts) - np.minimum.reduceat(ms, starts)) if R else np.zeros(0)
    ukey = key[rep]                                            # ascending
    pk = np.asarray(pool_key); prow = np.flatnonzero(pk != b""); pk = pk[prow]
    pos = np.searchsorted(ukey, pk); ok = pos < len(ukey); ok[ok] = ukey[pos[ok]] == pk[ok]
    in_pool = np.zeros(len(ukey), bool); in_pool[pos[ok]] = True
    pool_row = np.full(len(ukey), -1, np.int64); pool_row[pos[ok][::-1]] = prow[ok][::-1]      # lowest pool row of an identity
    keep = np.flatnonzero(~in_pool)
    order = keep[np.lexsort((code[rep[keep]], mass[rep[keep]]))]                               # mass, then first-product order
    return dict(rep=rep, npar=npar, nparents=nparents, tfmask=tf, in_pool=in_pool, pool_row=pool_row, order=order, mass_spread=spread, perm=perm, starts=starts)


def write_tier(out, names, mass, smiles_start, slen, blob, npar, tfm, pc=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); N = len(mass)
    assert N == 0 or (np.diff(mass) >= 0).all()
    off = np.zeros(N + 1, np.uint64); off[1:] = np.cumsum(slen.astype(np.uint64))
    np.save(out / "vt_mass.npy", mass.astype(np.float64)); np.save(out / "vt_off.npy", off)
    np.save(out / "vt_npar.npy", np.minimum(npar, 65535).astype(np.uint16)); np.save(out / "vt_tfmask.npy", tfm.astype(np.uint64))
    np.save(out / "vt_pc.npy", np.zeros(N, np.uint8) if pc is None else pc.astype(np.uint8))
    (out / "vt_tf_names.json").write_text(json.dumps(names))
    sm = np.lib.format.open_memmap(out / "vt_smiles.npy", mode="w+", dtype=np.uint8, shape=(int(off[-1]),))
    step = 1 << 20
    for a0 in range(0, N, step):
        s = smiles_start[a0:a0 + step].astype(np.int64); ln = slen[a0:a0 + step].astype(np.int64); tot = int(ln.sum())
        idx = np.repeat(s - (np.cumsum(ln) - ln), ln) + np.arange(tot, dtype=np.int64)
        sm[int(off[a0]):int(off[a0]) + tot] = blob[idx]
    sm.flush(); del sm


def merge(a):
    t0 = time.time(); out = Path(a.out); aux = Path(a.aux); aux.mkdir(parents=True, exist_ok=True)
    names, smarts = load_table(a.code_dir)
    files = [shard_path(a, i) for i in range(a.of)]
    stats = [json.loads(f.with_suffix(".json").read_text()) for f in files]          # fails if a shard is missing or incomplete
    assert all(s["of"] == a.of and s["cap"] == a.cap and s["min_parent_mass"] == a.min_parent_mass and s["max_parent_mass"] == a.max_parent_mass
               and s["sample"] == a.sample and s["seed"] == a.seed for s in stats)
    pool = load_pool(a.pool_dir, ("mass",)); n_par = len(parents(a, pool["mass"]))
    assert sum(s["parents"] for s in stats) == n_par, (sum(s["parents"] for s in stats), n_par)
    cols = {c: [] for c in ("key", "code", "mass", "tfmask", "slen", "smiles", "nocc")}
    for f, s in zip(files, stats):
        z = np.load(f, allow_pickle=False)
        for c in cols:
            cols[c].append(z[c])
        assert len(cols["key"][-1]) == s["records"], f
    key, code, mass, tfm, slen, blob, nocc = (np.concatenate(cols[c]) for c in ("key", "code", "mass", "tfmask", "slen", "smiles", "nocc")); del cols
    R = len(key); start = np.cumsum(slen.astype(np.int64)) - slen
    assert int(slen.sum()) == len(blob) and len(np.unique(code)) == R
    print(f"merge: {R} records from {a.of} shards, {n_par} parents, {time.time() - t0:.0f}s", flush=True)
    pkf = aux / "pool_rawkey.npy"
    pool_key = np.load(pkf, allow_pickle=False); assert len(pool_key) == len(pool["mass"]), "pool identities do not match the pool"
    g = merge_arrays(key, code, mass, tfm, nocc, pool_key); rep, o = g["rep"], g["order"]
    print(f"merge: {len(rep)} identities, {int(g['in_pool'].sum())} are pool structures, {len(o)} rows, {time.time() - t0:.0f}s", flush=True)
    write_tier(out, names, mass[rep[o]], start[rep[o]], slen[rep[o]], blob, g["npar"][o], g["tfmask"][o])
    np.save(aux / "vt_key.npy", key[rep[o]]); np.save(aux / "vt_first.npy", code[rep[o]]); np.save(aux / "vt_nparents.npy", np.minimum(g["nparents"][o], 65535).astype(np.uint16))
    # derivatives that are pool structures: the positives of a learned prior (one record per parent and pool structure)
    gid = np.repeat(np.arange(len(rep)), g["nparents"]); hit = g["in_pool"][gid]; rec = g["perm"][hit]
    np.savez_compressed(aux / "pool_hits.npz", parent=(code[rec] >> np.uint64(P_SHIFT)).astype(np.int32), pool_row=g["pool_row"][gid[hit]].astype(np.int32),
                        tfmask=tfm[rec], mass=mass[rec], products=nocc[rec])
    tf_rows = {n: int(((g["tfmask"][o] >> np.uint64(t)) & np.uint64(1)).sum()) for t, n in enumerate(names)}
    tot = {k: int(sum(s[k] for s in stats)) for k in ("parents", "products", "records", "parent_unparsed", "run_error", "unsanitisable", "capped_pairs", "no_key")}
    build = dict(rows=int(len(o)), identities=int(len(rep)), identities_in_pool=int(g["in_pool"].sum()), pool_hit_records=int(hit.sum()),
                 identities_with_mass_spread=int((g["mass_spread"] > 1e-6).sum()), npar_max=int(g["npar"][o].max()), npar_gt1=int((g["npar"][o] > 1).sum()),
                 npar_sum=int(g["npar"][o].sum()), nparents_max=int(g["nparents"][o].max()), nparents_gt1=int((g["nparents"][o] > 1).sum()), rows_npar_ne_nparents=int((g["npar"][o] != g["nparents"][o]).sum()),
                 rows_by_transform=tf_rows, products_by_transform={n: int(sum(s["products_by_transform"][n] for s in stats)) for n in names},
                 shard_seconds=[s["seconds"] for s in stats], **tot)
    (aux / "BUILD_STATS.json").write_text(json.dumps(build, indent=1))
    import rdkit
    code_files = [Path(__file__).resolve()]
    man = dict(
        name="EXP031 own virtual natural-product tier", built_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), rows=int(len(o)),
        code_commit="PLACEHOLDER: fill in when build_vt_own.py is committed", code_sha256={p.name: sha256(p) for p in code_files},
        command=" ".join(sys.argv), software=dict(python=sys.version.split()[0], rdkit=rdkit.__version__, numpy=np.__version__),
        parameters=dict(min_parent_mass=a.min_parent_mass, max_parent_mass=a.max_parent_mass, cap_per_parent_transform=a.cap, shards=a.of, sample=a.sample, identity="InChIKey block 1 of the product SMILES (no tautomer canonicalisation)",
                        pool_removal="identity of any pool row", npar="number of products (parent, transform, distinct product SMILES) with the row's identity; distinct parents: aux vt_nparents.npy", order="mass ascending, ties in (parent row, transform, match) order of the first product",
                        transforms=names),
        inputs=dict(pool=dict(path=str(Path(a.pool_dir) / "pool_meta.parquet"), sha256=sha256(Path(a.pool_dir) / "pool_meta.parquet"), rows=len(pool["mass"]), parents=n_par, licence=LICENCES["pool"]),
                    table=dict(path=str(Path(a.code_dir) / "casmi/derive.py"), sha256=sha256(Path(a.code_dir) / "casmi/derive.py"), licence=LICENCES["table"],
                               staged_from=staged_source(a.code_dir))),
        licence=LICENCES["result"], test_set_used=False, nist_data_used=False,
        vt_pc="zeros: no PubChem membership flag was built (the public tier's flag is 1 for about 1 % of its rows)",
        files={p.name: dict(bytes=p.stat().st_size, sha256=sha256(p)) for p in sorted(out.glob("vt_*"))},
        aux={p.name: dict(bytes=p.stat().st_size, sha256=sha256(p)) for p in sorted(aux.iterdir()) if p.is_file() and p.name != "COMPARE_PUBLIC.json"},
        build=build)
    (out / "MANIFEST.json").write_text(json.dumps(man, indent=1))
    print(json.dumps({k: v for k, v in build.items() if not k.endswith("by_transform") and k != "shard_seconds"}), flush=True)
    print(f"merge done: {len(o)} rows -> {out}, {time.time() - t0:.0f}s", flush=True)


def read_tier(d):
    """The reader's view of a tier directory (same files, same slicing as vt_core._tier / window)."""
    d = Path(d)
    return {k: np.load(d / f"vt_{k}.npy", mmap_mode="r", allow_pickle=False) for k in ("mass", "off", "smiles", "pc", "npar", "tfmask")}


def tier_rows(t, a, b):
    off = np.asarray(t["off"][a:b + 1]).astype(np.int64); raw = bytes(t["smiles"][off[0]:off[-1]]); base = off[0]
    return [raw[off[i] - base:off[i + 1] - base].decode("ascii") for i in range(b - a)]


def verify(a):
    out = Path(a.out); aux = Path(a.aux); t = read_tier(out); N = len(t["mass"]); names = json.loads((out / "vt_tf_names.json").read_text())
    want = dict(mass="float64", off="uint64", smiles="uint8", pc="uint8", npar="uint16", tfmask="uint64")
    assert {k: str(v.dtype) for k, v in t.items()} == want, {k: str(v.dtype) for k, v in t.items()}
    assert len(t["off"]) == N + 1 and all(len(t[k]) == N for k in ("pc", "npar", "tfmask")) and int(t["off"][0]) == 0 and int(t["off"][-1]) == len(t["smiles"])
    mass = np.asarray(t["mass"]); off = np.asarray(t["off"]).astype(np.int64)
    assert (np.diff(mass) >= 0).all() and (np.diff(off) > 0).all() and int(np.asarray(t["npar"]).min()) >= 1
    tf = np.asarray(t["tfmask"]); assert int(tf.min()) > 0 and int(tf.max()) < (1 << len(names))
    key = np.load(aux / "vt_key.npy", mmap_mode="r"); first = np.load(aux / "vt_first.npy", mmap_mode="r"); pk = np.load(aux / "pool_rawkey.npy")
    assert len(key) == N and len(first) == N
    k = np.asarray(key); assert len(np.unique(k)) == N, "duplicate identities"
    assert not np.isin(k, pk[pk != b""]).any(), "a pool identity is in the tier"
    man = json.loads((out / "MANIFEST.json").read_text()); assert man["rows"] == N
    for f, m in man["files"].items():
        assert (out / f).stat().st_size == m["bytes"], f
    names2, smarts = load_table(a.code_dir); assert names2 == names
    pool = load_pool(a.pool_dir, ("smiles",)); rng = np.random.default_rng(1); rows = np.sort(rng.choice(N, min(N, a.verify_rows), replace=False))
    tasks = []
    for r in rows:
        c = int(first[r]); tasks.append((tier_rows(t, int(r), int(r) + 1)[0], bytes(key[r]), float(mass[r]), int(tf[r]), c, pool["smiles"][c >> P_SHIFT]))
    with _pool(smarts, a.cap) as P:
        res = P.map(_verify_row, tasks, chunksize=20)
    n = len(res); bad = n - int(sum(res))
    print(f"verify: {N} rows, layout and dtypes as the public tier, identities unique, none in the pool; {n} sampled rows re-derived from their first parent, {bad} wrong", flush=True)
    assert bad == 0
    (aux / "VERIFY.json").write_text(json.dumps(dict(rows=N, sampled=n, wrong=bad, manifest_sha256=sha256(out / "MANIFEST.json"))))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pool-keys", action="store_true"); ap.add_argument("--shard"); ap.add_argument("--merge", action="store_true"); ap.add_argument("--verify", action="store_true")
    ap.add_argument("--of", type=int, default=12); ap.add_argument("--sample", type=int, default=0); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cap", type=int, default=64); ap.add_argument("--min-parent-mass", type=float, default=100.0); ap.add_argument("--max-parent-mass", type=float, default=1100.0)
    ap.add_argument("--chunk", type=int, default=200)
    ap.add_argument("--pool-dir", default=str(POOL_DIR)); ap.add_argument("--code-dir", default=str(CODE_DIR))
    ap.add_argument("--stage-code", action="store_true"); ap.add_argument("--code-src", default=str(CODE_SRC))
    ap.add_argument("--shards", default=str(ROOT / "shards")); ap.add_argument("--out", default=str(ROOT / "v1")); ap.add_argument("--aux", default=None)
    ap.add_argument("--verify-rows", type=int, default=20000)
    a = ap.parse_args()
    a.aux = a.aux or a.out.rstrip("/") + "_aux"
    assert 1 <= a.cap <= (1 << T_SHIFT)
    if a.stage_code:
        stage_code(a)
    if a.pool_keys:
        pool_keys(a)
    if a.shard is not None:
        shard(a)
    if a.merge:
        merge(a)
    if a.verify:
        verify(a)


if __name__ == "__main__":
    main()
