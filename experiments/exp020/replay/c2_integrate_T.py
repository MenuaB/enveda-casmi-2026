"""EXP020 C2: integrations I1-I3 on half T (Mirror-clean molecules with Mirror-first data), per stratum, paired CIs against R (same replay score source). Half C is never touched here.

    python c2_integrate_T.py --tag mirror_T10k --a 1 --b 1 --agg mean --n 3000 [--grid]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_exp020 as EV  # noqa: E402
import integrate as INT  # noqa: E402
import mf_lists as MFL  # noqa: E402
import state20 as S20  # noqa: E402


def population(labels: pd.DataFrame, mf: dict, clean: bool = True) -> pd.DataFrame:
    p = labels[labels.molecule_id.isin(mf)]
    return p[~p.mirror_seen] if clean else p


def summarize(rr_r, rr_v, pop, name, halves=("T",)) -> pd.DataFrame:
    t = EV.contrast(rr_r, rr_v, pop, halves=halves)
    t.insert(0, "variant", name)
    return t


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="mirror_T10k")
    ap.add_argument("--a", type=float, default=1.0)
    ap.add_argument("--b", type=float, default=1.0)
    ap.add_argument("--agg", default="mean")
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels()
    labT = lab[lab.half == "T"]
    mf = MFL.mf_state(a.tag, labT.molecule_id.tolist(), a.a, a.b, a.agg, a.n)
    print("Mirror-first data for", len(mf), "T molecules")
    smiles = {s for v in mf.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]}
    R = S20.resolver(extra_smiles=smiles)
    kc = EV.key_cache()
    base_lists, _, _ = INT.F20.replay20(state, INT.r_settings(), R)
    pop = population(labT, mf)
    kc.fill({s for L in base_lists.values() for s in L})
    rr_r = EV.per_molecule_rr(base_lists, pop, kc)
    tabs = []

    def add(name, lists):
        kc.fill({s for L in lists.values() for s in L})
        rr = EV.per_molecule_rr(lists, pop, kc)
        t = summarize(rr_r, rr, pop, name)
        tabs.append(t)
        sub = t[t.n > 0]
        print(name, " | ".join(f"{r.stratum}: n={r.n} {r.diff:+.4f} [{r.lo_mol:+.4f},{r.hi_mol:+.4f}] ch={r.changed}" for r in sub.itertuples()), flush=True)

    add("I1a", INT.run_i1(state, R, mf, keep_stage1=True)[0])
    add("I1b", INT.run_i1(state, R, mf, keep_stage1=False)[0])
    for w3 in (0.3, 0.6, 1.0):
        for k in (10, 25):
            add(f"I2_w{w3}_k{k}", INT.run_i2(state, R, mf, w3, k)[0])
    out = pd.concat(tabs)
    if a.out:
        out.to_csv(a.out, index=False)


if __name__ == "__main__":
    main()
