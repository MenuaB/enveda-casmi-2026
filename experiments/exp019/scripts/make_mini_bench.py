"""EXP019: a 48-molecule slice of BENCH for the notebook integration run (no labels read: stratum counts and a hash order)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
OUT = D19 / "bench_mini"
TAKE = {"PUBCHEM": 24, "POOL": 8, "LIB": 8, "ABSENT": 8}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    st = pd.read_parquet(D19 / "bench_v1/strata.parquet")
    test = pd.read_parquet(D19 / "bench_v1/test.parquet")
    keep = []
    for s, n in TAKE.items():
        g = st[(st.stratum == s)].copy()
        g["h"] = g.molecule_id.map(lambda m: hashlib.sha256(f"mini:{m}".encode()).hexdigest())
        if s == "PUBCHEM":  # mostly molecules the forward models cover ([M+H]+ present) so the U2 stage has work
            g = g[g.adduct_group != "waterloss_only"]
        keep += list(g.sort_values("h").molecule_id.head(n))
    t = test[test.molecule_id.isin(keep)].reset_index(drop=True)
    t.to_parquet(OUT / "test.parquet", index=False)
    sample = pd.read_csv(D19 / "bench_v1/sample_submission.csv")
    sample[sample.molecule_id.isin(keep)].to_csv(OUT / "sample_submission.csv", index=False)
    print(json.dumps({"molecules": len(keep), "spectra": len(t)}))


if __name__ == "__main__":
    main()
