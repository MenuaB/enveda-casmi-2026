#!/usr/bin/env python
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from casmi_harness.harness import Harness
from experiments.exp016.arm_b.judge import JudgeRanker


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
    return h.hexdigest()


def main():
    art = Path(os.environ["EXP016_ART"])
    ckpt = art / "models" / "judge" / "best.pt"
    ssl = art / "models" / "dreams" / "ssl_model.ckpt"
    h = Harness(); assert h.view("C2", 0).audit()
    ranker = JudgeRanker(ckpt, ssl, shortlist=1000)
    results = []
    for universe in ("full", "pool"):
        for panel in ("HOST", "EXT"):
            r = h.evaluate(ranker, "C2", panel, counts=3, draws=5, folds=[0],
                           max_queries=120, seed=16, universe=universe, tag="exp016_fold0")
            results.append(r)
            print(json.dumps({k: r.get(k) for k in ("ranker", "panel", "universe", "n_queries", "mrr", "mrr_ci95")}), flush=True)
    receipt = {"checkpoint": str(ckpt), "checkpoint_sha256": sha256(ckpt),
               "ssl_checkpoint": str(ssl), "ssl_sha256": sha256(ssl),
               "shortlist": 1000, "results": results}
    (art / "manifests" / "arm_b.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__": main()

