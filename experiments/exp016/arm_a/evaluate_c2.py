#!/usr/bin/env python
import hashlib
import json
import os
from pathlib import Path

from casmi_harness.harness import Harness
from experiments.exp016.arm_a.mirror_ranker import MirrorRanker


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
    return h.hexdigest()


def main():
    art = Path(os.environ["EXP016_ART"])
    ckpt = Path(os.environ.get("MIRROR_CHECKPOINT", art / "models" / "mirror" / "best.ckpt"))
    h = Harness(); assert h.view("C2", 0).audit()
    shortlist = int(os.environ.get("MIRROR_SHORTLIST", "100"))
    ranker = MirrorRanker(ckpt, shortlist=shortlist)
    ranker.name = os.environ.get("MIRROR_RANKER", ranker.name)
    results = []
    for universe in ("full", "pool"):
        for panel in ("HOST", "EXT"):
            r = h.evaluate(ranker, "C2", panel, counts=3, draws=5, folds=[0], max_queries=120,
                           seed=16, universe=universe, tag="exp016_fold0_b1_top100")
            results.append(r); print(json.dumps({k: r.get(k) for k in ("panel", "universe", "mrr", "mrr_ci95")}), flush=True)
    manifest = os.environ.get("MIRROR_MANIFEST", "arm_a.json")
    (art / "manifests" / manifest).write_text(json.dumps({"checkpoint": str(ckpt),
        "checkpoint_sha256": sha256(ckpt), "shortlist": shortlist, "results": results}, indent=2) + "\n")


if __name__ == "__main__": main()
