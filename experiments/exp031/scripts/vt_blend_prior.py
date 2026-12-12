"""EXP031, FRANK track: a blended route prior for the virtual natural-product tier: the public prior vt_lp_e1 and OUR prior version 2, row by row,
in the PUBLIC row order (the public library casmi26-vt0 stays the build's library; only the prior file changes).

    vt_blend_prior.py     -> vt_own/lpb1/vt_lp_b50.npy, vt_lp_b25.npy (float16), datasets/exp031-vt-blend-lp1/ (the same files + MANIFEST.json + dataset-metadata.json)
    vt_blend_prior.py 2   -> vt_own/lpb2/vt_lp_b100.npy, datasets/exp031-vt-blend-lp2/ (weight 1.0: our prior alone, rank-matched; holds the public prior's values, so FRANK only too)

Steps: (1) the row map own -> public by exact SMILES (the two libraries hold the same 47,702,392 structures; vt_own_prior_compare.py's map, made again);
(2) our prior is brought to the public prior's value distribution (rank transform over all rows: our k-th smallest value takes the public k-th smallest),
so the blend keeps the scale the public cell's prior weight (0.25) and merge margins (1.5 / 1.0) are set for; (3) blend = (1 - w) * public + w * ours_matched.

The files hold the public prior (CC-BY-NC-SA-4.0, no build code): a FRANK asset. An own build never mounts them (they are not in vt_own_pins.json 'priors').
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_vt_own as B  # noqa: E402
import vt_own_compare as C  # noqa: E402

PUB_LP = B.D31 / "untrusted/vt_public/casmi26-vtlp/vt_lp_e1.npy"
PUB_SHA = "3f25f53c76536fcfb8a1d04477c64b134d83bf0f758155f8e4ba9c9ac3ef26a4"       # vt_port.PINS
OWN_LP = B.ROOT / "lp2/vt_lp_own2.npy"
OWN_SHA = "829b56cbdc45a0bf71f1a6301abb5f20de10085aeb6d89be8cc740e0fc7ccff5"       # vt_own_pins.json, priors.own2
# Set 1 (12-11): the two blends read on the board (b50, b25). Set 2 (12-12): weight 1.0, our prior alone in the public prior's value distribution and row order
# (the end of the dose 0 / 0.25 / 0.5 / 1; a dataset of its own, so the dataset the kernels of 12-11 and 12-12 mount is not touched). `vt_blend_prior.py [1|2]`.
SETS = {"1": ("lpb1", "exp031-vt-blend-lp1", (("b50", 0.5), ("b25", 0.25))), "2": ("lpb2", "exp031-vt-blend-lp2", (("b100", 1.0),))}
SET = sys.argv[1] if len(sys.argv) > 1 else "1"
OUT, DS = B.ROOT / SETS[SET][0], B.D31 / "datasets" / SETS[SET][1]
SLUG = "menoobedrosian/" + SETS[SET][1]
BLENDS = SETS[SET][2]


def pearson(a, b):
    a = a.astype(np.float64); b = b.astype(np.float64)
    return float(np.corrcoef(a, b)[0, 1])


def main():
    t0 = time.time(); OUT.mkdir(parents=True, exist_ok=True); DS.mkdir(parents=True, exist_ok=True)
    assert B.sha256(PUB_LP) == PUB_SHA and B.sha256(OWN_LP) == OWN_SHA, "the two priors are not the pinned files"
    O = B.read_tier(B.ROOT / "v1"); T = B.read_tier(C.PUB); N = len(O["mass"]); assert len(T["mass"]) == N
    e1 = np.asarray(np.load(PUB_LP, allow_pickle=False)); own = np.asarray(np.load(OWN_LP, allow_pickle=False))
    assert e1.dtype == np.float16 and own.dtype == np.float16 and e1.shape == (N,) and own.shape == (N,)
    ho, hp = C.row_hashes(O), C.row_hashes(T); assert len(np.unique(ho)) == N and len(np.unique(hp)) == N, "duplicate SMILES (or a hash collision)"
    _, io, ip = np.intersect1d(ho, hp, assume_unique=True, return_indices=True); assert len(io) == N, "the two libraries do not hold the same SMILES"
    del ho, hp
    own_pub = np.empty(N, np.float32); own_pub[ip] = own[io].astype(np.float32)             # our prior in the public row order
    chk = B.ROOT / "ab_public_prior/vt_lp_e1_on_own.npy"                                   # the map agrees with the one of 11-28 (the public prior in our row order)
    if chk.is_file():
        to_pub = np.empty(N, np.int64); to_pub[io] = ip
        assert np.array_equal(e1[to_pub], np.load(chk, allow_pickle=False)), "the row map differs from the one of vt_own_prior_compare.py"
        del to_pub
    del io, ip
    print(f"map made, {time.time() - t0:.0f}s", flush=True)
    e32 = e1.astype(np.float32); assert np.isfinite(e32).all() and np.isfinite(own_pub).all()
    order = np.argsort(own_pub, kind="stable"); matched = np.empty(N, np.float32); matched[order] = np.sort(e32); del order
    stats = {"pearson_public_vs_own": pearson(e32, own_pub), "pearson_public_vs_own_matched": pearson(e32, matched),
             "public": {"mean": float(e32.mean(dtype=np.float64)), "sd": float(e32.std(dtype=np.float64)), "p99.9": float(np.quantile(e32[::97], 0.999))},
             "own": {"mean": float(own_pub.mean(dtype=np.float64)), "sd": float(own_pub.std(dtype=np.float64)), "p99.9": float(np.quantile(own_pub[::97], 0.999))}}
    files = {}
    for name, w in BLENDS:
        b = ((1.0 - w) * e32 + w * matched).astype(np.float16); f = f"vt_lp_{name}.npy"
        assert b.shape == (N,) and np.isfinite(b.astype(np.float32)).all()
        np.save(OUT / f, b)
        if (DS / f).exists():
            os.replace(DS / f, DS / (f + ".old"))
        os.link(OUT / f, DS / f)
        b32 = b.astype(np.float32)
        files[f] = {"bytes": (OUT / f).stat().st_size, "sha256": B.sha256(OUT / f), "weight_of_our_prior": w,
                    "pearson_with_public": pearson(b32, e32), "pearson_with_own_matched": pearson(b32, matched),
                    "mean": float(b32.mean(dtype=np.float64)), "sd": float(b32.std(dtype=np.float64)), "p99.9": float(np.quantile(b32[::97], 0.999))}
        print(f, json.dumps(files[f]), flush=True)
    man = {"name": "EXP031 blended route prior for the virtual natural-product tier (FRANK track), set %s" % SET,
           "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": N, "dtype": "float16",
           "row_order": "public casmi26-vt0 (the public library's own row order)",
           "meaning": "blend = (1 - w) * public vt_lp_e1 + w * (our prior version 2, rank-transformed over all rows to the public prior's value distribution)",
           "licence": "holds the public prior casmi26-vtlp/vt_lp_e1.npy (CC-BY-NC-SA-4.0): non-commercial; FRANK track only, never mounted by an own build",
           "inputs": {"public_vt_lp_e1_sha256": PUB_SHA, "own_vt_lp_own2_sha256": OWN_SHA, "row_map": "exact SMILES, one-to-one (the two libraries hold the same structures)"},
           "stats": stats, "files": files, "slug": SLUG, "seconds": round(time.time() - t0, 1)}
    (OUT / "MANIFEST.json").write_text(json.dumps(man, indent=1) + "\n"); (DS / "MANIFEST.json").write_text(json.dumps(man, indent=1) + "\n")
    (DS / "dataset-metadata.json").write_text(json.dumps({"title": SLUG.split("/")[1], "id": SLUG, "licenses": [{"name": "other"}]}, indent=2) + "\n")
    print(json.dumps(stats), flush=True); print(f"done, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
