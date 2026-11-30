"""EXP031: our own learned prior for the own virtual tier (vt_own/v1): one log-odds per row that the derivative is a real, reported structure.

The public prior (ishankarnick/casmi26-vtlp, CC-BY-NC-SA-4.0) ships without build code. This is our own, version 1. Nothing public enters it: not
the public tier, not its PubChem flag, not its priors (those are only compared afterwards, in vt_own_prior_compare.py).

Idea (the public card's, done our way): the pool tells us which one-step derivatives are known. A derivative that is itself a pool structure is a
positive, every other derivative (= every row of the tier) a negative, and a model learns from how a derivative was made what a known one looks like.
  labels    1 = the 252,141 pool structures that some pool parent gives in one step (v1_aux/pool_hits.npz), 0 = the 47,702,392 tier rows.
            A pool structure is never its own parent, so its route features come from the other pool rows only (leave-one-out by construction).
  features  route: 45 transform bits, their number, npar, distinct parents, transform and match index of the first product, and how many
                   derivatives start from the same (first parent, transform) and from the same first parent;
            product: mass, SMILES length and 27 RDKit counts and descriptors of the product SMILES. For the positives the SMILES is derived again
                   from the first parent, exactly like a tier row's (never the pool's own SMILES or any other pool metadata of the product);
            first parent: mass, heavy atoms, source, NP-likeness (pool_meta), and the mass step parent -> product;
            PubChem: 1 = the identity is the identity of a PubChem-tier structure (our own flag, rule below, same for both classes).
  model     LightGBM, binary log-loss, 5 folds; a row's fold is the fold of its first parent, so a parent never has derivatives on both sides.
            Trained on all positives and a seeded 10 % of the negatives of the other four folds (one tenth of those parents held back for early
            stopping). The model's log-odds z are then set back to the true base rate:  log-odds = z + ln(0.1)
            (the odds learned with a share r of the negatives are 1/r too high). No other rescaling.
  output    the out-of-fold log-odds of every tier row, float16, in the row order of vt_own/v1.

PubChem flag used here (vt_pc_own2.npy): identity (InChIKey block 1 of the SMILES) equal to the identity of ANY row of the pipeline's PubChem tier,
with no mass condition. v1's vt_pc.npy compares only within 1e-4 Da and so misses net-charged rows; this file is the corrected flag (v1 is not changed).

Version 2 (`--version 2`, written to vt_own/lp2 as vt_lp_own2.npy; version 1 is not changed by it): the same labels, folds, sampling and model,
with two changes to the features: the PubChem flag is left out (no PubChem file is read at all), and the product's 512-bit Morgan fingerprint
(radius 2, RDKit generator, no chirality) is added. Why: v1 is close to a PubChem flag (85 % of its top 1 % of rows are PubChem rows), so it lifts
structures the pipeline's own PubChem channel already offers and is nearly flat over the new structures the tier exists for (hidden readings of
2026-11-29: N2W .502 against .509 with the public prior). Version 2 has to order the new structures by what they look like.
Version 3 (`--version 3`, vt_own/lp3, vt_lp_own3.npy): version 2 with at most 6,000 boosting rounds instead of 1,500 (every fold of version 2
stopped at its cap while the held-back log-loss was still falling). Nothing else differs.

Inputs: vt_own/v1 and vt_own/v1_aux (our tier), the pool (pool_meta.parquet), the pipeline's transform table (through build_vt_own, staged copy),
the PubChem tier (flag only). No test-set file, no spectrum, no NIST data.

Steps (CPU only, 8 workers; <work> = vt_own/lp1_work, deleted when done):
  --positives --part I --of N   the positives' first products, derived again from their first parents     -> <work>/pos_III.npz
  --desc --part I --of N        descriptors of the tier rows of part I                                     -> <work>/desc_III.npz
  --pc --part I --of N          identities of PubChem-tier part I that are tier rows or positives         -> <work>/pc_III.npy
  --table                       positives table, PubChem flag, sibling counts                              -> <work>/pos_table.npz, route_extra.npz, lp1/vt_pc_own2.npy
  --fold K                      train without fold K, predict fold K                                       -> <work>/oof_K.npz
  --assemble                    lp1/vt_lp_own1.npy, lp1/MANIFEST.json (metrics inside)
(I = 'env' reads SLURM_ARRAY_TASK_ID; `--stage1 env` runs the first three steps as one array of 5 + 12 + 12 tasks; version 2 has no --pc step:
its array is 5 + 12 tasks, and --desc also writes <work>/fp_III.npy.)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_vt_own as B  # noqa: E402

ROOT = B.ROOT
V1, AUX, OUT, WORK = ROOT / "v1", ROOT / "v1_aux", ROOT / "lp1", ROOT / "lp1_work"
VER, FP_BITS, FP_RADIUS = 1, 512, 2                           # use_version(2) switches the output folder and the feature set
PC_DIR = B.D31 / "inputs/n2m_mini/casmi26-pubchem-popularity-prior/casmi26-pubchem-tier"
SEED, FOLDS, NEG_RATE, INNER = 20261128, 5, 0.1, 10
LGB = dict(objective="binary", learning_rate=0.08, num_leaves=127, min_data_in_leaf=200, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1,
           lambda_l2=1.0, max_bin=255, seed=SEED, deterministic=True, force_row_wise=True, num_threads=8, verbose=-1)
MAX_ROUNDS, EARLY = 1500, 40
ROUNDS_BY_VERSION = {1: 1500, 2: 1500, 3: 6000}                # every fold of version 2 stopped at its cap while still gaining
DESC_U1 = ["n_heavy", "n_C", "n_N", "n_O", "n_S", "n_P", "n_halogen", "n_other_element", "n_aromatic_atoms", "n_ring_atoms", "n_rings", "n_aromatic_rings",
           "largest_ring", "n_charged_atoms", "n_double_bonds", "n_triple_bonds", "n_carbonyl", "n_OH", "n_sp3_C", "n_rotatable", "h_donors", "h_acceptors",
           "n_radical_atoms"]
DESC_REST = ["n_H", "net_charge", "tpsa", "logp"]
_W: dict = {}


def use_version(v):
    """1 = the prior with the PubChem flag (lp1); 2 = no PubChem flag, product fingerprint added (lp2); 3 = version 2 trained longer (lp3)."""
    global VER, OUT, WORK, MAX_ROUNDS
    assert v in (1, 2, 3), v
    VER, OUT, WORK, MAX_ROUNDS = v, ROOT / f"lp{v}", ROOT / f"lp{v}_work", ROUNDS_BY_VERSION[v]


def lp_file():
    return f"vt_lp_own{VER}.npy"


# ------------------------------------------------------------------------------------------------ pure pieces (tests/test_vt_own_prior.py)
def aggregate_hits(parent, pool_row, tfmask, products):
    """pool_hits records (one per parent and pool structure) -> one positive per pool structure:
    pool_row, first_parent (lowest parent row), tfmask (OR), npar (sum of products), nparents (records)."""
    o = np.lexsort((parent, pool_row)); pr = pool_row[o]
    st = np.flatnonzero(np.r_[True, pr[1:] != pr[:-1]]) if len(o) else np.zeros(0, np.int64)
    return dict(pool_row=pr[st], first_parent=parent[o][st], tfmask=np.bitwise_or.reduceat(tfmask[o], st) if len(o) else tfmask[:0],
                npar=np.add.reduceat(products[o].astype(np.int64), st) if len(o) else np.zeros(0, np.int64), nparents=np.diff(np.r_[st, len(o)]))


def parent_folds(n_pool, k=FOLDS, seed=SEED):
    """Fold of every pool row. A row of the training table takes the fold of its FIRST PARENT: no parent has derivatives in two folds."""
    return (np.random.default_rng(seed).permutation(n_pool) % k).astype(np.int8)


def negative_sample(n, rate=NEG_RATE, seed=SEED + 1):
    """The seeded share of the tier rows that is used as negatives in training."""
    return np.random.default_rng(seed).random(n) < rate


def correct_logodds(z, rate=NEG_RATE):
    """Log-odds learned with a share `rate` of the negatives -> log-odds at the true base rate: z + ln(rate)."""
    return np.asarray(z, np.float64) + np.log(rate)


def group_counts(x):
    """For every element: how many elements have the same value."""
    _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    return cnt[inv]


def log_loss(y, z):
    """Mean binary log-loss of log-odds z."""
    z = np.asarray(z, np.float64); y = np.asarray(y, np.float64)
    return float(np.mean(np.maximum(z, 0) - y * z + np.log1p(np.exp(-np.abs(z)))))


def feature_names(tf_names, ver=None):
    ver = VER if ver is None else ver
    base = ([f"tf_{n}" for n in tf_names] + ["n_transforms", "npar", "n_parents", "first_transform", "first_match", "n_from_parent_transform", "n_from_parent",
                                             "mass", "smiles_len"] + DESC_U1 + DESC_REST + ["frac_sp3_C", "parent_mass", "parent_heavy", "parent_source",
                                                                                           "parent_np_likeness", "mass_step"])
    return base + (["pubchem"] if ver == 1 else [f"fp_{i}" for i in range(FP_BITS)])


def features(D, P, idx, ver=None):
    """float32 feature matrix of rows idx of table D (tier or positives; same fields); P = pool columns (mass, n_heavy, src, np_likeness).
    Version 1 ends with the PubChem flag D['pc']; version 2 has no such column and ends with the bits of D['fp'] (packed, FP_BITS / 8 bytes a row)."""
    ver = VER if ver is None else ver
    first = np.asarray(D["first"][idx]).astype(np.uint64); par = (first >> np.uint64(B.P_SHIFT)).astype(np.int64)
    tf = np.asarray(D["tfmask"][idx]).astype(np.uint64); n = len(idx)
    bits = ((tf[:, None] >> np.arange(45, dtype=np.uint64)[None, :]) & np.uint64(1)).astype(np.float32)
    u1 = np.asarray(D["u1"][idx]).astype(np.float32); mass = np.asarray(D["mass"][idx]).astype(np.float64)
    nC = u1[:, DESC_U1.index("n_C")]; sp3 = u1[:, DESC_U1.index("n_sp3_C")]
    cols = [bits, bits.sum(1), D["npar"][idx], D["nparents"][idx], (first >> np.uint64(B.T_SHIFT)) & np.uint64(0xFF), first & np.uint64(0xFFF),
            D["n_sib"][idx], D["n_par"][idx], mass, D["slen"][idx], u1, D["nH"][idx], D["q"][idx], np.asarray(D["f"][idx]).astype(np.float32),
            np.where(nC > 0, sp3 / np.maximum(nC, 1), 0.0), P["mass"][par], P["n_heavy"][par], P["src"][par], P["np_likeness"][par], mass - P["mass"][par],
            D["pc"][idx] if ver == 1 else np.unpackbits(np.asarray(D["fp"][idx]), axis=1)[:, :FP_BITS]]
    X = np.empty((n, sum(1 if np.ndim(c) == 1 else c.shape[1] for c in cols)), np.float32); k = 0
    for c in cols:
        c = np.asarray(c)
        if c.ndim == 1:
            X[:, k] = c; k += 1
        else:
            X[:, k:k + c.shape[1]] = c; k += c.shape[1]
    return X


# ------------------------------------------------------------------------------------------------ descriptors
def describe(smiles):
    """(23 uint8 counts, n_H, net charge, TPSA, logP) of a SMILES, or None."""
    Chem = B._G["Chem"]; rd = _W["rd"]
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    atoms = list(mol.GetAtoms()); z = [a.GetAtomicNum() for a in atoms]; ar = [a.GetIsAromatic() for a in atoms]; ch = [a.GetFormalCharge() for a in atoms]
    hs = [a.GetTotalNumHs() for a in atoms]; rings = mol.GetRingInfo().AtomRings(); SP3 = Chem.HybridizationType.SP3
    ndb = ntb = nco = 0
    for b in mol.GetBonds():
        t = b.GetBondTypeAsDouble()
        if t == 2.0:
            ndb += 1; x, y = z[b.GetBeginAtomIdx()], z[b.GetEndAtomIdx()]
            nco += (x == 6 and y == 8) or (x == 8 and y == 6)
        elif t == 3.0:
            ntb += 1
    hal = sum(1 for x in z if x in (9, 17, 35, 53)); common = sum(1 for x in z if x in (6, 7, 8, 16, 15))
    u = [len(z), z.count(6), z.count(7), z.count(8), z.count(16), z.count(15), hal, len(z) - common - hal, sum(ar), sum(1 for a in atoms if a.IsInRing()),
         len(rings), sum(1 for r in rings if all(ar[i] for i in r)), max((len(r) for r in rings), default=0), sum(1 for c in ch if c), ndb, ntb, nco,
         sum(1 for x, h in zip(z, hs) if x == 8 and h), sum(1 for a, x in zip(atoms, z) if x == 6 and a.GetHybridization() == SP3),
         rd.CalcNumRotatableBonds(mol), rd.CalcNumHBD(mol), rd.CalcNumHBA(mol), sum(1 for a in atoms if a.GetNumRadicalElectrons())]
    fp = np.packbits(_W["fpgen"].GetFingerprintAsNumPy(mol)) if _W.get("fpgen") is not None else None
    return [min(int(v), 255) for v in u], min(sum(hs), 65535), max(-127, min(127, sum(ch))), float(rd.CalcTPSA(mol)), float(_W["logp"](mol)), fp


def describe_many(smis):
    n = len(smis); u1 = np.zeros((n, len(DESC_U1)), np.uint8); nH = np.zeros(n, np.uint16); q = np.zeros(n, np.int8); f = np.zeros((n, 2), np.float16); bad = 0
    fp = np.zeros((n, FP_BITS // 8), np.uint8) if _W.get("fpgen") is not None else None
    for i, s in enumerate(smis):
        d = describe(s)
        if d is None:
            bad += 1; continue
        u1[i] = d[0]; nH[i] = d[1]; q[i] = d[2]; f[i] = d[3:5]
        if fp is not None:
            fp[i] = d[5]
    return u1, nH, q, f, bad, fp


def _init(smarts=None):
    B._init(smarts, 64)
    from rdkit.Chem import Crippen, rdMolDescriptors
    _W["rd"] = rdMolDescriptors; _W["logp"] = Crippen.MolLogP; _W["fpgen"] = None
    if VER >= 2:
        from rdkit.Chem import rdFingerprintGenerator
        _W["fpgen"] = rdFingerprintGenerator.GetMorganGenerator(radius=FP_RADIUS, fpSize=FP_BITS)


def _pool(smarts=None):
    import multiprocessing as mp
    return mp.get_context("fork").Pool(B._workers(), initializer=_init, initargs=(smarts,))


def _part(a, v):
    return int(os.environ["SLURM_ARRAY_TASK_ID"]) if v == "env" else int(v)


def _desc_chunk(rng):
    return describe_many(B.tier_rows(_W["tier"], rng[0], rng[1]))


def desc(a):
    i = _part(a, a.part); out = WORK / f"desc_{i:03d}of{a.of:03d}.npz"; WORK.mkdir(parents=True, exist_ok=True)
    if out.exists():
        print("exists:", out.name); return
    _W["tier"] = B.read_tier(V1); N = len(_W["tier"]["mass"]); a0, b0 = N * i // a.of, N * (i + 1) // a.of; t0 = time.time()
    tasks = [(c, min(b0, c + a.chunk)) for c in range(a0, b0, a.chunk)]
    with _pool() as P:
        parts = []
        for j, r in enumerate(P.imap(_desc_chunk, tasks)):
            parts.append(r)
            if (j + 1) % 100 == 0 or j + 1 == len(tasks):
                print(f"  {j + 1}/{len(tasks)} chunks, {time.time() - t0:.0f}s", flush=True)
    if VER >= 2:                                                # the fingerprints first: the .npz is the part's "done" mark
        fo = WORK / f"fp_{i:03d}of{a.of:03d}.npy"; ft = fo.with_suffix(".tmp.npy"); np.save(ft, np.concatenate([p[5] for p in parts])); os.replace(ft, fo)
    tmp = out.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, a0=a0, b0=b0, u1=np.concatenate([p[0] for p in parts]), nH=np.concatenate([p[1] for p in parts]), q=np.concatenate([p[2] for p in parts]),
                        f=np.concatenate([p[3] for p in parts]), bad=sum(p[4] for p in parts))
    os.replace(tmp, out); print(f"desc part {i}/{a.of}: rows {a0}..{b0}, unparsed {sum(p[4] for p in parts)}, {time.time() - t0:.0f}s", flush=True)


# ------------------------------------------------------------------------------------------------ positives
def hits():
    z = np.load(AUX / "pool_hits.npz", allow_pickle=False)
    return z, aggregate_hits(z["parent"], z["pool_row"], z["tfmask"], z["products"])


def _pos_chunk(task):
    out = []; st = dict(parent_unparsed=0, run_error=0, unsanitisable=0, capped_pairs=0, no_key=0, tf=[0] * len(B._G["rxn"]))
    for p, smi in task:
        want = _W["want"][p]                                   # identity -> pool row, for the positives whose first parent is p
        for k, (c, s, m, tm, no) in B.derive_parent(smi, st).items():
            r = want.get(k)
            if r is not None:
                out.append((r, (p << B.P_SHIFT) | c, m, s))
    return out


def positives(a):
    i = _part(a, a.part); out = WORK / f"pos_{i:03d}of{a.of:03d}.npz"; WORK.mkdir(parents=True, exist_ok=True)
    if out.exists():
        print("exists:", out.name); return
    names, smarts = B.load_table(B.CODE_DIR); _, g = hits(); pk = np.load(AUX / "pool_rawkey.npy"); smi = B.load_pool(B.POOL_DIR, ("smiles",))["smiles"]
    want = {}
    for r, p in zip(g["pool_row"].tolist(), g["first_parent"].tolist()):
        want.setdefault(p, {})[pk[r].decode()] = r
    _W["want"] = want; par = sorted(want)[i::a.of]; t0 = time.time()
    tasks = [[(p, smi[p]) for p in par[c:c + 100]] for c in range(0, len(par), 100)]; rec = []
    with _pool(smarts) as P:
        for j, r in enumerate(P.imap_unordered(_pos_chunk, tasks)):
            rec += r
            if (j + 1) % 50 == 0 or j + 1 == len(tasks):
                print(f"  {j + 1}/{len(tasks)} chunks, {len(rec)} positives, {time.time() - t0:.0f}s", flush=True)
    assert len(rec) == sum(len(want[p]) for p in par), (len(rec), sum(len(want[p]) for p in par))       # every positive of these parents is found again
    s = [x[3].encode("ascii") for x in rec]; tmp = out.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, pool_row=np.array([x[0] for x in rec], np.int32), code=np.array([x[1] for x in rec], np.uint64), mass=np.array([x[2] for x in rec], np.float64),
                        slen=np.array([len(x) for x in s], np.uint32), smiles=np.frombuffer(b"".join(s), np.uint8))
    os.replace(tmp, out); print(f"positives part {i}/{a.of}: {len(par)} parents, {len(rec)} positives, {time.time() - t0:.0f}s", flush=True)


def load_positives(of):
    """All positives in pool-row order: pool_row, code, mass, smiles."""
    z = [np.load(WORK / f"pos_{i:03d}of{of:03d}.npz", allow_pickle=False) for i in range(of)]
    pr = np.concatenate([x["pool_row"] for x in z]); code = np.concatenate([x["code"] for x in z]); mass = np.concatenate([x["mass"] for x in z]); smi = []
    for x in z:
        raw = x["smiles"].tobytes(); e = np.cumsum(x["slen"].astype(np.int64)); s = e - x["slen"]
        smi += [raw[i:j].decode("ascii") for i, j in zip(s.tolist(), e.tolist())]
    o = np.argsort(pr, kind="stable")
    return pr[o], code[o], mass[o], [smi[i] for i in o]


# ------------------------------------------------------------------------------------------------ PubChem flag (identity, no mass condition)
def all_keys(of_pos):
    """Identities of the tier rows followed by those of the positives (pool-row order)."""
    _, g = hits(); pk = np.load(AUX / "pool_rawkey.npy")
    return np.concatenate([np.asarray(np.load(AUX / "vt_key.npy", mmap_mode="r")), pk[g["pool_row"]]])


def _pc_chunk(rng):
    P = _W["P"]; a0, b0 = rng; off = np.asarray(P["off"][a0:b0 + 1]).astype(np.int64); raw = bytes(P["smiles"][off[0]:off[-1]]); base = off[0]; ks = []
    for i in range(b0 - a0):
        k = B.raw_key(raw[off[i] - base:off[i + 1] - base].decode("ascii"))[0]
        if k:
            ks.append(k)
    ck = np.unique(np.array(ks, "S14")); sk = _W["sk"]; pos = np.minimum(np.searchsorted(sk, ck), len(sk) - 1)
    return b0 - a0, len(ks), _W["order"][pos[sk[pos] == ck]]


def pc(a):
    import multiprocessing as mp
    i = _part(a, a.part); out = WORK / f"pc_{i:03d}of{a.of:03d}.npy"; WORK.mkdir(parents=True, exist_ok=True)
    if out.exists():
        print("exists:", out.name); return
    t0 = time.time(); keys = all_keys(a.of_pos); order = np.argsort(keys, kind="stable"); _W["sk"] = keys[order]; _W["order"] = order; del keys
    assert (_W["sk"][1:] != _W["sk"][:-1]).all(), "identities are not unique"
    _W["P"] = {k: np.load(Path(a.pc_dir) / f"pc_{k}.npy", allow_pickle=False, mmap_mode="r") for k in ("mass", "off", "smiles")}
    n = len(_W["P"]["mass"]); a0, b0 = n * i // a.of, n * (i + 1) // a.of; tasks = [(c, min(b0, c + a.pc_chunk)) for c in range(a0, b0, a.pc_chunk)]
    print(f"pc part {i}/{a.of}: PubChem rows {a0}..{b0}, {len(tasks)} chunks, identities sorted in {time.time() - t0:.0f}s", flush=True); tot = np.zeros(2, np.int64); h = []
    with mp.get_context("fork").Pool(B._workers(), initializer=B._init, initargs=(None, 64)) as P:
        for j, r in enumerate(P.imap_unordered(_pc_chunk, tasks)):
            tot += np.array(r[:2]); h.append(r[2])
            if (j + 1) % 50 == 0 or j + 1 == len(tasks):
                print(f"  {j + 1}/{len(tasks)} chunks, rows {tot[0]}, keyed {tot[1]}, hits {sum(map(len, h))}, {time.time() - t0:.0f}s", flush=True)
    tmp = out.with_suffix(".tmp.npy"); np.save(tmp, np.unique(np.concatenate(h)) if h else np.zeros(0, np.int64)); os.replace(tmp, out)
    out.with_suffix(".json").write_text(json.dumps(dict(part=i, of=a.of, rows=int(tot[0]), keyed=int(tot[1]), seconds=round(time.time() - t0, 1))))


# ------------------------------------------------------------------------------------------------ table
def table(a):
    t0 = time.time(); OUT.mkdir(parents=True, exist_ok=True); z, g = hits(); n_pos = len(g["pool_row"])
    pr, code, mass, smi = load_positives(a.of_pos)
    assert np.array_equal(pr, g["pool_row"]) and np.array_equal((code >> np.uint64(B.P_SHIFT)).astype(np.int64), g["first_parent"].astype(np.int64))
    # the mass and the transforms of the first parent's record must be the ones the build stored
    key = z["pool_row"].astype(np.int64) << 21 | z["parent"].astype(np.int64); o = np.argsort(key); want = g["pool_row"].astype(np.int64) << 21 | g["first_parent"].astype(np.int64)
    j = o[np.searchsorted(key[o], want)]; assert np.array_equal(z["mass"][j], mass), "positives: mass differs from the build's"
    t1 = ((code >> np.uint64(B.T_SHIFT)) & np.uint64(0xFF)).astype(np.uint64); assert (((z["tfmask"][j] >> t1) & np.uint64(1)) == 1).all()
    with _pool() as P:
        parts = P.map(describe_many, [smi[c:c + 2000] for c in range(0, n_pos, 2000)])
    assert sum(p[4] for p in parts) == 0
    tier = B.read_tier(V1); N = len(tier["mass"]); first = np.asarray(np.load(AUX / "vt_first.npy", mmap_mode="r"))
    allc = np.concatenate([first, code]); n_sib = group_counts(allc >> np.uint64(B.T_SHIFT)); n_par = group_counts(allc >> np.uint64(B.P_SHIFT)); del allc
    clip = lambda x: np.minimum(x, 65535).astype(np.uint16)  # noqa: E731
    np.savez(WORK / "route_extra.npz", n_sib=clip(n_sib[:N]), n_par=clip(n_par[:N]))
    pos = dict(pool_row=pr, first=code, mass=mass, tfmask=g["tfmask"], npar=clip(g["npar"]), nparents=clip(g["nparents"]),
               slen=np.array([len(s) for s in smi], np.uint32), u1=np.concatenate([p[0] for p in parts]), nH=np.concatenate([p[1] for p in parts]),
               q=np.concatenate([p[2] for p in parts]), f=np.concatenate([p[3] for p in parts]), n_sib=clip(n_sib[N:]), n_par=clip(n_par[N:]))
    if VER >= 2:                                                # no PubChem file is read; the positives' fingerprints go into the table
        np.savez(WORK / "pos_table.npz", fp=np.concatenate([p[5] for p in parts]), **pos)
        info = dict(positives=n_pos, tier_rows=N, fingerprint_bits=FP_BITS, fingerprint_radius=FP_RADIUS)
        (WORK / "table.json").write_text(json.dumps(info)); print(json.dumps(info), f"{time.time() - t0:.0f}s", flush=True)
        return
    stats = [json.loads((WORK / f"pc_{i:03d}of{a.of:03d}.json").read_text()) for i in range(a.of)]; n_pc = len(np.load(Path(a.pc_dir) / "pc_mass.npy", mmap_mode="r"))
    assert sum(s["rows"] for s in stats) == n_pc, "PubChem parts incomplete"
    flag = np.zeros(N + n_pos, np.uint8)
    for i in range(a.of):
        flag[np.load(WORK / f"pc_{i:03d}of{a.of:03d}.npy")] = 1
    np.save(OUT / "vt_pc_own2.npy", flag[:N])
    np.savez(WORK / "pos_table.npz", pc=flag[N:], **pos)
    old = np.asarray(tier["pc"])
    info = dict(positives=n_pos, tier_rows=N, pubchem_rows=n_pc, pubchem_keyed=int(sum(s["keyed"] for s in stats)), tier_flagged=int(flag[:N].sum()),
                positives_flagged=int(flag[N:].sum()), v1_flagged=int(old.sum()), flagged_here_not_v1=int(((flag[:N] == 1) & (old == 0)).sum()),
                flagged_v1_not_here=int(((flag[:N] == 0) & (old == 1)).sum()))
    (WORK / "table.json").write_text(json.dumps(info)); print(json.dumps(info), f"{time.time() - t0:.0f}s", flush=True)


def load_tables(a):
    """-> TIER, POS (same fields), P (pool columns), tf names."""
    import pandas as pd
    tier = B.read_tier(V1); N = len(tier["mass"]); off = np.asarray(tier["off"]).astype(np.int64)
    d = [np.load(WORK / f"desc_{i:03d}of{a.of:03d}.npz", allow_pickle=False) for i in range(a.of)]
    assert [int(x["a0"]) for x in d] == [N * i // a.of for i in range(a.of)] and int(d[-1]["b0"]) == N and sum(int(x["bad"]) for x in d) == 0
    ex = np.load(WORK / "route_extra.npz")
    T = dict(first=np.asarray(np.load(AUX / "vt_first.npy", mmap_mode="r")), tfmask=np.asarray(tier["tfmask"]), mass=np.asarray(tier["mass"]), npar=np.asarray(tier["npar"]),
             nparents=np.asarray(np.load(AUX / "vt_nparents.npy", mmap_mode="r")), slen=(off[1:] - off[:-1]).astype(np.uint32),
             u1=np.concatenate([x["u1"] for x in d]), nH=np.concatenate([x["nH"] for x in d]), q=np.concatenate([x["q"] for x in d]), f=np.concatenate([x["f"] for x in d]),
             n_sib=ex["n_sib"], n_par=ex["n_par"])
    if VER == 1:
        T["pc"] = np.load(OUT / "vt_pc_own2.npy")
    else:
        T["fp"] = np.concatenate([np.load(WORK / f"fp_{i:03d}of{a.of:03d}.npy") for i in range(a.of)]); assert T["fp"].shape[1] == FP_BITS // 8
    assert all(len(v) == N for v in T.values())
    p = np.load(WORK / "pos_table.npz"); POS = {k: p[k] for k in T}; POS["pool_row"] = p["pool_row"]
    m = pd.read_parquet(B.POOL_DIR / "pool_meta.parquet", columns=["mass", "n_heavy", "src", "np_likeness"])
    P = {c: m[c].to_numpy(np.float32 if c != "mass" else np.float64) for c in m.columns}
    return T, POS, P, json.loads((V1 / "vt_tf_names.json").read_text())


def row_folds(D, n_pool):
    par = (np.asarray(D["first"]) >> np.uint64(B.P_SHIFT)).astype(np.int64)
    return parent_folds(n_pool)[par], (np.random.default_rng(SEED + 2).permutation(n_pool) % INNER)[par] == 0      # fold, held back for early stopping


def fold(a):
    import lightgbm as lgb
    t0 = time.time(); k = _part(a, a.fold); assert 0 <= k < FOLDS; T, POS, P, tfn = load_tables(a); names = feature_names(tfn); N = len(T["mass"]); n_pool = len(P["mass"])
    ft, it = row_folds(T, n_pool); fp, ip = row_folds(POS, n_pool); keep = negative_sample(N); cat = [names.index("first_transform"), names.index("parent_source")]
    print(f"fold {k}: tables loaded {time.time() - t0:.0f}s; tier rows in fold {int((ft == k).sum())}, positives in fold {int((fp == k).sum())}", flush=True)

    def data(sel_t, sel_p):
        it_, ip_ = np.flatnonzero(sel_t), np.flatnonzero(sel_p)
        X = np.concatenate([features(T, P, it_), features(POS, P, ip_)]); y = np.r_[np.zeros(len(it_), np.float32), np.ones(len(ip_), np.float32)]
        return X, y
    Xt, yt = data((ft != k) & keep & ~it, (fp != k) & ~ip); Xv, yv = data((ft != k) & keep & it, (fp != k) & ip)
    assert Xt.shape[1] == len(names)
    dt = lgb.Dataset(Xt, yt, feature_name=names, categorical_feature=cat, free_raw_data=False); dv = lgb.Dataset(Xv, yv, reference=dt)
    print(f"fold {k}: train {Xt.shape} ({int(yt.sum())} positives), early-stopping set {Xv.shape} ({int(yv.sum())} positives), {time.time() - t0:.0f}s", flush=True)
    rounds = a.max_rounds or MAX_ROUNDS
    bst = lgb.train(LGB, dt, num_boost_round=rounds, valid_sets=[dv], callbacks=[lgb.early_stopping(EARLY, verbose=False), lgb.log_evaluation(100)])
    best = int(bst.best_iteration or rounds); print(f"fold {k}: best iteration {best}, held-back log-loss {bst.best_score['valid_0']['binary_logloss']:.5f}, {time.time() - t0:.0f}s", flush=True)
    del dt, dv, Xt, Xv
    rows = np.flatnonzero(ft == k); z = np.empty(len(rows), np.float32)
    for c in range(0, len(rows), 1_000_000):
        z[c:c + 1_000_000] = bst.predict(features(T, P, rows[c:c + 1_000_000]), raw_score=True, num_iteration=best, num_threads=8)
    rp = np.flatnonzero(fp == k); zp = bst.predict(features(POS, P, rp), raw_score=True, num_iteration=best, num_threads=8).astype(np.float32)
    np.savez(WORK / f"oof_{k}.npz", rows=rows.astype(np.int32), z=correct_logodds(z).astype(np.float32), pos=rp.astype(np.int32), zp=correct_logodds(zp).astype(np.float32),
             gain=bst.feature_importance("gain", iteration=best), split=bst.feature_importance("split", iteration=best), best=best,
             held_back_logloss=bst.best_score["valid_0"]["binary_logloss"], max_rounds=rounds)
    print(f"fold {k} done: {len(rows)} tier rows, {len(rp)} positives, {time.time() - t0:.0f}s", flush=True)


def assemble(a):
    import lightgbm
    import rdkit
    from sklearn.metrics import roc_auc_score
    t0 = time.time(); tier = B.read_tier(V1); N = len(tier["mass"]); tfn = json.loads((V1 / "vt_tf_names.json").read_text()); names = feature_names(tfn)
    info = json.loads((WORK / "table.json").read_text()); n_pos = info["positives"]; z = np.full(N, np.nan, np.float32); zp = np.full(n_pos, np.nan, np.float32)
    gain = np.zeros(len(names)); split = np.zeros(len(names)); best = []; hb = []; per_fold = []
    for k in range(FOLDS):
        o = np.load(WORK / f"oof_{k}.npz"); assert np.isnan(z[o["rows"]]).all() and np.isnan(zp[o["pos"]]).all() and int(o["max_rounds"]) == MAX_ROUNDS
        z[o["rows"]] = o["z"]; zp[o["pos"]] = o["zp"]; gain += o["gain"] / o["gain"].sum() / FOLDS; split += o["split"] / o["split"].sum() / FOLDS
        best.append(int(o["best"])); hb.append(float(o["held_back_logloss"]))
        y = np.r_[np.zeros(len(o["z"]), np.int8), np.ones(len(o["zp"]), np.int8)]; s = np.r_[o["z"], o["zp"]]
        per_fold.append(dict(fold=k, tier_rows=int(len(o["z"])), positives=int(len(o["zp"])), auc=float(roc_auc_score(y, s)), log_loss=log_loss(y, s)))
    assert not np.isnan(z).any() and not np.isnan(zp).any(), "a row has no out-of-fold value"
    lp = z.astype(np.float16); assert np.isfinite(lp).all()
    OUT.mkdir(parents=True, exist_ok=True); np.save(OUT / lp_file(), lp)
    y = np.r_[np.zeros(N, np.int8), np.ones(n_pos, np.int8)]; s = np.r_[lp.astype(np.float32), zp]; z64 = lp.astype(np.float64); base = n_pos / (N + n_pos)
    top = np.argsort(-gain)
    metrics = dict(rows=N, positives=n_pos, base_rate=base, out_of_fold_auc=float(roc_auc_score(y, s)), out_of_fold_log_loss=log_loss(y, s),
                   log_loss_of_the_base_rate_alone=log_loss(y, np.full(len(y), np.log(base / (1 - base)))),
                   mean_predicted_probability=float(np.mean(1 / (1 + np.exp(-s.astype(np.float64))))), tier_log_odds=dict(mean=float(z64.mean()), sd=float(z64.std()),
                   min=float(z64.min()), max=float(z64.max()), quantiles={q: float(v) for q, v in zip(("1%", "50%", "99%"), np.quantile(z64, [0.01, 0.5, 0.99]))}),
                   positives_log_odds=dict(mean=float(zp.mean()), sd=float(zp.std())), per_fold=per_fold, best_iterations=best, held_back_log_loss=hb,
                   feature_importance=[dict(feature=names[i], gain_share=round(float(gain[i]), 5), split_share=round(float(split[i]), 5)) for i in top])
    v1m = json.loads((V1 / "MANIFEST.json").read_text()); scripts = Path(__file__).resolve().parent
    rel = lambda p: str(Path(p).resolve().relative_to(ROOT))  # noqa: E731
    for f, m in v1m["files"].items():                           # the tier this prior belongs to, file by file
        assert (V1 / f).stat().st_size == m["bytes"], f
    man = dict(
        name=f"EXP031 own learned prior for the own virtual natural-product tier, version {VER}", built_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        paths_relative_to=f"the vt_own data folder (v1 = the tier, v1_aux = its side files, lp{VER} = this prior)", rows=N,
        meaning=lp_file() + ": float16, one value per row of v1 in v1's row order: out-of-fold log-odds (natural scale, true base rate) that the row is a reported structure",
        files={f: dict(bytes=(OUT / f).stat().st_size, sha256=B.sha256(OUT / f)) for f in ((lp_file(), "vt_pc_own2.npy") if VER == 1 else (lp_file(),))},
        inputs=dict(
            tier_manifest=dict(path=rel(V1 / "MANIFEST.json"), sha256=B.sha256(V1 / "MANIFEST.json")),
            tier_files={rel(V1 / f): m["sha256"] for f, m in v1m["files"].items()},
            tier_files_note="sha256 as pinned in the tier manifest; sizes checked here; vt_mass / vt_off / vt_smiles / vt_npar / vt_tfmask are read, v1's vt_pc is not used",
            side_files={rel(AUX / f): B.sha256(AUX / f) for f in ("vt_key.npy", "vt_first.npy", "vt_nparents.npy", "pool_hits.npz", "pool_rawkey.npy")},
            pool=dict(path="casmi26-v2-pool/pool_meta.parquet (Kaggle dataset ahmedberatozer/casmi26-v2-pool)", sha256=B.sha256(B.POOL_DIR / "pool_meta.parquet"),
                      licence=B.LICENCES["pool"]),
            transform_table=dict(path="casmi26-v3-models/code/casmi/derive.py (Kaggle dataset ahmedberatozer/casmi26-v3-models)", sha256=B.sha256(B.CODE_DIR / "casmi/derive.py"),
                                 licence=B.LICENCES["table"]),
            **({} if VER >= 2 else dict(pubchem_tier=dict(
                path="casmi26-pubchem-tier/pc_{mass,off,smiles}.npy (Kaggle dataset ahmedberatozer/casmi26-pubchem-tier)", rows=info["pubchem_rows"],
                sha256={f: B.sha256(Path(a.pc_dir) / f) for f in ("pc_mass.npy", "pc_off.npy", "pc_smiles.npy")},
                licence="card licence 'Other' (non-commercial, with attribution); a prepared subset of NCBI PubChem structures. Used for one 0/1 feature only.")))),
        labels=dict(positive="a pool structure that some pool parent (mass 100-1100) gives in one step of the transform table (v1_aux/pool_hits.npz)", positives=n_pos,
                    negative="every row of the tier", negatives=N),
        features=names, categorical_features=["first_transform", "parent_source"],
        **(dict(pubchem_flag=dict(file="vt_pc_own2.npy", rule="1 = the row's identity (InChIKey block 1 of its SMILES) is the identity of a row of the PubChem tier; no mass condition",
                                  tier_rows_flagged=info["tier_flagged"], positives_flagged=info["positives_flagged"], v1_vt_pc_flagged=info["v1_flagged"],
                                  flagged_here_not_in_v1=info["flagged_here_not_v1"], flagged_in_v1_not_here=info["flagged_v1_not_here"])) if VER == 1 else
           dict(fingerprint=dict(kind="Morgan, RDKit rdFingerprintGenerator.GetMorganGenerator, no chirality", radius=FP_RADIUS, bits=FP_BITS, of="the product SMILES of the row"),
                pubchem_used=False, changes_from_version_1="the PubChem flag is left out; the product fingerprint is added; labels, folds, sampling and model unchanged"
                + ("" if VER == 2 else f"; version 3 = version 2 with at most {MAX_ROUNDS} rounds instead of {ROUNDS_BY_VERSION[2]}"))),
        parameters=dict(folds=FOLDS, fold_rule="fold of a row = fold of its first parent; parent folds = numpy default_rng(seed).permutation(pool rows) % 5", seed=SEED,
                        negative_share=NEG_RATE, negative_sample="numpy default_rng(seed + 1).random(rows) < 0.1",
                        early_stopping=f"one tenth of the training parents (default_rng(seed + 2).permutation % {INNER} == 0) held back; stop after {EARLY} rounds without gain, at most {MAX_ROUNDS}",
                        base_rate_correction="log-odds = model log-odds + ln(negative_share) = z + ln(0.1); nothing else is rescaled", lightgbm=LGB,
                        storage="float16 (rounding error below 0.01 for |log-odds| < 16)"),
        metrics=metrics, licence=B.LICENCES["result"] + (" The PubChem flag adds a PubChem-derived 0/1 feature." if VER == 1 else ""), test_set_used=False, nist_data_used=False,
        public_tier_or_public_prior_used=False,
        code_commit="PLACEHOLDER: fill in when the scripts are committed",
        code_sha256={p.name: B.sha256(p) for p in (Path(__file__).resolve(), scripts / "build_vt_own.py", scripts / "vt_own_cpu_job.slurm")},
        software=dict(python=sys.version.split()[0], numpy=np.__version__, lightgbm=lightgbm.__version__, rdkit=rdkit.__version__))
    (OUT / "MANIFEST.json").write_text(json.dumps(man, indent=1))
    assert str(B.D31) not in (OUT / "MANIFEST.json").read_text() and "/mnt/" not in (OUT / "MANIFEST.json").read_text() and "/home/" not in (OUT / "MANIFEST.json").read_text()
    print(json.dumps({k: v for k, v in metrics.items() if k not in ("feature_importance", "per_fold")}), flush=True)
    print("top features:", [(d["feature"], d["gain_share"]) for d in metrics["feature_importance"][:12]], f"{time.time() - t0:.0f}s", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for f in ("positives", "desc", "pc", "table", "assemble"):
        ap.add_argument("--" + f, action="store_true")
    ap.add_argument("--fold"); ap.add_argument("--part", default="0"); ap.add_argument("--of", type=int, default=12); ap.add_argument("--of-pos", type=int, default=5)
    ap.add_argument("--chunk", type=int, default=5000); ap.add_argument("--pc-chunk", type=int, default=20000); ap.add_argument("--pc-dir", default=str(PC_DIR))
    ap.add_argument("--max-rounds", type=int, default=0); ap.add_argument("--version", type=int, default=1, choices=(1, 2, 3))
    ap.add_argument("--stage1", help="one Slurm array for the three independent passes: task 0..of_pos-1 = positives, then `of` descriptor parts, then `of` PubChem parts")
    a = ap.parse_args(); use_version(a.version)
    if a.stage1 is not None:
        i = _part(a, a.stage1)
        a.positives, a.desc, a.pc = i < a.of_pos, a.of_pos <= i < a.of_pos + a.of, i >= a.of_pos + a.of
        a.part = str(i if a.positives else i - a.of_pos if a.desc else i - a.of_pos - a.of); assert int(a.part) < (a.of_pos if a.positives else a.of)
        assert not (a.pc and VER >= 2), "versions 2 and 3 read no PubChem file: their stage-1 array is of_pos + of tasks"
    assert not (a.pc and VER >= 2), "versions 2 and 3 have no --pc step"
    if a.positives:
        a.of = a.of_pos; positives(a)
    if a.desc:
        desc(a)
    if a.pc:
        pc(a)
    if a.table:
        table(a)
    if a.fold is not None:
        fold(a)
    if a.assemble:
        assemble(a)


if __name__ == "__main__":
    main()
