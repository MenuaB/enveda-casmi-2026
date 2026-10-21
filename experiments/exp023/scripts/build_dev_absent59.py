"""EXP023 Part B: dev set A = BENCH ABSENT (59 molecules, timsTOF, truth in no database). Inputs are the EXP022 observation run on BENCH (R + engines; no truth was visible to it).

Writes DEV/absent59/{test.parquet, dump.pkl, labels.parquet, flags.json}. The dump holds BASE / PC / ENG (engine lists), R (R's final lists) and AN (engine-1 analogues, empty in this run:
EXP022's observation did not capture them; the EXP023 OBS run adds them)."""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402


def main():
    strata = pd.read_parquet(C.D19 / "bench_v1/strata.parquet")
    labels = pd.read_parquet(C.D19 / "bench_v1/labels.parquet")
    mids = sorted(strata[strata.stratum == "ABSENT"].molecule_id)
    out = C.DEV / "absent59"
    out.mkdir(parents=True, exist_ok=True)
    te = pd.read_parquet(C.D19 / "bench_v1/test.parquet")
    te[te.molecule_id.isin(mids)].to_parquet(out / "test.parquet")
    dump = pickle.load(open(C.D22 / "runs/obs_bench/exp017_stage_dump.pkl", "rb"))
    r = pd.read_csv(C.D22 / "runs/obs_bench/submission_R.csv")
    rows = {str(m): [x for x in str(s).split(";") if x] for m, s in zip(r.molecule_id, r.smiles)}
    sub = dict(BASE={m: dump["BASE"][m] for m in mids}, PC={m: dump["PC"][m] for m in mids}, ENG={m: dump["ENG"][m] for m in mids}, FORM={}, R={m: rows[m] for m in mids}, AN={})
    pickle.dump(sub, open(out / "dump.pkl", "wb"))
    labels[labels.molecule_id.isin(mids)].to_parquet(out / "labels.parquet")
    flags = strata[strata.stratum == "ABSENT"][["molecule_id", "half", "mirror_seen", "adduct_group", "adducts", "n_spectra"]]
    flags.to_parquet(out / "flags.parquet")
    print(json.dumps({"molecules": len(mids), "spectra": int(te.molecule_id.isin(mids).sum()), "out": str(out)}))


if __name__ == "__main__":
    main()
