"""EXP024: a 400-molecule slice of SHADOW v1 (hidden-like adduct mix: 77% of molecules without [M+H]+) for the 29 GB memory / time rehearsal of B1 / B2.
The slice is the 400 molecule ids with the smallest sha256("exp024:" + id); no labels are read or linked."""
import hashlib
import sys
from pathlib import Path

import pandas as pd

SH = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018/shadow_v1")
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
test = pd.read_parquet(SH / "test.parquet")
sample = pd.read_csv(SH / "sample_submission.csv")
ids = sorted(sample.molecule_id, key=lambda m: hashlib.sha256(f"exp024:{m}".encode()).hexdigest())[:400]
keep = set(ids)
test[test.molecule_id.isin(keep)].reset_index(drop=True).to_parquet(out / "test.parquet", index=False)
sample[sample.molecule_id.isin(keep)].to_csv(out / "sample_submission.csv", index=False)
t = pd.read_parquet(out / "test.parquet", columns=["molecule_id", "adduct"])
has_h = t.groupby("molecule_id").adduct.apply(lambda s: "[M+H]+" in set(s))
print({"molecules": len(keep), "spectra": len(t), "with_[M+H]+": int(has_h.sum()), "without": int((~has_h).sum())})
