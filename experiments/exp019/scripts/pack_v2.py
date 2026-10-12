#!/usr/bin/env python3
"""EXP019 A0: packed_v2 = packed_v1 (unchanged arrays, same row order) + the new MoNA / GNPS shards appended.

Appending (rather than repacking 2.6M spectra) is exact: `build_packed` cleans every spectrum independently (peaks >= 0.5% of base, at most
128, sorted by m/z), so the v1 rows are byte-identical. Run with the EXP015 venv, repo root on PYTHONPATH.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from casmi_harness import packed as PK  # noqa: E402

D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
V1 = Path(PK.PACKED)
V2 = D19 / "packed_v2"
NEW = ["mona_msnlib.parquet", "mona_casmi2012.parquet", "mona_casmi2016.parquet", "gnps.parquet"]


def main():
    V2.mkdir(parents=True, exist_ok=True)
    meta1 = pd.read_parquet(V1 / "meta.parquet")
    off1 = np.load(V1 / "off.npy")
    mz1 = np.load(V1 / "mz.npy", mmap_mode="r")
    it1 = np.load(V1 / "inten.npy", mmap_mode="r")
    metas, mzs, its, lens = [], [], [], []
    for fn in NEW:
        t = pq.read_table(D19 / "spectra_v2" / fn)
        meta = t.select([c for c in PK.META_COLS if c in t.column_names]).to_pandas()
        meta["ce_ev"] = [float(np.mean(c)) if c else np.nan for c in t.column("ce_ev").to_pylist()]
        for a, b in zip(t.column("mz").to_pylist(), t.column("inten").to_pylist()):
            m, i = PK._clean(a, b)
            mzs.append(m)
            its.append(i)
            lens.append(len(m))
        meta["file"] = fn
        metas.append(meta)
        print("packed", fn, len(meta), flush=True)
    meta2 = pd.concat([meta1] + metas, ignore_index=True)
    off2 = np.concatenate([off1, off1[-1] + np.cumsum(lens)])
    assert len(off2) == len(meta2) + 1
    np.save(V2 / "mz.npy", np.concatenate([np.asarray(mz1)] + mzs))
    np.save(V2 / "inten.npy", np.concatenate([np.asarray(it1)] + its))
    np.save(V2 / "off.npy", off2)
    meta2.to_parquet(V2 / "meta.parquet")
    rep = {"v1_rows": int(len(meta1)), "new_rows": int(len(meta2) - len(meta1)), "rows": int(len(meta2)), "peaks": int(off2[-1]),
           "new_by_source": meta2.iloc[len(meta1):].source.value_counts().to_dict()}
    (V2 / "pack_v2_report.json").write_text(json.dumps(rep, indent=2) + "\n")
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
