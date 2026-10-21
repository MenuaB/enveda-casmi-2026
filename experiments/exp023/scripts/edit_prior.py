"""EXP023 A3: edit priors from COCONUT / NP databases (computed once, offline).

For a random sample of NP-database structures X, every v1.0 / v1.1 edit is applied in the retro direction; a retro parent whose official key is itself an NP-database
structure (COCONUT 2026 / LOTUS / NPAtlas, not X) is a related NP pair under that edit. prior_e = (pairs_e + 1) / (sum pairs + n_edits) over the edits, plus the per-structure
hit rate (the structures with >= 1 NP parent / the structures where the retro SMARTS matches at all).

    edit_prior.py --n 30000 --workers 8 --out manifests/edit_prior.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import multiprocessing as mp
from multiprocessing import Pool
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp023/stage"))
import genlib as G  # noqa: E402
from rdkit import Chem  # noqa: E402

UNI = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/kaggle/exp020-universe-v1")
UIDX = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/universe_idx")
ALL = {**G.EDITS_V10, **G.EDITS_V11}
_NPKEYS = None


def init(path):
    global _NPKEYS
    _NPKEYS = np.load(path, mmap_mode="r")


def one(smiles):
    mol = Chem.MolFromSmiles(smiles)
    kx = G.official_key(smiles, 10)
    res = {}
    if mol is None:
        return res
    for name, (_fw, rv, _d) in ALL.items():
        parents = set()
        try:
            for products in G._rxn(rv).RunReactants((mol,), maxProducts=60):
                for p in products:
                    try:
                        Chem.SanitizeMol(p)
                        s = Chem.MolToSmiles(p, isomericSmiles=False)
                    except Exception:
                        continue
                    if "." not in s:
                        parents.add(s)
        except Exception:
            pass
        if not parents:
            continue
        hit = 0
        for s in list(parents)[:30]:
            k = G.official_key(s, 5)
            if k and k != kx:
                kb = np.array([k.encode()], dtype="S14")
                pos = min(int(np.searchsorted(_NPKEYS, kb)[0]), len(_NPKEYS) - 1)
                hit += int(_NPKEYS[pos] == kb[0])
        res[name] = (len(parents), hit)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30000)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=23)
    ap.add_argument("--max-seconds", type=float, default=5400.0)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    t0 = time.time()
    flags = np.load(UNI / "flags.npy")
    keys = np.load(UIDX / "key.npy", mmap_mode="r")
    np_rows = np.flatnonzero(((flags & (G.FLAG_COCONUT | G.FLAG_NP)) > 0) & ((flags & G.FLAG_ELIG) > 0))
    print("NP-database rows", len(np_rows), flush=True)
    npkeys = np.sort(np.asarray(keys[np.flatnonzero((flags & (G.FLAG_COCONUT | G.FLAG_NP)) > 0)]))
    tmp = a.out.with_suffix(".npkeys.npy")
    np.save(tmp, npkeys)
    rng = np.random.default_rng(a.seed)
    mass = np.load(UNI / "mass.npy", mmap_mode="r")
    np_rows = np_rows[np.asarray(mass[np_rows]) < 900.0]       # larger molecules stall tautomer canonicalisation (not interruptible); the prior needs typical NPs
    rows = np.sort(rng.choice(np_rows, size=min(a.n, len(np_rows)), replace=False))
    U = G.UniverseView(UNI)
    smis = U.smiles(rows)
    pairs = {n: 0 for n in ALL}
    hit_structs = {n: 0 for n in ALL}
    match_structs = {n: 0 for n in ALL}
    done = 0
    with Pool(a.workers, initializer=init, initargs=(str(tmp),)) as pool:
        it = pool.imap_unordered(one, smis, chunksize=1)   # chunksize > 1 returns a plain generator (no bounded next)
        while True:
            try:
                res = it.next(timeout=60)
            except StopIteration:
                break
            except mp.TimeoutError:
                if time.time() - t0 > a.max_seconds:
                    print("time budget reached; stopping with", done, "structures", flush=True)
                    break
                continue
            done += 1
            for n, (np_, hit) in res.items():
                match_structs[n] += 1
                pairs[n] += hit
                hit_structs[n] += int(hit > 0)
            if done % 2000 == 0:
                print(done, f"{time.time() - t0:.0f}s", flush=True)
        pool.terminate()
    tot = sum(pairs.values())
    prior = {n: (pairs[n] + 1.0) / (tot + len(ALL)) for n in ALL}
    out = {"edits_version": "1.0+1.1", "n_sampled": int(len(rows)), "n_completed": int(done), "np_database_rows": int(len(np_rows)), "pairs": pairs, "structures_with_np_parent": hit_structs,
           "structures_where_edit_matches": match_structs, "hit_rate_given_match": {n: hit_structs[n] / match_structs[n] if match_structs[n] else 0.0 for n in ALL}, "prior": prior,
           "seed": a.seed, "seconds": round(time.time() - t0, 1)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, sort_keys=True))
    tmp.unlink()
    print(json.dumps({"prior": prior, "pairs": pairs}, indent=1))


if __name__ == "__main__":
    main()
