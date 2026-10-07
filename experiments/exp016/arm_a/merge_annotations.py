#!/usr/bin/env python
import hashlib
import json
import os
from pathlib import Path

import pandas as pd


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def main():
    art = Path(os.environ["EXP016_ART"])
    root = art / "arm_a" / "annotations"
    parts = sorted(root.glob("part-*.parquet"))
    if len(parts) != 16:
        raise RuntimeError(f"expected 16 annotation shards, found {len(parts)}")
    frame = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True).sort_values("row")
    if len(frame) != 500_000 or frame.row.duplicated().any():
        raise RuntimeError(f"annotation coverage mismatch: rows={len(frame)} dup={frame.row.duplicated().sum()}")
    path = art / "arm_a" / "annotations.parquet"
    frame.to_parquet(path, index=False)
    receipt = {"method": "ms-pred MAGMa FragmentEngine, nearest fragment within 20 ppm, top 50 peaks",
               "n_spectra": int(len(frame)), "fragmentation_ok": int(frame.fragmentation_ok.sum()),
               "spectra_with_annotation": int((frame.n_annotated > 0).sum()),
               "mean_annotated_intensity_fraction": float(frame.annotated_intensity_fraction.mean()),
               "path": str(path), "sha256": sha256(path)}
    (art / "manifests" / "arm_a_annotations.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == "__main__":
    main()

