"""Write pairs/obs parquet for b4_glacier_score.py from the frozen ISO panel."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, pandas as pd
from casmi_harness import paths
from casmi_harness.dataset import Dataset
from casmi_harness.universe import Universe
ds = Dataset(); P = ds.P; m = P.meta; df = pd.read_parquet(paths.HARNESS + "/iso_panel.parquet")
pairs, obs = [], []
for r in df.itertuples():
    keys = [r.truth] + list(r.decoys); sm = ds.U.smiles_of(ds.U.index_of(keys))
    for c in (3, 6):
        for d in range(5):
            qid = f"{r.sidx}_{c}_{d}"
            pairs += [(qid, k, s) for k, s in zip(keys, sm)]
            for j, i in enumerate(getattr(r, f"spec_c{c}_d{d}")):
                mz, it = P.peaks(i)
                obs.append((qid, j, ds.s_adduct[i], float(m.precursor_mz.iloc[i]), float(m.ce_ev.iloc[i]), mz.tolist(), it.astype(float).tolist()))
out = paths.ART + "/tmp/b4_iso"; os.makedirs(out, exist_ok=True)
pd.DataFrame(pairs, columns=["qid", "key", "smiles"]).to_parquet(out + "/pairs.parquet")
pd.DataFrame(obs, columns=["qid", "spec_idx", "adduct", "precursor_mz", "ce_ev", "mz", "inten"]).to_parquet(out + "/obs.parquet"); print(len(pairs), len(obs))
