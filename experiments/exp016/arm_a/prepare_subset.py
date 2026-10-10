#!/usr/bin/env python
"""Select the audited ~0.5M-spectrum Mirror fine-tuning subset."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from casmi_harness.harness import Harness


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def main():
    art = Path(os.environ["EXP016_ART"])
    h = Harness()
    view = h.view("C2", 0)
    assert view.audit()
    ds, s, meta = h.ds, h.ds.S, h.ds.P.meta
    allowed = view.train_spectra_mask() & ds.s_query_ok
    st = np.clip(ds.s_struct, 0, None)
    target = allowed & ((meta.instrument_class.to_numpy() == "timsTOF") |
                        s.np_like.to_numpy()[st]) & (ds.s_struct >= 0)
    rng = np.random.default_rng(16)
    selected = []
    for pol in (-1, 1):
        rows = np.flatnonzero(target & (meta.polarity.to_numpy() == pol))
        selected.append(rng.choice(rows, size=min(250_000, len(rows)), replace=False))
    chosen = np.sort(np.concatenate(selected))
    # If one polarity has fewer than 250k, fill toward 500k from the other mode.
    if len(chosen) < 500_000:
        remain = np.setdiff1d(np.flatnonzero(target), chosen, assume_unique=True)
        fill = rng.choice(remain, size=min(500_000 - len(chosen), len(remain)), replace=False)
        chosen = np.sort(np.r_[chosen, fill])
    assert np.all(allowed[chosen])
    si = ds.s_struct[chosen]
    keys = s.key.to_numpy()[si]
    smiles = s.smiles.to_numpy()[si]
    frame = pd.DataFrame({
        "row": chosen.astype(np.int64), "sidx": si.astype(np.int32), "key": keys,
        "smiles": smiles, "formula": s.formula.to_numpy()[si],
        "adduct": ds.s_adduct[chosen], "polarity": meta.polarity.to_numpy()[chosen].astype(np.int8),
        "instrument": meta.instrument_class.to_numpy()[chosen],
        "ce_ev": meta.ce_ev.to_numpy()[chosen].astype(np.float32),
        "precursor_mz": meta.precursor_mz.to_numpy()[chosen].astype(np.float32),
    })
    # Structure-disjoint internal validation split, still entirely inside fold-0 training.
    structures = np.unique(si)
    val_structs = set(rng.choice(structures, size=max(1, len(structures) // 50), replace=False).tolist())
    frame["split"] = np.where(frame.sidx.isin(val_structs), "val", "train")
    out = art / "arm_a"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "subset.parquet"
    frame.to_parquet(path, index=False)
    receipt = {
        "regime": "C2", "fold": 0, "audit_passed": True, "seed": 16,
        "selection": "train_spectra_mask & query_ok & (timsTOF | NP-like)",
        "n_spectra": int(len(frame)), "n_structures": int(frame.sidx.nunique()),
        "n_train": int((frame.split == "train").sum()), "n_val": int((frame.split == "val").sum()),
        "positive": int((frame.polarity > 0).sum()), "negative": int((frame.polarity < 0).sum()),
        "timstof": int((frame.instrument == "timsTOF").sum()),
        "path": str(path), "sha256": sha256(path),
    }
    manifests = art / "manifests"
    manifests.mkdir(exist_ok=True)
    (manifests / "arm_a_data.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == "__main__":
    main()

