"""EXP025 Part C (variant FPR): the FPNet f.z of every EXP020 candidate of a no-[M+H]+ molecule under the spectra RELABELLED as [M+H]+ / [M-H]- with the precursor shifted by the adduct mass
difference (the `shift` arm of noh_fpnet_remap.py), saved per molecule as float32 aligned to the rows of cand/mol/<id>.parquet. Label-free.

    noh_fpnet_scores.py OUT_DIR [--procs P] [--limit N]
"""
from __future__ import annotations

import argparse
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import noh_fpnet_remap as R  # noqa: E402

PC = R.PC
EB = PC.EB
OUT: Path


def job(args):
    mid, sub = args
    f = OUT / f"{mid}.npy"
    if f.exists():
        return mid, True
    chem, pc, bits = R._G["chem"], R._G["pc"], R._G["bits"]
    cand = pd.read_parquet(R.D20 / f"cand/mol/{mid}.parquet", columns=["smiles"])
    z = pc.molecule_logits(R._G["bank"], R.spectra_for(sub, "shift"))
    if z is None:
        return mid, False
    z = z.astype(np.float32)
    fz = np.full(len(cand), -np.inf, np.float32)
    chunk, ok = [], []
    for i, s in enumerate(cand.smiles):
        fp = chem.raw_fingerprint(s)
        if fp is not None:
            fz[i] = float(fp[bits].astype(np.float32) @ z)
    np.save(f, fz)
    return mid, True


def main() -> None:
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--procs", type=int, default=16)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    OUT = a.out
    OUT.mkdir(parents=True, exist_ok=True)
    labels = PC.add_groups(EB.load_labels())
    labels = labels[labels.group != "HAS_H"]
    if a.limit:
        labels = labels.head(a.limit)
    te = pd.read_parquet(EB.BENCH / "test.parquet").sort_values(["molecule_id", "spectrum_id"], kind="mergesort")
    groups = {m: g for m, g in te.groupby("molecule_id", sort=True)}
    tasks = [(m, groups[m]) for m in labels.molecule_id]
    t0 = time.time()
    done = 0
    with Pool(a.procs, initializer=R.init) as pool:
        for mid, ok in pool.imap_unordered(job, tasks, chunksize=1):
            done += 1
            if done % 50 == 0:
                print(f"{done}/{len(tasks)} {time.time()-t0:.0f}s", flush=True)
    print("finished", done, flush=True)


if __name__ == "__main__":
    main()
