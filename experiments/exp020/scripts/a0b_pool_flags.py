"""EXP020 A0b: deployable membership flags for the universe index.

The universe's `has_spectra` flag is NOT deployable: the harness ingested the BENCH query spectra (Enveda-180 Zenodo, MassBank) into the spectra store, so every BENCH truth carries
has_spectra = True (1.4% of other candidates do). Library membership must come from the competition's train set; pool membership from the pipeline pool (pool_meta.parquet, src 1 =
train, 2/3 = COCONUT / ChEBI / LipidMaps).

Writes $D20/universe_idx/flags2.npy (u1): bit0 key in the pipeline pool, bit1 key in train (library), bit2 eligible candidate = neutral single-fragment AND (in PubChem OR in pool OR COCONUT/NP).
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

t0 = time.time()
pm = pd.read_parquet(C.POOL_DIR / "pool_meta.parquet", columns=["key", "src"])
keys = np.load(C.UIDX / "key.npy", mmap_mode="r")
flags = np.load(C.UIDX / "flags.npy", mmap_mode="r")
out = np.zeros(len(keys), "u1")
for bit, sel in ((0, pm.key.values), (1, pm.key.values[pm.src.values == 1])):
    pk = np.sort(np.array([k.encode() for k in sel], dtype="S14"))
    for a in range(0, len(keys), 8_000_000):
        kk = np.asarray(keys[a:a + 8_000_000])
        pos = np.minimum(np.searchsorted(pk, kk), len(pk) - 1)
        out[a:a + len(kk)] |= ((pk[pos] == kk).astype("u1") << bit)
    print("bit", bit, int(((out >> bit) & 1).sum()), f"{time.time()-t0:.0f}s", flush=True)
fl = np.asarray(flags)
elig = ((fl & 1) > 0) & (((fl & 8) > 0) | ((fl & 4) > 0) | ((fl & 16) > 0) | ((out & 1) > 0))
out |= (elig.astype("u1") << 2)
np.save(C.UIDX / "flags2.npy", out)
print("eligible", int(elig.sum()), "of neutral single-fragment", int((fl & 1).sum()), "has_spectra-only dropped", int((((fl & 1) > 0) & ~elig).sum()), f"{time.time()-t0:.0f}s")
