"""EXP019 A1 (diagnostic 2): are the near-duplicate train spectra of visible-test / BENCH spectra byte-identical, and under how many labels?"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_bench as BB  # noqa: E402
from casmi_harness import packed as PK  # noqa: E402

spec = importlib.util.spec_from_file_location("bss", REPO / "experiments/exp015/scripts/build_spectra_store.py")
bss = importlib.util.module_from_spec(spec)
sys.modules["bss"] = bss
spec.loader.exec_module(bss)


def main():
    P = PK.Packed(str(BB.D19 / "packed_v2"))
    meta = P.meta
    tr = meta[meta.source.str.startswith("train/")]
    by_hash = tr.groupby("peak_hash").official_key.agg(lambda s: len(set(s.dropna())))
    n_rows = tr.groupby("peak_hash").size()
    out = {}
    for name, path in (("visible_test", BB.B18.D14_COMP / "test.parquet"), ("bench", BB.D19 / "bench_v1/test.parquet")):
        t = pd.read_parquet(path)
        hs = [bss.phash(np.sort(np.asarray(r.ms2_mzs, dtype=np.float64)), float(r.precursor_mz)) for r in t.itertuples(index=False)]
        hit = [h in by_hash.index for h in hs]
        keys_per_hit = [int(by_hash[h]) for h, ok in zip(hs, hit) if ok]
        out[name] = {"spectra": len(t), "peak_hash_in_train": int(sum(hit)), "share": round(float(np.mean(hit)), 4),
                     "labels_per_matching_hash": {"median": float(np.median(keys_per_hit)) if keys_per_hit else None,
                                                  "share_with_>=2_labels": round(float(np.mean([k >= 2 for k in keys_per_hit])), 4) if keys_per_hit else None}}
    # how often does train itself hold one spectrum (peak_hash) under several labels?
    multi = by_hash[by_hash >= 2]
    out["train"] = {"unique_peak_hashes": int(len(by_hash)), "hashes_with_>=2_official_keys": int(len(multi)),
                    "rows_in_such_hashes": int(n_rows.reindex(multi.index).sum()), "rows_total": int(len(tr))}
    out["train_by_source_multi_label_rows"] = {s: int(g.peak_hash.isin(multi.index).sum()) for s, g in tr.groupby("source")}
    p = REPO / "experiments/exp019/manifests/realism_probe2.json"
    p.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
