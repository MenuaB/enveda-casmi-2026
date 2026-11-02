"""EXP027 Part M (M1/M2): per-truth candidate pools for the matcher's listwise training sets.

For every training structure (a structure with train.parquet spectra, minus the proxy exclusions) the pool holds, all with the truth's formula and indices into the EXP020
universe index (row i here is row i of universe.parquet):
  hard : the H_MAX nearest (Morgan-count Tanimoto, truth and its key twins removed) among the catalogue-tier same-formula structures (EXP026 tier CAT = COCONUT | LOTUS / NPAtlas |
         pipeline pool | train library | ChEBI / LIPID MAPS; eligible flag only) and a random eligible sample of 3 x R_MAX same-formula structures (fills formulas with a small catalogue set)
  rand : up to R_MAX of that random sample that are not in `hard`
Spectral twins are added by prep_twins.py. The global `has_spectra` column is never used. Exclusions (never a truth; NEGATIVES WERE NOT FILTERED, see DECISIONS 24 and make_clean_inputs.py, which removes them): the 250 NPX identities and every structure of
their harness twin component, and the CAT2 / ABS identities (the latter are absent from train anyway).

    prep_pools.py --out DIR [--limit N] [--workers 8]       -> DIR/pools.parquet, DIR/cand_smiles.parquet, DIR/pools_manifest.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[3]
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
UIDX = D / "CASMI_Experiment_020/universe_idx"
UNIVERSE = D / "CASMI_Experiment_015/universe_v1/universe.parquet"
TIER = D / "CASMI_Experiment_026/assets/tier.npy"
STRUCTS = D / "CASMI_Experiment_015/harness_v1/structures.parquet"
PACKED_META = D / "CASMI_Experiment_015/packed_v1/meta.parquet"
EXCL = D / "CASMI_Experiment_027/proxy/exclusion_keys.json"
H_MAX, R_MAX, SEED = 96, 64, 27


def cat_mask(flags, flags2, tier):
    """EXP026 build_tier.py: CAT = view flags COCONUT (bit2) | NP (bit4) | POOL (flags2 bit0) | TRAIN (flags2 bit1), or tier bit0; always eligible (flags2 bit2)."""
    elig = (flags2 & 4) != 0
    return elig & (((flags & (4 | 16)) != 0) | ((flags2 & (1 | 2)) != 0) | ((tier & 1) != 0)), elig


def excluded_keys(structs: pd.DataFrame) -> tuple[set, dict]:
    ex = json.loads(EXCL.read_text())
    npx = set(ex["NPX"])
    comp = structs.set_index("key").twin
    # harness twin: a structure's `twin` is the key of its twin partner (NaN when none); take both directions
    bad = set(npx)
    partner = structs.dropna(subset=["twin"])
    bad |= set(partner[partner.key.isin(npx)].twin) | set(partner[partner.twin.isin(npx)].key)
    bad |= set(structs[structs.is_np_examples].key)
    bad |= set(ex["CAT2"]) | set(ex["ABS"])
    return bad, {"npx": len(npx), "excluded_total": len(bad), "np_examples_flag": int(structs.is_np_examples.sum()), "cat2": len(ex["CAT2"]), "abs": len(ex["ABS"])}


_G = {}


def _init(smiles_by_row: dict):
    from rdkit import RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    _G["gen"] = rdFingerprintGenerator.GetMorganGenerator(radius=2)
    _G["smi"] = smiles_by_row


def _fp(smi):
    from rdkit import Chem
    m = Chem.MolFromSmiles(smi)
    return _G["gen"].GetSparseCountFingerprint(m) if m is not None else None


def _group(job):
    """job = (truth_rows, truth_smiles, truth_keys, pool_rows, rand_rows, twin_excl): hard list per truth by Tanimoto."""
    from rdkit import DataStructs
    truth_rows, truth_smiles, truth_keys, pool_rows, pool_keys, rand_rows, twin_excl = job
    pfp = [(r, k, _fp(_G["smi"][r])) for r, k in zip(pool_rows, pool_keys)]
    pfp = [x for x in pfp if x[2] is not None]
    out = []
    rng = np.random.default_rng(int(hashlib.sha256(f'{SEED}:{truth_keys[0]}'.encode()).hexdigest()[:8], 16))
    for tr, ts, tk in zip(truth_rows, truth_smiles, truth_keys):
        banned = twin_excl.get(tk, set()) | {tk}
        use = [x for x in pfp if x[1] not in banned]
        hard = []
        if use:
            f = _fp(ts)
            if f is not None:
                sims = np.asarray(DataStructs.BulkTanimotoSimilarity(f, [x[2] for x in use]))
                o = np.argsort(-sims, kind="stable")[:H_MAX]
                hard = [int(use[i][0]) for i in o]
            else:
                hard = [int(x[0]) for x in use[:H_MAX]]
        hs = set(hard)
        rr = [int(r) for r in rand_rows if int(r) not in hs and int(r) != int(tr)]
        rng.shuffle(rr)
        out.append((tk, hard, rr[:R_MAX]))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0, help="pilot: only the first N truths after a seeded shuffle")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    structs = pd.read_parquet(STRUCTS, columns=["key", "smiles", "formula", "twin", "fold_scaffold", "is_np_examples", "n_spectra"])
    bad, exinfo = excluded_keys(structs)
    meta = pd.read_parquet(PACKED_META, columns=["source", "official_key"])
    train_keys = set(meta[meta.source.str.startswith("train")].official_key)
    truths = structs[structs.key.isin(train_keys) & ~structs.key.isin(bad)].reset_index(drop=True)
    print("truths", len(truths), "of train keys", len(train_keys), exinfo, f"{time.time() - t0:.0f}s", flush=True)
    if a.limit:
        truths = truths.sample(n=a.limit, random_state=SEED).reset_index(drop=True)
    twin_pairs = structs.dropna(subset=["twin"])
    twin_excl: dict = {}
    for k, t in zip(twin_pairs.key, twin_pairs.twin):
        twin_excl.setdefault(k, set()).add(t)
        twin_excl.setdefault(t, set()).add(k)

    fid = np.load(UIDX / "formula_id.npy", mmap_mode="r")
    flags, flags2 = np.load(UIDX / "flags.npy", mmap_mode="r"), np.load(UIDX / "flags2.npy", mmap_mode="r")
    tier = np.load(TIER, mmap_mode="r")
    ukey = np.load(UIDX / "key.npy", mmap_mode="r")
    formulas = json.load(open(UIDX / "formulas.json"))
    f2id = {v: int(k) for k, v in formulas.items()} if isinstance(formulas, dict) else {v: i for i, v in enumerate(formulas)}
    cat = np.zeros(len(fid), bool)
    elig = np.zeros(len(fid), bool)
    for lo in range(0, len(fid), 8_000_000):
        sl = slice(lo, lo + 8_000_000)
        cat[sl], elig[sl] = cat_mask(np.asarray(flags[sl]), np.asarray(flags2[sl]), np.asarray(tier[sl]))
    print("universe rows", len(fid), "eligible", int(elig.sum()), "CAT", int(cat.sum()), f"{time.time() - t0:.0f}s", flush=True)

    truths["fid"] = truths.formula.map(f2id)
    miss = int(truths.fid.isna().sum())
    truths = truths.dropna(subset=["fid"]).reset_index(drop=True)
    truths["fid"] = truths.fid.astype(np.int64)
    wanted = set(truths.fid)
    fid_arr = np.asarray(fid)
    # rows per wanted formula, split into CAT rows and eligible rows (one pass over the 94M ids with a boolean test)
    keep = np.isin(fid_arr, np.fromiter(wanted, dtype=fid_arr.dtype)) & elig
    rows = np.nonzero(keep)[0]
    rfid = fid_arr[rows]
    o = np.argsort(rfid, kind="stable")
    rows, rfid = rows[o], rfid[o]
    print("eligible rows of wanted formulas", len(rows), f"{time.time() - t0:.0f}s", flush=True)
    rng = np.random.default_rng(SEED)
    group_rows = {}
    need = set()
    ws = np.array(sorted(wanted), dtype=rfid.dtype)          # same dtype as rfid: a mixed-dtype searchsorted copies the 48 M-row array on every call
    los, his = np.searchsorted(rfid, ws, side="left"), np.searchsorted(rfid, ws, side="right")
    for f, lo, hi in zip(ws.tolist(), los.tolist(), his.tolist()):
        r = rows[lo:hi]
        c = r[cat[r]]
        nc = r[~cat[r]]
        if len(nc) > 3 * R_MAX:
            nc = rng.choice(nc, size=3 * R_MAX, replace=False)
        group_rows[f] = (np.sort(c), np.sort(nc))
        need.update(c.tolist())
        need.update(nc.tolist())
    need_rows = np.array(sorted(need), dtype=np.int64)
    print("candidate rows needing SMILES", len(need_rows), f"{time.time() - t0:.0f}s", flush=True)
    col = pq.read_table(UNIVERSE, columns=["smiles"]).column("smiles").cast(pa.large_string())
    smiles = {}
    for lo in range(0, len(need_rows), 2_000_000):
        part = need_rows[lo:lo + 2_000_000]
        vals = col.take(pa.array(part)).to_pylist()
        smiles.update(zip(part.tolist(), vals))
    print("smiles fetched", len(smiles), f"{time.time() - t0:.0f}s", flush=True)
    ukey_np = {int(r): ukey[int(r)].decode() for r in need_rows}

    jobs = []
    for f, g in truths.groupby("fid"):
        cr, nr = group_rows[int(f)]
        tr_rows = [-1] * len(g)
        pr = [int(x) for x in cr] + [int(x) for x in nr]   # hard = nearest of CAT rows and the random eligible sample together; rand = the sample's remainder
        jobs.append((tr_rows, list(g.smiles), list(g.key), pr, [ukey_np[x] for x in pr], [int(x) for x in nr], {k: twin_excl[k] for k in g.key if k in twin_excl}))
    print("groups", len(jobs), f"{time.time() - t0:.0f}s", flush=True)
    results = []
    with Pool(a.workers, initializer=_init, initargs=(smiles,)) as p:
        for i, r in enumerate(p.imap_unordered(_group, jobs, chunksize=8)):
            results.extend(r)
            if i % 5000 == 0:
                print("groups done", i, len(results), f"{time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(results, columns=["key", "hard", "rand"])
    df = df.merge(truths[["key", "formula", "fold_scaffold"]], on="key")
    used = np.array(sorted({r for l in df.hard for r in l} | {r for l in df.rand for r in l}), dtype=np.int64)
    pd.DataFrame({"row": used, "smiles": [smiles[int(r)] for r in used], "key": [ukey_np[int(r)] for r in used]}).to_parquet(a.out / "cand_smiles.parquet", index=False)
    df["hard"] = df.hard.map(lambda l: np.asarray(l, dtype=np.int32))
    df["rand"] = df.rand.map(lambda l: np.asarray(l, dtype=np.int32))
    df.to_parquet(a.out / "pools.parquet", index=False)
    nh = df.hard.map(len)
    man = {"truths": int(len(df)), "formula_missing_in_index": miss, "exclusions": exinfo, "H_MAX": H_MAX, "R_MAX": R_MAX, "seed": SEED, "limit": a.limit,
           "hard_len": {"mean": float(nh.mean()), "p10": float(nh.quantile(.1)), "median": float(nh.median()), "share_lt_31": float((nh < 31).mean()), "share_0": float((nh == 0).mean())},
           "rand_len_mean": float(df.rand.map(len).mean()), "candidate_rows": int(len(used)), "wall_s": round(time.time() - t0)}
    (a.out / "pools_manifest.json").write_text(json.dumps(man, indent=1))
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
