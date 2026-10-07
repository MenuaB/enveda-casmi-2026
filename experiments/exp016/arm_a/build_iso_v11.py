#!/usr/bin/env python
"""Build the fold-0 ISO v1.1 panel and record a content receipt."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from casmi_harness import iso, paths
from casmi_harness.baselines import B1Prior
from casmi_harness.harness import Harness


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    h = Harness()
    view = h.view("C2", 0)
    assert view.audit()
    panel = iso.build_panel(h, B1Prior(), n_per_fold=100, seed=16, folds=[0])
    panel_path = Path(paths.HARNESS) / "iso_panel.parquet"
    receipt = {
        "panel_version": "1.1",
        "regime": "C2",
        "folds": [0],
        "seed": 16,
        "n": int(len(panel)),
        "panels": {str(k): int(v) for k, v in panel.panel.value_counts().items()},
        "median_same_formula_pool": float(panel.n_same_formula.median()),
        "decoys": {"b1_prior": 15, "uniform_random_from_remainder": 15},
        "path": str(panel_path),
        "sha256": sha256(panel_path),
        "audit_passed": True,
    }
    out = Path(os.environ["EXP016_ART"]) / "manifests"
    out.mkdir(parents=True, exist_ok=True)
    (out / "iso_v11.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == "__main__":
    main()

