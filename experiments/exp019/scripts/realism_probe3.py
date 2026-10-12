"""EXP019 A1 (diagnostic 3): which train sources hold the (byte-identical) twins of the visible-test spectra, and how many distinct train structures do
the visible test's molecules map to? Counts only; no label is used as a prediction and nothing here feeds a pipeline."""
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
    tr = meta[meta.source.str.startswith("train/")][["peak_hash", "source", "official_key", "adduct", "polarity"]]
    first = tr.drop_duplicates("peak_hash").set_index("peak_hash")
    t = pd.read_parquet(BB.B18.D14_COMP / "test.parquet")
    hs = [bss.phash(np.sort(np.asarray(r.ms2_mzs, dtype=np.float64)), float(r.precursor_mz)) for r in t.itertuples(index=False)]
    m = first.reindex(hs)
    t = t.assign(train_source=m.source.to_numpy(), train_key=m.official_key.to_numpy(), train_adduct=m.adduct.to_numpy())
    per_mol = t.groupby("molecule_id").train_key.agg(lambda s: len(set(s.dropna())))
    out = {"spectra": int(len(t)), "matched": int(t.train_source.notna().sum()),
           "train_source_of_twin": t.train_source.value_counts().to_dict(),
           "adduct_equals_train_adduct": float((t.adduct == t.train_adduct).mean()),
           "molecules": int(t.molecule_id.nunique()),
           "distinct_train_structures_per_molecule": {"1": int((per_mol == 1).sum()), "2": int((per_mol == 2).sum()), ">=3": int((per_mol >= 3).sum()), "0": int((per_mol == 0).sum())},
           "visible_test_molecules_with_all_spectra_twinned": int((t.groupby("molecule_id").train_source.apply(lambda s: s.notna().all())).sum()),
           "train_structures_hit": int(t.train_key.nunique()),
           "instrument_types": t.instrument_type.value_counts().to_dict()}
    p = REPO / "experiments/exp019/manifests/realism_probe3.json"
    p.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
