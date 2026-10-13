"""EXP020 A0: compact column index of the EXP015 universe (94.5M structures, mass-sorted) for window / formula queries.

Writes under $D20/universe_idx/: mass.npy (f8), formula_id.npy (i4), formulas.json (id -> Hill formula string), flags.npy (u1: bit0 neutral single-fragment,
bit1 has_spectra, bit2 in_coconut_2026, bit3 in_pubchem, bit4 in_npatlas|lotus), sid.npy / pmid.npy / patent.npy (f4), ncid.npy (i4), key.npy (S14).
Row i here is row i of universe.parquet. No label is read.
"""
import json
import sys
import time

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

COLS = ["key", "formula", "mass", "n_frag", "charge", "n_cids", "pmid", "patent", "sid", "in_pubchem", "in_coconut_2026", "in_lotus_2022", "in_npatlas", "has_spectra"]
t0 = time.time()
f = pq.ParquetFile(C.UNIVERSE)
n = f.metadata.num_rows
mass = np.empty(n, "f8"); fid = np.empty(n, "i4"); flags = np.zeros(n, "u1")
sid = np.empty(n, "f4"); pmid = np.empty(n, "f4"); pat = np.empty(n, "f4"); ncid = np.empty(n, "i4"); key = np.empty(n, "S14")
vocab: dict = {}
pos = 0
for g in range(f.metadata.num_row_groups):
    t = f.read_row_group(g, columns=COLS)
    m = t.num_rows
    sl = slice(pos, pos + m)
    mass[sl] = t.column("mass").to_numpy()
    forms = t.column("formula").to_pylist()
    ids = np.empty(m, "i4")
    for i, s in enumerate(forms):
        j = vocab.get(s)
        if j is None:
            j = vocab[s] = len(vocab)
        ids[i] = j
    fid[sl] = ids
    nf = t.column("n_frag").to_numpy(zero_copy_only=False); ch = t.column("charge").to_numpy(zero_copy_only=False)
    fl = ((nf <= 1) & (ch == 0)).astype("u1")
    for bit, name in ((1, "has_spectra"), (2, "in_coconut_2026"), (3, "in_pubchem")):
        fl |= (t.column(name).to_numpy(zero_copy_only=False).astype(bool).astype("u1") << bit)
    fl |= ((t.column("in_lotus_2022").to_numpy(zero_copy_only=False).astype(bool) | t.column("in_npatlas").to_numpy(zero_copy_only=False).astype(bool)).astype("u1") << 4)
    flags[sl] = fl
    sid[sl] = np.nan_to_num(t.column("sid").to_numpy(zero_copy_only=False).astype("f4"))
    pmid[sl] = np.nan_to_num(t.column("pmid").to_numpy(zero_copy_only=False).astype("f4"))
    pat[sl] = np.nan_to_num(t.column("patent").to_numpy(zero_copy_only=False).astype("f4"))
    ncid[sl] = t.column("n_cids").to_numpy(zero_copy_only=False).astype("i4")
    kb = pc.cast(t.column("key").combine_chunks(), pa.binary(14))
    key[sl] = np.frombuffer(kb.buffers()[1], dtype="S14", count=m, offset=kb.offset * 14)
    pos += m
    if g % 10 == 0:
        print(f"row group {g}/{f.metadata.num_row_groups} {time.time()-t0:.0f}s vocab {len(vocab)}", flush=True)
assert pos == n and np.all(np.diff(mass) >= 0)
out = C.UIDX
for name, arr in (("mass", mass), ("formula_id", fid), ("flags", flags), ("sid", sid), ("pmid", pmid), ("patent", pat), ("ncid", ncid), ("key", key)):
    np.save(out / f"{name}.npy", arr)
forms = [None] * len(vocab)
for s, j in vocab.items():
    forms[j] = s
(out / "formulas.json").write_text(json.dumps(forms))
print("done", n, "rows", len(vocab), "formulas", f"{time.time()-t0:.0f}s", "neutral single-fragment:", int((flags & 1).sum()), flush=True)
