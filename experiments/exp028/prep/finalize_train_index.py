"""EXP028 A3 (DECISIONS 9): peak-level exclusion. Drop every training row whose cleaned, scale-free peak signature equals an evaluation spectrum's.

    finalize_train_index.py   (CPU job, harness venv) -> prep/train_index_final.parquet (+ `shard_pos` = position in train_index.parquet, which the subformula
                                shards use), prep/peak_overlap.parquet, manifests/peak_overlap.json

Why: the file-based check (check_leakage.py T3) found training rows byte-identical in peaks to evaluation spectra under a DIFFERENT structure label (68 G-ABS spectra,
5 G-HOLD, 4 G-MSG on the first run). Identity exclusion cannot see them; the spectrum itself must go. Evaluation spectra = G-ABS, G-NPX, G-MSG, G-HOLD and the full
EXP027 CAT2 / ABS fixture.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F401,F403
from check_leakage import sig, EVAL, SETS  # noqa: E402


def main():
    sigs: dict = {}
    for s in SETS:
        t = pd.read_parquet(EVAL / s / "test.parquet", columns=["molecule_id", "ms2_mzs", "ms2_normalized_intensities"])
        for m, a, b in zip(t.molecule_id, t.ms2_mzs, t.ms2_normalized_intensities):
            sigs.setdefault(sig(a, b), set()).add((s, m))
    t = pd.read_parquet(PROXY27 / "cat2abs/test.parquet", columns=["molecule_id", "ms2_mzs", "ms2_normalized_intensities"])
    for m, a, b in zip(t.molecule_id, t.ms2_mzs, t.ms2_normalized_intensities):
        sigs.setdefault(sig(a, b), set()).add(("cat2abs", m))
    ti = pd.read_parquet(PREP / "train_index.parquet")
    ti["shard_pos"] = np.arange(len(ti))
    mz = np.load(A15 / "packed_v1/mz.npy", mmap_mode="r")
    it = np.load(A15 / "packed_v1/inten.npy", mmap_mode="r")
    off = np.load(A15 / "packed_v1/off.npy")
    msg = None
    hit, info = np.zeros(len(ti), bool), []
    for i, (src, row, p) in enumerate(zip(ti.src.to_numpy(), ti.row.to_numpy(), ti.pidx.to_numpy())):
        if src == 0:
            a, b = off[p], off[p + 1]
            s = sig(mz[a:b], it[a:b])
        else:
            if msg is None:
                msg = pd.read_csv(MSG_TSV, sep="\t", usecols=["mzs", "intensities"])
            s = sig([float(x) for x in msg.mzs.iat[row].split(",")], [float(x) for x in msg.intensities.iat[row].split(",")])
        if s in sigs:
            hit[i] = True
            for (es, em) in sigs[s]:
                info.append((i, es, em, s[0]))
    ov = pd.DataFrame(info, columns=["shard_pos", "eval_set", "eval_molecule", "n_peaks"])
    ov = ov.merge(ti[["shard_pos", "src", "row", "key", "formula", "adduct", "instrument_class"]], on="shard_pos")
    ov.to_parquet(PREP / "peak_overlap.parquet", index=False)
    final = ti[~hit].reset_index(drop=True)
    final.to_parquet(PREP / "train_index_final.parquet", index=False)
    man = {"train_index_rows_before": int(len(ti)), "rows_dropped_peak_equal": int(hit.sum()), "train_index_final_rows": int(len(final)),
           "evaluation_spectra_signatures": len(sigs),
           "dropped_by_eval_set": ov.groupby("eval_set").shard_pos.nunique().to_dict(),
           "eval_molecules_affected_by_set": ov.groupby("eval_set").eval_molecule.nunique().to_dict(),
           "dropped_by_train_src": ov.drop_duplicates("shard_pos").src.value_counts().to_dict(),
           "dropped_by_instrument": ov.drop_duplicates("shard_pos").instrument_class.value_counts().to_dict(),
           "dropped_train_identities": int(ov.key.nunique()), "n_peaks_median": float(ov.n_peaks.median()),
           "train_index_final_sha256": sha256(PREP / "train_index_final.parquet")}
    write_json(MAN / "peak_overlap.json", man)
    print(man)


if __name__ == "__main__":
    main()
