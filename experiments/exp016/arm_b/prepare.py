#!/usr/bin/env python
"""Build the fold-0 Judge molecule/spectrum index and scaffold-hard negatives."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold

from casmi_harness.harness import Harness


def scaffold(smiles: str) -> str:
    try:
        mol = Chem.MolFromSmiles(smiles)
        return MurckoScaffold.MurckoScaffoldSmiles(mol=mol, includeChirality=False) if mol is not None else ""
    except Exception:
        return ""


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
    ds, s, u = h.ds, h.ds.S, h.ds.U
    mask = view.train_spectra_mask() & ds.s_query_ok
    train_structs = set(view.train_structures().tolist())
    qkeys = set(s.key.iloc[view.query_structs])
    rng = np.random.default_rng(16)
    rows = []
    candidates = np.unique(ds.s_struct[np.flatnonzero(mask)])
    candidates = candidates[(candidates >= 0)]
    for j, st in enumerate(candidates):
        if int(st) not in train_structs:
            continue
        sp = ds.spectra_of(int(st))
        sp = sp[mask[sp]]
        if len(sp) == 0:
            continue
        key = str(s.key.iloc[st])
        smi = str(s.smiles.iloc[st])
        form = str(s.formula.iloc[st])
        mass = float(s.mass.iloc[st])
        truth_scaf = str(s.scaffold.iloc[st]) or scaffold(smi)
        idx = u.candidates([mass], 10.0)
        forms = u.df["formula"].to_numpy()[idx]
        ii = idx[forms == form]
        if len(ii) < 2:
            continue
        order = rng.permutation(len(ii))[: min(64, len(ii))]
        trial_idx = ii[order]
        trial_keys = u.keys_of(trial_idx)
        trial_smiles = u.smiles_of(trial_idx)
        neg_key = neg_smi = neg_scaf = None
        for k, sm in zip(trial_keys, trial_smiles):
            if k == key or k in qkeys:
                continue
            sc = scaffold(sm)
            if sc and sc != truth_scaf:
                neg_key, neg_smi, neg_scaf = str(k), str(sm), sc
                break
        if neg_key is None:
            continue
        rows.append({"sidx": int(st), "key": key, "smiles": smi, "formula": form,
                     "scaffold": truth_scaf, "spectra": sp.astype(np.int32).tolist(),
                     "hard_key": neg_key, "hard_smiles": neg_smi, "hard_scaffold": neg_scaf})
        if (j + 1) % 5000 == 0:
            print(f"prepared {len(rows)} judge molecules", flush=True)
    out = art / "arm_b"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "train_index.parquet"
    frame = pd.DataFrame(rows)
    frame.to_parquet(path, index=False)
    spec = np.concatenate([np.asarray(x, dtype=np.int64) for x in frame.spectra])
    meta = ds.P.meta
    receipt = {"regime": "C2", "fold": 0, "audit_passed": True,
               "n_molecules": int(len(frame)), "n_spectra": int(len(spec)),
               "positive_spectra": int((meta.polarity.to_numpy()[spec] > 0).sum()),
               "negative_spectra": int((meta.polarity.to_numpy()[spec] < 0).sum()),
               "same_formula_negatives": True, "different_scaffold_negatives": True,
               "heldout_query_keys_excluded_from_negatives": True,
               "path": str(path), "sha256": sha256(path)}
    manifests = art / "manifests"
    manifests.mkdir(exist_ok=True)
    (manifests / "arm_b_data.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == "__main__":
    main()
