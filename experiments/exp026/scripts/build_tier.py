"""EXP026 Part A2: the catalogue tier flags aligned to the universe rows (`exp020-universe-v1` = CASMI_Experiment_020/universe_idx rows).

tier.npy (uint8, one per universe row): bit0 = ChEBI / LIPID MAPS structure (EXP024 asset exp024-chebi-lmsd-v1, CC BY 4.0), bit1 = PubChemLite (EXP024 asset exp024-pubchemlite-cc0-v1, CC0).
The stage's tiers (PLAN.md A2): CAT = view flags COCONUT | NP (LOTUS / NPAtlas) | POOL | TRAIN, or tier bit0; CAT+ = CAT or tier bit1. Official keys are recomputed from the SMILES (stereo-stripped, tautomer-canonical,
5 s timeout) so that the match to the universe is by the scorer's identity, never by the shipped key columns.

    python build_tier.py    -> $D26/assets/tier.npy, tier_stats.json
"""
from __future__ import annotations

import hashlib
import json
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from casmi_harness.identity import official_key  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
A24 = D / "CASMI_Experiment_024/assets"
UIDX = D / "CASMI_Experiment_020/universe_idx"
OUT = D / "CASMI_Experiment_026/assets"


def key(s):
    return official_key(s, timeout_s=5)


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    bio = pickle.load(open(A24 / "exp024-chebi-lmsd-v1/bio_meta.pkl", "rb"))
    pl = pickle.load(open(A24 / "exp024-pubchemlite-cc0-v1/pubchemlite_meta.pkl", "rb"))
    sets = {"chebi_lmsd": list(bio["smiles"]), "pubchemlite": [str(x) for x in pl["smiles"]]}
    keys = {}
    with Pool(16) as p:
        for name, smis in sets.items():
            ks = p.map(key, smis, chunksize=256)
            keys[name] = np.array(sorted({k for k in ks if k}), dtype="S14")
            print(name, len(smis), "smiles ->", len(keys[name]), "official keys", f"{time.time() - t0:.0f}s", flush=True)
    uk = np.load(UIDX / "key.npy", mmap_mode="r")
    n = len(uk)
    tier = np.zeros(n, np.uint8)
    step = 8_000_000
    for bit, name in enumerate(("chebi_lmsd", "pubchemlite")):
        ks = keys[name]
        for a in range(0, n, step):
            chunk = np.asarray(uk[a:a + step])
            i = np.clip(np.searchsorted(ks, chunk), 0, len(ks) - 1)
            tier[a:a + step] |= ((ks[i] == chunk).astype(np.uint8) << bit)
        print(name, "rows flagged", int(((tier >> bit) & 1).sum()), f"{time.time() - t0:.0f}s", flush=True)
    np.save(OUT / "tier.npy", tier)
    h = hashlib.sha256((OUT / "tier.npy").read_bytes()).hexdigest()
    stats = dict(rows=int(n), keys={k: int(len(v)) for k, v in keys.items()}, flagged={"chebi_lmsd": int((tier & 1).sum()), "pubchemlite": int(((tier >> 1) & 1).sum())}, sha256=h,
                 sources={"chebi_lmsd": "exp024-chebi-lmsd-v1 (CC BY 4.0)", "pubchemlite": "exp024-pubchemlite-cc0-v1 (CC0)"}, secs=round(time.time() - t0, 1))
    (OUT / "tier_stats.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
