"""EXP024 Part C: the molecules whose reciprocal rank differs between arms (B0, B1, B2, variants) on BENCH, with stratum, adduct group, adducts and Mirror-seen flag.
    changed_rows.py RUN_DIR OUT_CSV"""
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import part_c as PC  # noqa: E402

EB = PC.EB
run, out = Path(sys.argv[1]), Path(sys.argv[2])
labels = PC.add_groups(EB.load_labels())
kc = EB.key_cache()
frames = {}
for lab in ("B0", "B1", "B2", "B1W05", "B1W20"):
    sub = pd.read_csv(run / f"submission_{lab}.csv", dtype=str, keep_default_na=False)
    rr = EB.per_molecule_rr({r.molecule_id: [s for s in r.smiles.split(";") if s] for r in sub.itertuples(index=False)}, labels, kc)
    frames[lab] = rr.set_index("molecule_id")["rank"]
df = labels.set_index("molecule_id")[["stratum", "group", "adducts", "mirror_seen", "half", "polarity_stratum"]].copy()
for lab, rk in frames.items():
    df[f"rank_{lab}"] = rk
cols = [c for c in df.columns if c.startswith("rank_")]
changed = df[df[cols].fillna(-1).nunique(axis=1) > 1]
changed.to_csv(out)
pd.set_option("display.width", 250)
print(len(changed))
print(changed.drop(columns=["half"]).to_string())
