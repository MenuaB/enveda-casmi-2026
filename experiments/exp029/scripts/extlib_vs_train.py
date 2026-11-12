"""EXP029 Part B (addendum, report only): which extlib rows are also spectra of the competition's train.parquet, and from which `ingest_lib`.

    extlib_vs_train.py [--out manifests/extlib_vs_train.json]

For every extlib row, the train.parquet rows with the same inchikey14 and |precursor difference| <= .02 Da are compared (cosine of sqrt intensities over the 30 most intense peaks,
nearest-peak pairing within .02 Da, as extlib_upstream.py). A row is "in train" when the best cosine is >= .95 with >= 3 matched peaks; the matching row's ingest_lib is counted.
The reading is reported together with extlib_upstream.json's attribution (GNPS / MassBank / MoNA / unattributed). It decides nothing (Rule B1 is applied in DECISIONS 3).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from extlib_upstream import EXT, top_peaks, cosine, mode_of, COS, KMIN, PTOL

REPO = Path(__file__).resolve().parents[3]
TRAIN = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REPO / "experiments/exp029/manifests/extlib_vs_train.json")
    a = ap.parse_args()
    meta = pd.read_parquet(EXT / "ext_meta.parquet", columns=["inchikey14", "precursor_mz", "ionization_mode", "instrument_type"])
    mz_all = np.load(EXT / "ext_mz.npy", mmap_mode="r")
    in_all = np.load(EXT / "ext_in.npy", mmap_mode="r")
    keys = pa.array(sorted(set(meta.inchikey14.astype(str))))
    t = pq.read_table(TRAIN, columns=["inchikey14", "precursor_mz", "ionization_mode", "ms2_mzs", "ms2_normalized_intensities", "ingest_lib"],
                      filters=pc.is_in(pc.field("inchikey14"), value_set=keys))
    tr = t.to_pandas()
    print("train rows sharing an extlib inchikey14", len(tr), flush=True)
    groups: dict = {}
    for r in tr.itertuples(index=False):
        mz, w = top_peaks(r.ms2_mzs, r.ms2_normalized_intensities)
        if len(mz) >= 3:
            groups.setdefault(str(r.inchikey14), []).append((float(r.precursor_mz), mode_of(r.ionization_mode), mz, w, str(r.ingest_lib)))
    del tr, t
    upstream = json.loads((REPO / "experiments/exp029/manifests/extlib_upstream.json").read_text())
    lib = Counter()
    by_instr = Counter()
    n_in = 0
    best = []
    for i, r in enumerate(meta.itertuples(index=False)):
        qm, qw = top_peaks(mz_all[i], in_all[i])
        q_mode, q_prec = mode_of(r.ionization_mode), float(r.precursor_mz)
        b = (0.0, None)
        for prec, mode, mz, w, il in groups.get(str(r.inchikey14), []):
            if abs(prec - q_prec) > PTOL or (q_mode and mode and q_mode != mode):
                continue
            c, k = cosine(qm, qw, mz, w)
            if k >= KMIN and c > b[0]:
                b = (c, il)
        best.append(b[0])
        if b[0] >= COS:
            n_in += 1
            lib[b[1]] += 1
            by_instr[str(r.instrument_type)] += 1
        if i % 20000 == 0:
            print("rows", i, "in train so far", n_in, flush=True)
    bb = np.array(best)
    out = {"rows": len(meta), "train_rows_sharing_key": int(sum(len(v) for v in groups.values())), "extlib_keys_in_train": len(groups),
           "rows_in_train": n_in, "share_in_train": round(n_in / len(meta), 4), "ingest_lib_of_match": dict(lib.most_common()),
           "instrument_of_rows_in_train": dict(by_instr.most_common(15)), "best_cosine_quantiles": {q: float(np.quantile(bb, q)) for q in (0.1, 0.25, 0.5, 0.75, 0.9)},
           "upstream_attribution_for_reference": upstream["upstream_family"], "params": {"cosine_min": COS, "matched_min": KMIN, "precursor_tol_da": PTOL}}
    a.out.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
