"""EXP028 B1 data: MIST subformula assignment for one shard of prep/train_index.parquet (FRIGID venv).

    assign_shard.py SHARD NSHARDS     -> CASMI_Experiment_028/subform/shard_SSS.npz
Rows are ordered by (formula, identity) so spectra of one molecule are adjacent (subset enumeration cache, prep/subform.py); a shard is the i-th contiguous
block of that order. npz: index (positions in train_index.parquet of the rows that produced peaks), off (int64 offsets), form_vec uint8 [P,18], inten float32 [P],
skipped (positions that produced nothing) and reasons counted in `n_*` scalars.
"""
from __future__ import annotations

import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F401,F403
import subform as S  # noqa: E402

G = {}


def init(ti_path, msg_peaks):
    G["ti"] = pd.read_parquet(ti_path)
    G["mz"] = np.load(A15 / "packed_v1/mz.npy", mmap_mode="r")
    G["it"] = np.load(A15 / "packed_v1/inten.npy", mmap_mode="r")
    G["off"] = np.load(A15 / "packed_v1/off.npy")
    G["msg"] = msg_peaks


def work(positions):
    ti, out = G["ti"], []
    for pos in positions:
        r = ti.iloc[pos]
        if r.src == 0:
            a, b = G["off"][r.pidx], G["off"][r.pidx + 1]
            mz, it = np.asarray(G["mz"][a:b]), np.asarray(G["it"][a:b])
        else:
            mz, it = G["msg"][int(r.row)]
        try:
            o = S.assign(r.formula, mz, it, float(r.precursor_mz), r.adduct)
        except Exception:
            o = None
        out.append((int(pos), o))
    return out


def main():
    import os
    shard = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ["SLURM_ARRAY_TASK_ID"])
    nshards = int(sys.argv[2]) if len(sys.argv) > 2 else 32
    ti = pd.read_parquet(PREP / "train_index.parquet")
    order = ti.assign(pos=np.arange(len(ti))).sort_values(["formula", "identity"], kind="mergesort").pos.to_numpy()
    blocks = np.array_split(order, nshards)
    mine = blocks[shard]
    msg_peaks = {}
    need = ti.iloc[mine]
    need = need[need.src == 1]
    if len(need):
        m = pd.read_csv(MSG_TSV, sep="\t", usecols=["mzs", "intensities"])
        for r in need.row.unique():
            msg_peaks[int(r)] = (np.array([float(x) for x in m.mzs.iat[r].split(",")]), np.array([float(x) for x in m.intensities.iat[r].split(",")]))
        del m
    t0 = time.time()
    chunks = [mine[i:i + 500] for i in range(0, len(mine), 500)]
    index, offs, fv, inten = [], [0], [], []
    skipped = []
    with Pool(WORKERS, initializer=init, initargs=(PREP / "train_index.parquet", msg_peaks)) as pool:
        for res in pool.imap(work, chunks):
            for pos, o in res:
                if o is None:
                    skipped.append(pos)
                    continue
                index.append(pos)
                fv.append(o["form_vec"])
                inten.append(o["inten"])
                offs.append(offs[-1] + len(o["inten"]))
    out = D28 / "subform"
    out.mkdir(exist_ok=True)
    np.savez(out / f"shard_{shard:03d}.npz", index=np.array(index, dtype=np.int64), off=np.array(offs, dtype=np.int64),
             form_vec=np.concatenate(fv) if fv else np.zeros((0, 18), np.uint8), inten=np.concatenate(inten) if inten else np.zeros(0, np.float32),
             skipped=np.array(skipped, dtype=np.int64))
    print(f"shard {shard}/{nshards}: rows {len(mine)} assigned {len(index)} skipped {len(skipped)} peaks {offs[-1]} secs {time.time() - t0:.0f}", flush=True)


if __name__ == "__main__":
    main()
