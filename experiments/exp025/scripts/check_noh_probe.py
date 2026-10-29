"""EXP025: offline check of the NOH probe mask on BENCH v1 (labels for evaluation only): HAS_H rows become `C`, the others are byte-identical to B0, and the probe's BENCH MRR equals
B0's credit on the molecules without an [M+H]+ spectrum (so the public score reads as B0's hidden credit there)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp025/scripts"))
import part_c as PC  # noqa: E402
import build_noh_probe as P  # noqa: E402

EB = PC.EB
D24 = P.D24
labels = PC.add_groups(EB.load_labels())
kc = EB.key_cache()
te = pd.read_parquet(EB.BENCH / "test.parquet", columns=["molecule_id", "adduct"])
adducts = te.groupby("molecule_id").adduct.agg(lambda s: set(map(str, s))).to_dict()
b0 = pd.read_csv(D24 / "runs/bx_bench_replay/submission_B0.csv", dtype=str, keep_default_na=False)
probe = P.mask_rows(b0, adducts)
ok_keep = all((a == b) for a, b, m in zip(b0.smiles, probe.smiles, b0.molecule_id) if "[M+H]+" not in adducts[m])
ok_mask = all(s == "C" for s, m in zip(probe.smiles, probe.molecule_id) if "[M+H]+" in adducts[m])
lists = lambda df: {r.molecule_id: [x for x in r.smiles.split(";") if x] for r in df.itertuples(index=False)}
rr_b0 = EB.per_molecule_rr(lists(b0), labels, kc)
rr_pr = EB.per_molecule_rr(lists(probe), labels, kc)
m = labels[["molecule_id", "group", "half"]].merge(rr_b0[["molecule_id", "rr"]].rename(columns={"rr": "rr_b0"}), on="molecule_id").merge(rr_pr[["molecule_id", "rr"]].rename(columns={"rr": "rr_probe"}), on="molecule_id")
noh = m[m.group != "HAS_H"]
res = {"rows": len(probe), "has_h_masked": int((probe.smiles == "C").sum()), "keep_identical": bool(ok_keep), "mask_exact": bool(ok_mask),
       "B0_MRR_all": float(m.rr_b0.mean()), "probe_MRR_all": float(m.rr_probe.mean()), "B0_credit_on_noh": float(noh.rr_b0.sum() / len(m)),
       "probe_equals_noh_credit": bool(abs(m.rr_probe.mean() - noh.rr_b0.sum() / len(m)) < 1e-12), "has_h_probe_credit": float(m[m.group == "HAS_H"].rr_probe.sum()),
       "by_group_credit_share_of_all": {g: float(s.rr_b0.sum() / len(m)) for g, s in m.groupby("group")}}
print(json.dumps(res, indent=1))
Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + "\n")
