#!/usr/bin/env python
from __future__ import annotations

import json
import os
from pathlib import Path

from casmi_harness.baselines import B1Prior
from casmi_harness.harness import Harness
from experiments.exp016.arm_c.prior import LearnedPrior, train_prior


def main():
    art = Path(os.environ["EXP016_ART"])
    model_dir = art / "models" / os.environ.get("PRIOR_MODEL_NAME", "prior_v1")
    manifest_name = os.environ.get("PRIOR_MANIFEST", "arm_c.json")
    tag = os.environ.get("PRIOR_TAG", "exp016_fold0")
    h = Harness()
    assert h.view("C2", 0).audit()
    train = train_prior(h, model_dir)
    results = []
    for ranker in (B1Prior(), LearnedPrior(model_dir)):
        for universe in ("full", "pool"):
            for panel in ("HOST", "EXT"):
                r = h.evaluate(ranker, "C2", panel, counts=3, draws=5, folds=[0],
                               max_queries=120, seed=16, universe=universe,
                               tag=tag)
                results.append(r)
                print(json.dumps({k: r.get(k) for k in ("ranker", "panel", "universe", "n_queries", "mrr", "mrr_ci95")}), flush=True)
    out = art / "manifests"
    out.mkdir(exist_ok=True)
    (out / manifest_name).write_text(json.dumps({"training": train, "results": results}, indent=2) + "\n")


if __name__ == "__main__":
    main()
