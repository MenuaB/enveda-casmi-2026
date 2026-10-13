"""EXP020 D1: the compact universe asset for the hidden-run stage (Kaggle dataset `exp020-universe-v1`).

All columns are aligned to universe.parquet rows (mass-sorted, 94.47M rows):
  mass.npy        f8   neutral monoisotopic mass
  fid.npy         i4   formula id (formulas.json: id -> Hill formula string)
  flags.npy       u1   bit0 neutral single-fragment, bit1 COCONUT (2026), bit2 PubChem, bit3 NP database (LOTUS/NPAtlas), bit4 in the pipeline pool, bit5 in train (library), bit6 eligible candidate
                       (the harness `has_spectra` flag is NOT included: it is True for every BENCH truth)
  pop.npy         f4   log1p(SID) + log1p(PMID) count prior (the PubChem-channel popularity quantity)
  smiles.bin / smiles_off.npy   concatenated stereo-free SMILES (ascii) and int64 offsets (n+1)
  formulas.json   id -> Hill formula
    d1_build_universe_dataset.py OUTDIR
"""
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
t0 = time.time()
fl = np.asarray(np.load(C.UIDX / "flags.npy", mmap_mode="r")); f2 = np.asarray(np.load(C.UIDX / "flags2.npy", mmap_mode="r"))
flags = ((fl & 1) | (((fl >> 2) & 1) << 1) | (((fl >> 3) & 1) << 2) | (((fl >> 4) & 1) << 3) | ((f2 & 1) << 4) | (((f2 >> 1) & 1) << 5) | (((f2 >> 2) & 1) << 6)).astype("u1")
np.save(out / "flags.npy", flags)
shutil.copyfile(C.UIDX / "mass.npy", out / "mass.npy")
shutil.copyfile(C.UIDX / "formula_id.npy", out / "fid.npy")
shutil.copyfile(C.UIDX / "formulas.json", out / "formulas.json")
sid = np.load(C.UIDX / "sid.npy", mmap_mode="r"); pm = np.load(C.UIDX / "pmid.npy", mmap_mode="r")
np.save(out / "pop.npy", (np.log1p(np.asarray(sid)) + np.log1p(np.asarray(pm))).astype("f4"))
print("columns", f"{time.time()-t0:.0f}s", flush=True)
f = pq.ParquetFile(C.UNIVERSE)
off = [0]
with open(out / "smiles.bin", "wb") as fh:
    for g in range(f.metadata.num_row_groups):
        col = f.read_row_group(g, columns=["smiles"]).column("smiles").to_pylist()
        for s in col:
            b = s.encode("ascii")
            fh.write(b)
            off.append(off[-1] + len(b))
        if g % 10 == 0:
            print("row group", g, f"{time.time()-t0:.0f}s", flush=True)
np.save(out / "smiles_off.npy", np.array(off, dtype=np.int64))
assert len(off) - 1 == len(flags), (len(off), len(flags))
print("done", len(flags), "rows", f"{time.time()-t0:.0f}s", "smiles bytes", off[-1])
