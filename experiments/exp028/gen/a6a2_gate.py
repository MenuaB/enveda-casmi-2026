"""EXP028 A6a repair gate (DECISIONS 24): merge the 24 CPU shards of G-MSG-S and apply the unchanged numeric gate (|top-1 - 16.09 %| <= 3 points).
    a6a2_gate.py -> CASMI_Experiment_028/a6a2/gate.json ; prints PASS / FAIL"""
import json
from pathlib import Path
import pandas as pd
D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
parts = [pd.read_csv(p) for p in sorted((D28 / "a6a2/results").glob("shard_*/detailed_results.csv"))]
det = pd.concat(parts, ignore_index=True)
assert det.spec_name.is_unique, "a spectrum appears in two shards"
smp = pd.read_parquet(D28 / "a6a2/sample.parquet").set_index("name")
det["adduct"] = det.spec_name.map(smp.ionization)
n = len(det); top1 = 100 * det.exact_match_top1.mean(); top10 = 100 * det.exact_match_top10.mean()
out = {"sample_spectra": int(len(smp)), "evaluated_spectra": int(n), "shards": len(parts), "top1_pct": top1, "top10_pct": top10, "frigid_reported_top1_pct": 16.09, "frigid_reported_top10_pct": 18.19, "band_points": 3.0,
       "pass": bool(abs(top1 - 16.09) <= 3.0 and n >= 0.9 * len(smp)),   # 0.9: the benchmark drops molecules with atoms outside C O P N S Cl F H (777 of 803 in the first run) "binomial_se_points": 100 * (top1 / 100 * (1 - top1 / 100) / n) ** 0.5,
       "by_adduct": {a: {"n": int(len(g)), "top1_pct": 100 * g.exact_match_top1.mean(), "top10_pct": 100 * g.exact_match_top10.mean()} for a, g in det.groupby("adduct")},
       "mist_tanimoto_mean": float(det.mist_tanimoto.mean()), "formula_match_success_rate": float((det.total_formula_matched > 0).mean())}
(D28 / "a6a2/gate.json").write_text(json.dumps(out, indent=1))
print("PASS" if out["pass"] else "FAIL", json.dumps(out))
