"""EXP022 Part A dry run (CPU): rebuild the PubChem channel's order from an existing run's S0 cache exactly as cell 25 does, and check that walking it
with the channel's own key function (chem.score_key, no stereo strip) reproduces the channel's listed 25 for every molecule. Also times the official key.

    pc_rebuild_check.py --run DIR [--limit N]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp022"))
import exp022_deep as X  # noqa: E402

A12 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets")
PC_DIR = next((A12 / "casmi26-pubchem-tier").rglob("pc_smiles.npy")).parent
POP_DIR = next((A12 / "casmi26-pubchem-popularity-prior").rglob("pc_lsid.npy")).parent
POOL_META = next((A12 / "casmi26-v2-pool").rglob("pool_meta.parquet"))
POP_LAM = 0.25


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    from rdkit import Chem
    from rdkit.Chem.MolStandardize import rdMolStandardize
    taut = rdMolStandardize.TautomerEnumerator()

    def native(s):          # chem.score_key: tautomer canonical InChIKey14, no stereo strip
        m = Chem.MolFromSmiles(s)
        if m is None:
            return None
        try:
            return Chem.MolToInchiKey(taut.Canonicalize(m))[:14] or None
        except Exception:
            return None

    def official(s):        # cell 22's canonicalize_smiles_to_ik14
        m = Chem.MolFromSmiles(s)
        if m is None:
            return None
        try:
            Chem.RemoveStereochemistry(m)
            return Chem.MolToInchiKey(taut.Canonicalize(m))[:14]
        except (ValueError, RuntimeError, TypeError):
            return None

    pc_lists = json.load(open(a.run / "pc_lists.json"))
    cz = np.load(a.run / "exp013_s0_cache.npz")
    mids, targets, offs, idxs, fzs = [str(m) for m in cz["mids"]], cz["targets"], cz["s0_offsets"], cz["s0_indices"], cz["s0_scores"]
    mass = np.load(PC_DIR / "pc_mass.npy", mmap_mode="r")
    off = np.load(PC_DIR / "pc_off.npy", mmap_mode="r")
    buf = np.load(PC_DIR / "pc_smiles.npy", mmap_mode="r")
    ls = np.load(POP_DIR / "pc_lsid.npy", mmap_mode="r")
    lp = np.load(POP_DIR / "pc_lpmid.npy", mmap_mode="r")
    pool = set(pd.read_parquet(POOL_META, columns=["key"]).key.astype(str))
    agree_native = agree_official = n = 0
    t_native = t_official = 0.0
    keys_n = 0
    mismatches = []
    depth_needed = []
    for j, mid in enumerate(mids[: a.limit or None]):
        idx = np.asarray(idxs[offs[j]:offs[j + 1]], np.int64)
        listed = (pc_lists.get(mid) or {}).get("pc") or []
        if not len(idx):
            raw = []
        else:
            tg = float(targets[j]); tol = tg * 10.0 * 1e-6
            lo = int(np.searchsorted(mass, tg - tol, "left")); hi = int(np.searchsorted(mass, tg + tol, "right"))
            pop = np.asarray(ls[lo:hi], np.float32) + np.asarray(lp[lo:hi], np.float32)
            order = X.pc_channel_order(fzs[offs[j]:offs[j + 1]], pop[idx], POP_LAM)
            raw = [bytes(buf[int(off[lo + i]):int(off[lo + i + 1])]).decode("ascii") for i in idx[order[:250]]]
        t0 = time.time(); kn = {s: native(s) for s in raw}; t_native += time.time() - t0
        t0 = time.time(); ko = {s: official(s) for s in raw}; t_official += time.time() - t0
        keys_n += len(raw)
        wn = [v for v, _ in X.pc_walk(raw, kn, pool, 25)]
        wo = X.pc_walk(raw, ko, pool, 100)
        agree_native += int(wn == listed[:25])
        agree_official += int([v for v, _ in wo][:25] == listed[:25])
        if wn != listed[:25]:
            mismatches.append({"mid": mid, "listed": len(listed), "rebuilt": len(wn), "first_diff": next((i for i, (x, y) in enumerate(zip(wn, listed)) if x != y), None)})
        # raw depth needed to reach 100 non-pool identities (None if the 250 raw entries were not enough)
        seen, got, need = set(), 0, None
        for r, s in enumerate(raw, 1):
            k = ko.get(s)
            if k is None or k in seen:
                continue
            seen.add(k)
            if k in pool:
                continue
            got += 1
            if got == 100:
                need = r
                break
        depth_needed.append(need)
        n += 1
    reached = [d for d in depth_needed if d is not None]
    out = {"run": str(a.run), "molecules": n, "prefix_agree_native": agree_native, "prefix_agree_official": agree_official, "mismatches": mismatches[:20],
           "keys": keys_n, "native_ms_per_key": round(1000 * t_native / max(keys_n, 1), 2), "official_ms_per_key": round(1000 * t_official / max(keys_n, 1), 2),
           "pc100_reached_within_250_raw": len(reached), "raw_depth_for_100_median": float(np.median(reached)) if reached else None,
           "raw_depth_for_100_max": max(reached) if reached else None}
    print(json.dumps(out, indent=2))
    if a.out:
        a.out.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
