"""EXP019 A1 (diagnostic): how often does a query spectrum have a near-identical spectrum in train under ANOTHER label?

For every spectrum of the visible test (the host's real data, labels unknown) and of BENCH (by stratum and adduct class): the maximum entropy
similarity to any train spectrum of the same polarity within 0.01 Da of the precursor m/z, and the number of peaks. Compares the decoy rate of BENCH
with the visible test's. Writes experiments/exp019/manifests/realism_probe.json. Labels are not used for the visible test.
"""
from __future__ import annotations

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
from casmi_harness.entropy import entropy_sim, prep  # noqa: E402

D19 = BB.D19
B18 = BB.B18


def main() -> None:
    P = PK.Packed(str(D19 / "packed_v2"))
    meta = P.meta
    idx = np.flatnonzero(meta.source.str.startswith("train/").to_numpy())
    prec = meta.precursor_mz.to_numpy(dtype=float)[idx]
    o = np.argsort(prec)
    idx, prec = idx[o], prec[o]
    pol_all = meta.polarity.to_numpy()[idx]
    keys_all = meta.official_key.to_numpy()[idx]

    def probe(test: pd.DataFrame, key_of: dict | None):
        rows = []
        for r in test.itertuples(index=False):
            mz = np.asarray(r.ms2_mzs, dtype=np.float64)
            q = BB._clean_prep(mz, np.asarray(r.ms2_normalized_intensities, dtype=np.float64))
            lo, hi = np.searchsorted(prec, [r.precursor_mz - 0.01, r.precursor_mz + 0.01])
            pol = 1 if r.ionization_mode == "positive" else -1
            best, best_other = 0.0, 0.0
            n_cmp = 0
            for j in range(lo, hi):
                if pol_all[j] != pol:
                    continue
                m, it = P.peaks(idx[j])
                if not len(m):
                    continue
                n_cmp += 1
                s = entropy_sim(q, prep(m, it))
                best = max(best, s)
                if key_of is None or keys_all[j] != key_of.get(r.molecule_id):
                    best_other = max(best_other, s)
            rows.append((r.molecule_id, r.adduct, int(len(mz)), n_cmp, best_other))
        return pd.DataFrame(rows, columns=["molecule_id", "adduct", "n_peaks", "n_compared", "max_sim_other_label"])

    def summarize(df: pd.DataFrame) -> dict:
        return {"spectra": int(len(df)), "ge_.99": round(float((df.max_sim_other_label >= .99).mean()), 4), "ge_.95": round(float((df.max_sim_other_label >= .95).mean()), 4),
                "ge_.90": round(float((df.max_sim_other_label >= .90).mean()), 4), "median_peaks": float(df.n_peaks.median()),
                "median_train_spectra_compared": float(df.n_compared.median())}

    out = {}
    vis = pd.read_parquet(B18.D14_COMP / "test.parquet")
    v = probe(vis, None)
    out["visible_test"] = {"all": summarize(v), "by_adduct": {a: summarize(g) for a, g in v.groupby("adduct")}}
    bench = pd.read_parquet(D19 / "bench_v1/test.parquet")
    labels = pd.read_parquet(D19 / "bench_v1/labels.parquet")
    strata = pd.read_parquet(D19 / "bench_v1/strata.parquet")
    b = probe(bench, dict(zip(labels.molecule_id, labels.truth_key)))
    b["stratum"] = b.molecule_id.map(dict(zip(strata.molecule_id, strata.stratum)))
    b["adduct_class"] = np.where(b.adduct.isin(["[M-H2O+H]+", "[M-2H2O+H]+", "[M-H2O-H]-"]), "waterloss", "other_host_adduct")
    out["bench"] = {s: {"all": summarize(g), **{c: summarize(gg) for c, gg in g.groupby("adduct_class")}} for s, g in b.groupby("stratum")}
    out["bench_core_adducts_only"] = {s: summarize(g[g.adduct.isin(["[M+H]+", "[M-H]-"])]) for s, g in b.groupby("stratum")}
    p = REPO / "experiments/exp019/manifests/realism_probe.json"
    p.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
