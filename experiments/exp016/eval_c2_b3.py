#!/usr/bin/env python
import json
import os
from pathlib import Path

from casmi_harness.b2 import B3Fusion
from casmi_harness.harness import Harness


def main():
    art = Path(os.environ["EXP016_ART"])
    manifest = os.environ.get("B3_MANIFEST", "b3_fold0.json")
    tag = os.environ.get("B3_TAG", "exp016_fold0")
    h = Harness(); assert h.view("C2", 0).audit()
    results = []
    for universe in ("full", "pool"):
        for panel in ("HOST", "EXT"):
            r = h.evaluate(B3Fusion(), "C2", panel, counts=3, draws=5, folds=[0],
                           max_queries=120, seed=16, universe=universe, tag=tag)
            results.append(r); print(json.dumps(r), flush=True)
    (art / "manifests" / manifest).write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__": main()
