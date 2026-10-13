"""EXP020 C3: the integration grid I1-I4 on half T (Mirror-clean molecules with Mirror-first data), per stratum with paired CIs against R. Half C is never touched.

    python c3_grid_T.py --tag mirror_T10k --a 0.5 --b 3 --agg mean --n 1000 [--ice-extra path.json] --out eval/c3_<name>.csv
Output rows: variant, stratum, n, mrr_a (R), mrr_b, diff, molecule / cluster CIs, changed lists. Selection happens by reading this table, never on half C.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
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

sys.path.insert(0, str(HERE.parents[1] / "exp019/replay"))
import u2 as U2  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="mirror_T10k")
    ap.add_argument("--a", type=float, default=0.5)
    ap.add_argument("--b", type=float, default=3.0)
    ap.add_argument("--agg", default="mean")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--two-step-x", type=int, default=0)
    ap.add_argument("--max-spectra", type=int, default=0)
    ap.add_argument("--ice-extra", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels()
    labT = lab[lab.half == "T"]
    mf = MFL.mf_state(a.tag, labT.molecule_id.tolist(), a.a, a.b, a.agg, a.n, a.two_step_x, a.max_spectra)
    pop = labT[labT.molecule_id.isin(mf) & ~labT.mirror_seen].reset_index(drop=True)
    pm = pop.molecule_id.tolist()
    mf = {m: mf[m] for m in pm}
    print(f"Mirror-first data: {len(mf)} half-T Mirror-clean molecules:", pop.stratum.value_counts().to_dict(), flush=True)
    ice_extra = json.loads(Path(a.ice_extra).read_text()) if a.ice_extra else None
    smiles = {s for v in mf.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]}
    R = S20.resolver(extra_smiles=smiles)
    kc = EV.key_cache()
    base = INT.base_lists(state, R, pm)
    kc.fill({s for L in base.values() for s in L})
    rr_r = EV.per_molecule_rr(base, pop, kc)
    rows = []

    def add(name, lists, params=None):
        kc.fill({s for L in lists.values() for s in L})
        rr = EV.per_molecule_rr(lists, pop, kc)
        t = EV.contrast(rr_r, rr, pop, halves=("T",))
        t.insert(0, "variant", name)
        for k, v in (params or {}).items():
            t[k] = v
        rows.append(t)
        sub = t[t.n > 0]
        print(f"{name:34s}", " | ".join(f"{r.stratum[:4]} n={r.n} {r.diff:+.4f} [{r.lo_mol:+.4f},{r.hi_mol:+.4f}] ch={r.changed}" for r in sub.itertuples()), flush=True)

    lib_max = {m: state.base_pre[m][2] for m in pm}
    conf = {m: INT.pool_confidence(state, m) for m in pm}
    # I1
    for keep in (True, False):
        add(f"I1{'a' if keep else 'b'}", INT.run_i1(state, R, mf, keep_stage1=keep, ice_extra=ice_extra, mids=pm)[0])
    # I2 grid
    w3s = (0.3, 0.6, 1.0, 1.5, 2.0, 3.0) if not a.quick else (0.6, 1.5)
    ks = (10, 25, 40) if not a.quick else (25,)
    for w3, k, use_all in itertools.product(w3s, ks, (True, False)):
        add(f"I2_w{w3}_k{k}_{'all' if use_all else 'np'}", INT.run_i2(state, R, mf, w3, k, use_all=use_all, ice_extra=ice_extra, mids=pm)[0], dict(w3=w3, k=k, use_all=use_all))
    # I3: I2 only where no pool candidate is confident
    for w3, k in ((1.0, 25), (1.5, 25), (2.0, 25)):
        for tau in (0.5, 0.7, 0.9):
            only = {m for m in pm if lib_max[m] < tau}
            add(f"I3lib{tau}_I2_w{w3}_k{k}", INT.run_i2(state, R, mf, w3, k, only=only, ice_extra=ice_extra, mids=pm)[0], dict(w3=w3, k=k, lib_tau=tau, n_applied=len(only)))
        for c in (0.25, 0.3, 0.35, 0.4, 0.5):
            only = {m for m in pm if conf[m] is None or conf[m] < c}
            add(f"I3mir{c}_I2_w{w3}_k{k}", INT.run_i2(state, R, mf, w3, k, only=only, ice_extra=ice_extra, mids=pm)[0], dict(w3=w3, k=k, conf_c=c, n_applied=len(only)))
    # I4: guarded insertion
    for tau, delta, k in itertools.product((0.25, 0.35), (-0.05, 0.0, 0.05), (1, 3)):
        rule = U2.Rule(gate=1e9, c_max=math.inf, tau=tau, delta=delta, k=k, place="after1")
        add(f"I4_t{tau}_d{delta}_k{k}", INT.run_i4(state, R, mf, rule, ice_extra=ice_extra, mids=pm)[0], dict(tau=tau, delta=delta, k=k))
    pd.concat(rows).to_csv(a.out, index=False)


if __name__ == "__main__":
    main()
