"""EXP031 GEN67: identities of the public generated natural-product-like structures (Tay et al., Sci Data 10, 296 (2023), doi 10.1038/s41597-023-02207-x;
figshare 10.6084/m9.figshare.22324876.v1, `100million_sampled_smiles.smi`, CC0: the 100 million SMILES sampled from a recurrent network trained on 80 % of
COCONUT as of January 2022; the paper's 67,064,204-row database is this file after validity, uniqueness and ChEMBL-pipeline filters).

The file is untrusted text: every line is only handed to RDKit's SMILES parser. Identity = the library's own (build_vt_own.raw_key): InChIKey block 1 of the
SMILES as written, no tautomer canonicalisation. CPU, at most 8 workers per job.

    gen67_keys.py shard --smi FILE --shard I --of N --out DIR      keys of the I-th byte range (whole lines) -> DIR/keys_IIIofNNN.npy (S14, unique) + .json
    gen67_keys.py merge --of N --out DIR                           -> DIR/gen67_keys.npy (S14, sorted, unique) + gen67_keys.json
"""
from __future__ import annotations

import argparse
import json
import os
import time
from multiprocessing import Pool
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np


def _init():
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    globals()["Chem"] = Chem


def _keys(lines):
    out, bad = [], 0
    for s in lines:
        try:
            mol = Chem.MolFromSmiles(s)                                        # noqa: F821
            ik = Chem.MolToInchiKey(mol) if mol is not None else None          # noqa: F821
        except Exception:
            ik = None
        if ik and len(ik) >= 14:
            out.append(ik[:14])
        else:
            bad += 1
    return np.array(sorted(set(out)), dtype="S14"), len(lines), bad


def _chunks(path, lo, hi, n=4000, block=1 << 24):
    """Whole lines whose first byte lies in [lo, hi), in lists of n SMILES (the first whitespace-separated field of a line)."""
    with open(path, "rb") as f:
        if lo:
            f.seek(lo - 1)
            if f.read(1) != b"\n":
                f.readline()                                                   # the line that started before lo belongs to the previous range
        buf, pos, cur = b"", f.tell(), []
        while pos < hi:
            data = f.read(block)
            if not data:
                break
            buf += data
            start = 0
            while True:
                j = buf.find(b"\n", start)
                if j < 0 or pos >= hi:
                    break
                line = buf[start:j]
                pos += j - start + 1
                start = j + 1
                t = line.split()
                if t and len(t[0]) <= 400:
                    cur.append(t[0].decode("ascii", "replace"))
                    if len(cur) == n:
                        yield cur
                        cur = []
            buf = buf[start:]
        if buf and pos < hi:                                                   # a last line without a newline
            t = buf.split()
            if t and len(t[0]) <= 400:
                cur.append(t[0].decode("ascii", "replace"))
        if cur:
            yield cur


def shard(a):
    t0 = time.time()
    size = os.path.getsize(a.smi)
    lo, hi = size * a.shard // a.of, size * (a.shard + 1) // a.of
    parts, lines, bad = [], 0, 0
    with Pool(min(8, a.workers), initializer=_init) as pool:
        for k, n, b in pool.imap_unordered(_keys, _chunks(a.smi, lo, hi), chunksize=4):
            parts.append(k); lines += n; bad += b
            if len(parts) >= 400:                                              # keep the list short: fold what is there
                parts = [np.unique(np.concatenate(parts))]
    keys = np.unique(np.concatenate(parts)) if parts else np.zeros(0, "S14")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tag = f"{a.shard:03d}of{a.of:03d}"
    np.save(out / f"keys_{tag}.npy", keys)
    rec = {"shard": a.shard, "of": a.of, "bytes": [lo, hi], "lines": lines, "invalid": bad, "unique_keys": int(len(keys)), "seconds": round(time.time() - t0, 1)}
    (out / f"keys_{tag}.json").write_text(json.dumps(rec) + "\n")
    print(json.dumps(rec), flush=True)


def merge(a):
    out = Path(a.out)
    recs = [json.loads((out / f"keys_{i:03d}of{a.of:03d}.json").read_text()) for i in range(a.of)]
    keys = np.unique(np.concatenate([np.load(out / f"keys_{i:03d}of{a.of:03d}.npy") for i in range(a.of)]))
    np.save(out / "gen67_keys.npy", keys)
    rec = {"lines": sum(r["lines"] for r in recs), "invalid": sum(r["invalid"] for r in recs), "unique_keys": int(len(keys)),
           "identity": "InChIKey block 1 of the SMILES as written (no tautomer canonicalisation)", "source": "10.6084/m9.figshare.22324876.v1 (CC0)",
           "shards": a.of}
    (out / "gen67_keys.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["shard", "merge"])
    ap.add_argument("--smi")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    (shard if a.cmd == "shard" else merge)(a)


if __name__ == "__main__":
    main()
