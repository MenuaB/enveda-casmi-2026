"""EXP024: B0 / B1 / B2 on the SHADOW-400 slice (hidden-like adduct mix, 303 of 400 molecules without [M+H]+) from the 29 GB rehearsal runs: a secondary, labelled sanity check
(SHADOW v1 is EXP018's instrument; BENCH v1 is the selection instrument). Same contrasts and groups as part_c.py. Usage: shadow_compare.py OUT_DIR"""
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import part_c as PC  # noqa: E402

EV = PC.EV
S = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018/shadow_v1")
R = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024/runs")
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
lab = EV.load_labels()
ids = set(pd.read_csv(R / "b0_shadow400/submission.csv").molecule_id)
lab = lab[lab.molecule_id.isin(ids)].copy()
test = pd.read_parquet(S / "test.parquet", columns=["molecule_id", "adduct"])
adducts = test.groupby("molecule_id").adduct.apply(lambda x: "|".join(sorted(set(x)))).rename("adducts")
lab = lab.merge(adducts, on="molecule_id", how="left")
lab["stratum"] = lab.stratum_truth
lab = PC.add_groups(lab)
kc = EV.KeyCache()
rr = {}
for a, run in (("B0", "b0_shadow400"), ("B1", "b1_shadow400"), ("B2", "b2_shadow400")):
    sub = pd.read_csv(R / run / "submission.csv", dtype=str, keep_default_na=False)
    rr[a] = EV.per_molecule_rr({r.molecule_id: [s for s in r.smiles.split(";") if s] for r in sub.itertuples(index=False)}, lab, kc)
print({a: round(float(v.rr.mean()), 4) for a, v in rr.items()}, "n", len(lab), lab.group.value_counts().to_dict())
for base, cand in (("B0", "B1"), ("B0", "B2"), ("B1", "B2")):
    t = PC.contrast_tables(rr[base], rr[cand], lab, 5000)
    t.to_csv(out / f"shadow_{cand}_minus_{base}.csv", index=False)
    s = t[(t.population == "ALL") & t.axis.isin(["all", "stratum", "group"])]
    print(f"\n{cand}-{base} (ALL)\n", s[["axis", "level", "n", "mrr_a", "mrr_b", "diff", "lo_mol", "hi_mol", "changed"]].round(4).to_string(index=False))
