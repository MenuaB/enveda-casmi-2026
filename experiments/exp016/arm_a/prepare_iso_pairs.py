#!/usr/bin/env python
import os
from pathlib import Path

import pandas as pd

from casmi_harness import paths
from casmi_harness.dataset import Dataset


def main():
    ds = Dataset()
    p = ds.P
    meta = p.meta
    panel = pd.read_parquet(Path(paths.HARNESS) / "iso_panel.parquet")
    pairs, obs = [], []
    for r in panel.itertuples():
        keys = [r.truth] + list(r.decoys)
        smiles = ds.U.smiles_of(ds.U.index_of(keys))
        for count in (3, 6):
            for draw in range(5):
                qid = f"{r.sidx}_{count}_{draw}"
                pairs.extend((qid, k, s) for k, s in zip(keys, smiles))
                for j, i in enumerate(getattr(r, f"spec_c{count}_d{draw}")):
                    mz, inten = p.peaks(i)
                    obs.append((qid, j, ds.s_adduct[i], int(meta.polarity.iloc[i]),
                                str(meta.instrument_class.iloc[i]), float(meta.precursor_mz.iloc[i]),
                                float(meta.ce_ev.iloc[i]), mz.tolist(), inten.astype(float).tolist()))
    out = Path(os.environ["EXP016_ART"]) / "tmp" / "iso_v11"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(pairs, columns=["qid", "key", "smiles"]).to_parquet(out / "pairs.parquet")
    pd.DataFrame(obs, columns=["qid", "spec_idx", "adduct", "polarity", "instrument",
                                       "precursor_mz", "ce_ev", "mz", "inten"]).to_parquet(out / "obs.parquet")
    print(f"pairs={len(pairs)} obs={len(obs)} out={out}", flush=True)


if __name__ == "__main__":
    main()

