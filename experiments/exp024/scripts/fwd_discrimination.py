"""EXP024 Part C (mechanism): how well does each forward score separate the truth from its same-formula isomers on the molecules GLACIER is blind on?

Independent of the final fusion: for every BENCH molecule with Mirror scores in the BX stage dump whose truth is among the scored candidates, rank the truth
inside its same-formula candidate group (>= 2 members) by each source alone:
    mirror  the EXP016 Mirror on the native spectra (B1 / B2)
    proxy   the N1 GLACIER [M+H]+ proxy scores (B0's source; N1 molecules only)
    ice     ICEBERG (where it has scores)
Ties get the average rank; a source that does not score the truth contributes nothing for that molecule. Paired contrasts (mirror vs proxy, on the molecules both score)
carry a molecule-level bootstrap CI. Per adduct group (part_c.GROUPS) and population (ALL / CLEAN).

    fwd_discrimination.py RUN_DIR OUT_DIR [DUMP_DIR]
"""

from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import part_c as PC  # noqa: E402
from rdkit import Chem  # noqa: E402
from rdkit.Chem.rdMolDescriptors import CalcMolFormula  # noqa: E402

EV, EB = PC.EV, PC.EB


def formula(s: str):
    try:
        return CalcMolFormula(Chem.MolFromSmiles(s))
    except Exception:
        return None


def rank_in_group(scores: dict, group: list, truth_smi: str):
    """Average-rank reciprocal of the truth among `group` by `scores` (higher is better); None if the truth or fewer than 2 members are scored."""
    vals = {s: scores.get(s) for s in group}
    ok = {s: v for s, v in vals.items() if v is not None and np.isfinite(v)}
    if truth_smi not in ok or len(ok) < 2:
        return None
    t = ok[truth_smi]
    better = sum(v > t for v in ok.values())
    ties = sum(v == t for v in ok.values()) - 1
    rank = better + 1 + ties / 2.0
    return 1.0 / rank, int(better == 0 and ties == 0), len(ok)


def main() -> None:
    run_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    dump_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else run_dir          # optional: the run dir holding the stage dump (when RUN_DIR is a replay output)
    dump = pickle.load(open(dump_dir / "exp024_stage_dump.pkl", "rb"))
    if (dump_dir / "mirror_scores.pkl").exists():
        dump.update(pickle.load(open(dump_dir / "mirror_scores.pkl", "rb")))
    mirror, gl, ice = dump["MIRROR_SCORES"], dump["GL_SCORES"], dump["ICE_SCORES"]
    n1 = set(dump["N1_GL_MIDS"])
    labels = PC.add_groups(EB.load_labels())
    kc = EB.key_cache()
    allsmi = sorted({s for m in mirror.values() for s in m})
    kc.fill(allsmi)
    rows = []
    for r in labels.itertuples(index=False):
        mid = r.molecule_id
        if mid not in mirror:
            continue
        cand = list(mirror[mid])
        keys = [kc[s] for s in cand]
        if r.truth_key not in keys:
            rows.append(dict(molecule_id=mid, group=r.group, clean=r.population_clean, stratum=r.stratum, truth_scored=False))
            continue
        t = cand[keys.index(r.truth_key)]
        ft = formula(t)
        members = [s for s in cand if formula(s) == ft]
        row = dict(molecule_id=mid, group=r.group, clean=r.population_clean, stratum=r.stratum, truth_scored=True, group_size=len(members), in_n1=mid in n1)
        for name, sc in (("mirror", mirror.get(mid) or {}), ("proxy", (gl.get(mid) or {}) if mid in n1 else {}), ("ice", ice.get(mid) or {})):
            res = rank_in_group(sc, members, t)
            row[f"rr_{name}"], row[f"top1_{name}"] = (res[0], res[1]) if res else (np.nan, np.nan)
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "fwd_discrimination_rows.csv", index=False)
    summary = {"molecules_with_mirror": int(len(df)), "truth_scored": int(df.truth_scored.sum())}
    tab = []
    for pop, mask in (("ALL", np.ones(len(df), bool)), ("CLEAN", df.clean.to_numpy(bool))):
        d = df[mask & df.truth_scored.to_numpy(bool)]
        for g in list(PC.GROUPS[1:]) + ["NO_H"]:
            sub = d if g == "NO_H" else d[d.group == g]
            row = dict(population=pop, group=g, n_truth_scored=int(len(sub)), n_group_ge2=int((sub.group_size >= 2).sum()))
            for name in ("mirror", "proxy", "ice"):
                v = sub[f"rr_{name}"].dropna()
                row[f"n_{name}"] = int(len(v))
                row[f"mrr_{name}"] = float(v.mean()) if len(v) else None
                row[f"top1_{name}"] = float(sub[f"top1_{name}"].dropna().mean()) if len(v) else None
            both = sub.dropna(subset=["rr_mirror", "rr_proxy"])
            if len(both) >= 2:
                diff = (both.rr_mirror - both.rr_proxy).to_numpy()
                b = EV.paired_bootstrap(diff, None, n=10000, seed=PC.SEED)
                row.update(n_paired=int(len(both)), mirror_minus_proxy=b["mean"], lo=b["lo"], hi=b["hi"])
            tab.append(row)
    pd.DataFrame(tab).to_csv(out_dir / "fwd_discrimination_table.csv", index=False)
    summary["table"] = tab
    (out_dir / "fwd_discrimination.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    print(pd.DataFrame(tab).to_string())


if __name__ == "__main__":
    main()
