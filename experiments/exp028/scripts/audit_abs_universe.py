"""EXP028 audit correction (DECISIONS 49): are the G-ABS truths members of the universe index, and through which source?

    python3 experiments/exp028/scripts/audit_abs_universe.py -> experiments/exp028/manifests/abs_universe_membership.json

Reads only: the EXP020 universe index (key / flags / flags2 / ncid / pmid), EXP023's sorted copy of its keys (what
gen/novelty_report.py tests against), the EXP027 cat2abs strata (ABS = 59 identities over 97 molecules, CAT2 = 112) and
the EXP028 G-ABS labels. No model, no spectrum, no hidden data. CPU, about 2-4 min (one scan of the 94.5M-key array per set).
"""
import json, math, time
from pathlib import Path
import numpy as np
import pandas as pd

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
OUT = Path(__file__).resolve().parents[1] / "manifests" / "abs_universe_membership.json"
FLAG = {"NEUTRAL": 1, "SPECTRA": 2, "COCONUT": 4, "PUBCHEM": 8, "NP": 16}  # exp020/formula_lib.py
t0 = time.time()

strata = pd.read_parquet(D / "CASMI_Experiment_027/proxy/cat2abs/strata.parquet")
abs_rows = strata[strata["set"] == "ABS"]
cat2_rows = strata[strata["set"] == "CAT2"]
g_abs = pd.read_parquet(D / "CASMI_Experiment_028/evalsets/g_abs/labels.parquet")
abs_keys = sorted(set(abs_rows["truth_key"]))
cat2_keys = sorted(set(cat2_rows["truth_key"]))
assert set(g_abs["truth_key"]) == set(abs_keys), "G-ABS labels and the ABS stratum must carry the same identities"
rng = np.random.default_rng(28)
fake_keys = ["".join(rng.choice(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"), 14)) for _ in range(20)]

ks = np.load(D / "CASMI_Experiment_023/assets/keys_sorted.npy", mmap_mode="r")
def in_sorted(keys):
    arr = np.array(keys, dtype="S14")
    pos = np.searchsorted(ks, arr)
    pos = np.minimum(pos, len(ks) - 1)
    return [bool(ks[p] == k) for p, k in zip(pos, arr)]
abs_in = in_sorted(abs_keys); cat2_in = in_sorted(cat2_keys); fake_in = in_sorted(fake_keys)

key = np.load(D / "CASMI_Experiment_020/universe_idx/key.npy", mmap_mode="r")
flags = np.load(D / "CASMI_Experiment_020/universe_idx/flags.npy", mmap_mode="r")
flags2 = np.load(D / "CASMI_Experiment_020/universe_idx/flags2.npy", mmap_mode="r")
ncid = np.load(D / "CASMI_Experiment_020/universe_idx/ncid.npy", mmap_mode="r")
pmid = np.load(D / "CASMI_Experiment_020/universe_idx/pmid.npy", mmap_mode="r")
assert len(key) == len(ks) == len(flags)
per_key = {}
for k in abs_keys:
    idx = np.flatnonzero(key == np.bytes_(k))
    per_key[k] = {"n_rows": int(len(idx)),
                  "flags": [int(flags[i]) for i in idx], "flags2": [int(flags2[i]) for i in idx],
                  "ncid": [int(ncid[i]) for i in idx], "pmid": [int(pmid[i]) for i in idx]}
f = np.asarray(flags)
cat_any = (f & (FLAG["COCONUT"] | FLAG["PUBCHEM"] | FLAG["NP"])) != 0
counts = {"universe_rows": int(len(f)),
          "has_spectra": int(((f & FLAG["SPECTRA"]) != 0).sum()),
          "in_coconut": int(((f & FLAG["COCONUT"]) != 0).sum()),
          "in_pubchem": int(((f & FLAG["PUBCHEM"]) != 0).sum()),
          "np_lotus_or_npatlas": int(((f & FLAG["NP"]) != 0).sum()),
          "spectra_only_no_catalogue": int((((f & FLAG["SPECTRA"]) != 0) & ~cat_any).sum())}
abs_flag_sets = sorted({tuple(v["flags"]) for v in per_key.values()})
abs_no_catalogue = sum(1 for v in per_key.values() if v["n_rows"] >= 1 and all((x & (FLAG["COCONUT"] | FLAG["PUBCHEM"] | FLAG["NP"])) == 0 for x in v["flags"]))
abs_spectra = sum(1 for v in per_key.values() if v["n_rows"] >= 1 and all((x & FLAG["SPECTRA"]) != 0 for x in v["flags"]))

# expected probe reading at the G1 bar (PLAN numbers): reach 3/59, <= 45 absent public molecules, 59 % stage coverage, mean RR .7 on hits, ~130 public molecules
reach = 3 / 59; n_abs = 45; cov = 0.59; rr = 0.7; n_pub = 130
exp_hits = reach * n_abs * cov
arith = {"reach_at_bar": reach, "absent_public_molecules_assumed_max": n_abs, "t4_coverage": cov, "mean_rr_on_hits": rr,
         "public_molecules": n_pub, "expected_hits": exp_hits, "expected_h_gen": exp_hits * rr / n_pub,
         "poisson_p_zero_hits": math.exp(-exp_hits), "arm_g_bar": 0.015}

out = {"written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "sources": {"universe": "CASMI_Experiment_020/universe_idx/{key,flags,flags2,ncid,pmid}.npy",
                   "sorted_copy_used_by_novelty_report": "CASMI_Experiment_023/assets/keys_sorted.npy",
                   "strata": "CASMI_Experiment_027/proxy/cat2abs/strata.parquet", "g_abs_labels": "CASMI_Experiment_028/evalsets/g_abs/labels.parquet"},
       "flag_bits": FLAG,
       "abs": {"identities": len(abs_keys), "molecules": int(len(abs_rows)),
               "in_sorted_universe": int(sum(abs_in)), "in_unsorted_universe": int(sum(v["n_rows"] >= 1 for v in per_key.values())),
               "with_spectra_flag_only_no_catalogue": abs_no_catalogue, "with_spectra_flag": abs_spectra,
               "distinct_flag_tuples": [list(t) for t in abs_flag_sets],
               "strata_flags_all_false": {c: bool((~abs_rows[c].astype(bool)).all()) for c in ["in_pubchem", "in_coconut_2026", "in_pipeline_pool"]},
               "origin_counts": abs_rows["origin"].value_counts().to_dict(), "adduct_group_counts": abs_rows["adduct_group"].value_counts().to_dict()},
       "cat2": {"identities": len(cat2_keys), "in_sorted_universe": int(sum(cat2_in))},
       "fake_keys": {"n": len(fake_keys), "in_sorted_universe": int(sum(fake_in))},
       "universe_counts": counts, "per_abs_key": per_key, "expected_probe_reading_at_g1_bar": arith,
       "seconds": round(time.time() - t0, 1)}
OUT.write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != "per_abs_key"}, indent=1))
