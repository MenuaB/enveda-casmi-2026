"""EXP025 Part C mechanism (diagnosis, labels used for counting): for a NOH candidate, every molecule whose final list changed vs B0 - truth rank before / after, the truth's rank in the
NOH list itself, whether the truth was already in B0's list, and the change in the rest of the list. Half C rows are labelled as such and were already read for acceptance (ledger).

    noh_mechanism.py REPLAY_DIR LABEL LISTS.json OUT.csv
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import part_c as PC  # noqa: E402

EB = PC.EB
replay, label, lists_path, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
labels = PC.add_groups(EB.load_labels())
kc = EB.key_cache()
noh = json.loads(lists_path.read_text())
rd = lambda name: {r.molecule_id: [s for s in r.smiles.split(";") if s] for r in pd.read_csv(replay / f"submission_{name}.csv", dtype=str, keep_default_na=False).itertuples(index=False)}
b0, fx = rd("B0"), rd(label)
rows = []
for r in labels.itertuples(index=False):
    m = r.molecule_id
    if b0[m] == fx[m]:
        continue
    kb = [kc[s] for s in b0[m]]
    kf = [kc[s] for s in fx[m]]
    kn = [kc[s] for s in noh.get(m, [])]
    t = r.truth_key
    rb = kb.index(t) + 1 if t in kb else 0
    rf = kf.index(t) + 1 if t in kf else 0
    rn = kn.index(t) + 1 if t in kn else 0
    new_entries = [k for k in kf if k not in kb]
    rows.append(dict(molecule_id=m, half=r.half, group=r.group, stratum=r.stratum, adducts=r.adducts, rank_b0=rb, rank_fix=rf, rank_in_noh_list=rn, truth_new_in_list=bool(rb == 0 and rf > 0),
                     truth_demoted=bool(rb > 0 and rf > rb) or bool(rb > 0 and rf == 0), n_new_entries=len(new_entries), rr_b0=(1 / rb if rb else 0.0), rr_fix=(1 / rf if rf else 0.0)))
df = pd.DataFrame(rows)
df.to_csv(out, index=False)
pd.set_option("display.width", 220)
print(df.groupby(["half", "group"]).agg(n=("molecule_id", "count"), gained_truth=("truth_new_in_list", "sum"), demoted=("truth_demoted", "sum"), d_rr=("rr_fix", "sum"), rr_b0=("rr_b0", "sum")).to_string())
print("truth entered the list (rank_b0 == 0 -> rank_fix > 0):", int(df.truth_new_in_list.sum()), "of", len(df), "| median NOH rank of those:", df[df.truth_new_in_list].rank_in_noh_list.median(),
      "| median final rank:", df[df.truth_new_in_list].rank_fix.median())
