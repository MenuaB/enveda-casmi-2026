"""EXP027 Part M: the catalogue-tier (CAT) table used for decoy formulas and for the retrieval evaluation: one row per universe row in tier CAT (prep_pools.cat_mask), mass-sorted
(the universe is mass-sorted), with SMILES, official key and Hill formula. Output: DIR/cat_table.parquet."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prep_pools as PP  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args()
a.out.mkdir(parents=True, exist_ok=True)
flags, flags2 = np.load(PP.UIDX / "flags.npy", mmap_mode="r"), np.load(PP.UIDX / "flags2.npy", mmap_mode="r")
tier = np.load(PP.TIER, mmap_mode="r")
cat = np.zeros(len(flags), bool)
for lo in range(0, len(flags), 8_000_000):
    sl = slice(lo, lo + 8_000_000)
    cat[sl], _ = PP.cat_mask(np.asarray(flags[sl]), np.asarray(flags2[sl]), np.asarray(tier[sl]))
rows = np.nonzero(cat)[0]
mass = np.load(PP.UIDX / "mass.npy", mmap_mode="r")
fid = np.load(PP.UIDX / "formula_id.npy", mmap_mode="r")
key = np.load(PP.UIDX / "key.npy", mmap_mode="r")
formulas = json.load(open(PP.UIDX / "formulas.json"))
col = pq.read_table(PP.UNIVERSE, columns=["smiles"]).column("smiles").cast(pa.large_string())
smiles = col.take(pa.array(rows)).to_pylist()
df = pd.DataFrame({"row": rows, "mass": np.asarray(mass[rows], dtype=np.float64), "fid": np.asarray(fid[rows], dtype=np.int32),
                   "formula": [formulas[int(f)] for f in np.asarray(fid[rows])], "key": [k.decode() for k in np.asarray(key[rows])], "smiles": smiles})
assert np.all(np.diff(df.mass.to_numpy()) >= 0)
df.to_parquet(a.out / "cat_table.parquet", index=False)
print(len(df), "CAT rows; mass range", df.mass.min(), df.mass.max())
