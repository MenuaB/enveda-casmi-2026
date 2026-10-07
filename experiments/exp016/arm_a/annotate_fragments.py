#!/usr/bin/env python
"""CPU MAGMa fragment annotation for one shard of the Mirror subset."""
from __future__ import annotations

import multiprocessing as mp
import os
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd

sys.modules.setdefault("rdkit.Chem.Draw", types.ModuleType("rdkit.Chem.Draw"))
from casmi_exp009 import pygmtools_compat, torch_scatter_compat
sys.modules.setdefault("torch_scatter", torch_scatter_compat)
sys.modules.setdefault("pygmtools", pygmtools_compat)

from casmi_harness.packed import Packed
from ms_pred import common
from ms_pred.magma.fragmentation import FragmentEngine, FRAGMENT_ENGINE_PARAMS


PACKED = None


def annotate_molecule(item):
    sidx, smiles, entries = item
    try:
        engine = FragmentEngine(mol_str=smiles, **FRAGMENT_ENGINE_PARAMS)
        engine.generate_fragments()
        _, _, _, masses, _ = engine.get_frag_masses()
        order = np.argsort(masses)
        masses = np.asarray(masses)[order]
    except Exception:
        return [(int(row), 0, 0, 0.0, False) for row, _ in entries]
    out = []
    for row, adduct in entries:
        mz, inten = PACKED.peaks(int(row))
        if len(mz) > 50:
            take = np.argpartition(inten, -50)[-50:]
            mz, inten = mz[take], inten[take]
        if adduct not in common.ion2mass or not len(masses):
            out.append((int(row), int(len(mz)), 0, 0.0, True)); continue
        adjusted = mz - common.ion2mass[adduct]
        adjusted_e = mz + common.ELECTRON_MASS if common.is_positive_adduct(adduct) else mz - common.ELECTRON_MASS
        pos = np.searchsorted(masses, adjusted)
        pos_e = np.searchsorted(masses, adjusted_e)
        best = np.full(len(mz), np.inf)
        for p, vals in ((pos, adjusted), (pos_e, adjusted_e)):
            for delta in (-1, 0):
                ix = np.clip(p + delta, 0, len(masses) - 1)
                best = np.minimum(best, np.abs(masses[ix] - vals) / np.maximum(masses[ix], 1e-9) * 1e6)
        hit = best <= 20.0
        coverage = float(inten[hit].sum() / max(float(inten.sum()), 1e-12))
        out.append((int(row), int(len(mz)), int(hit.sum()), coverage, True))
    return out


def main():
    global PACKED
    art = Path(os.environ["EXP016_ART"])
    shard = int(os.environ.get("SLURM_ARRAY_TASK_ID", "0"))
    nshards = int(os.environ.get("ANNOTATION_SHARDS", "16"))
    frame = pd.read_parquet(art / "arm_a" / "subset.parquet",
                            columns=["row", "sidx", "smiles", "adduct"])
    frame = frame[frame.sidx % nshards == shard]
    PACKED = Packed()
    items = []
    for sidx, g in frame.groupby("sidx", sort=False):
        items.append((int(sidx), str(g.smiles.iloc[0]), list(zip(g.row.astype(int), g.adduct.astype(str)))))
    print(f"shard={shard}/{nshards} molecules={len(items)} spectra={len(frame)}", flush=True)
    ctx = mp.get_context("fork")
    rows = []
    with ctx.Pool(processes=8) as pool:
        for j, result in enumerate(pool.imap_unordered(annotate_molecule, items, chunksize=8)):
            rows.extend(result)
            if (j + 1) % 1000 == 0:
                print(f"annotated molecules={j+1}/{len(items)}", flush=True)
    out = art / "arm_a" / "annotations"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["row", "n_peaks", "n_annotated", "annotated_intensity_fraction",
                                "fragmentation_ok"]).sort_values("row").to_parquet(out / f"part-{shard:02d}.parquet", index=False)
    print(f"wrote rows={len(rows)}", flush=True)


if __name__ == "__main__":
    main()

