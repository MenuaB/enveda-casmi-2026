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
    art = Path(os.environ["EXP016_ART"]); ckpt = art / "models" / "mirror" / "best.ckpt"
    h = Harness(); assert h.view("C2", 0).audit(); ranker = MirrorRanker(ckpt, shortlist=100)
    results = []
    for universe in ("full", "pool"):
        for panel in ("HOST", "EXT"):
            r = h.evaluate(ranker, "C2", panel, counts=3, draws=5, folds=[0], max_queries=120,
                           seed=16, universe=universe, tag="exp016_fold0_b1_top100")
            results.append(r); print(json.dumps({k: r.get(k) for k in ("panel", "universe", "mrr", "mrr_ci95")}), flush=True)
    (art / "manifests" / "arm_a.json").write_text(json.dumps({"checkpoint": str(ckpt),
        "checkpoint_sha256": sha256(ckpt), "shortlist": 100, "results": results}, indent=2) + "\n")


if __name__ == "__main__": main()

