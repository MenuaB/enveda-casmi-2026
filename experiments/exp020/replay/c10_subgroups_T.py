"""EXP020 C10 (half T): where does the MF / FP gain sit? PUBCHEM Mirror-clean molecules split by adduct group, polarity and neutral-mass tertile (labels used for counting only)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_exp020 as EV, integrate as INT, mf_lists as MFL, state20 as S20
if __name__ == "__main__":
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels(); labT = lab[lab.half == "T"]
    rows = []
    for name, agg, w3 in (("MF", "mean", 1.5), ("FP", "nofwd", 1.0)):
        mf = MFL.mf_state("mirror_T10k", labT.molecule_id.tolist(), 0.5, 4.0, agg, 500, 4000, 4)
        pop = labT[labT.molecule_id.isin(mf) & ~labT.mirror_seen & (labT.stratum == "PUBCHEM")].reset_index(drop=True); pm = pop.molecule_id.tolist()
        R = S20.resolver(extra_smiles={s for v in mf.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]})
        kc = EV.key_cache(); base = INT.base_lists(state, R, pm)
        only = {m for m in pm if state.base_pre[m][2] < 0.7}
        new = INT.run_i2(state, R, mf, w3, 25, only=only, mids=pm)[0]
        kc.fill({s for L in list(base.values()) + list(new.values()) for s in L})
        rr_a, rr_b = EV.per_molecule_rr(base, pop, kc), EV.per_molecule_rr(new, pop, kc)
        d = pop.merge(rr_a[["molecule_id", "rr"]].rename(columns={"rr": "a"}), on="molecule_id").merge(rr_b[["molecule_id", "rr"]].rename(columns={"rr": "b"}), on="molecule_id")
        d["diff"] = d.b - d.a
        d["mass_tertile"] = pd.qcut(d.mass, 3, labels=["low", "mid", "high"])
        for col in ("adduct_group", "polarity_stratum", "mass_tertile", "instrument"):
            for v, g in d.groupby(col, observed=True):
                m = np.random.default_rng(1).choice(g["diff"].to_numpy(), (4000, len(g))).mean(1) if len(g) > 1 else [np.nan, np.nan]
                rows.append(dict(cand=name, by=col, group=str(v), n=len(g), mrr_R=g.a.mean(), mrr_cand=g.b.mean(), diff=g["diff"].mean(), lo=np.quantile(m, .025), hi=np.quantile(m, .975)))
    t = pd.DataFrame(rows); pd.set_option("display.width", 220)
    print(t.round(4).to_string(index=False))
    t.to_csv("/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp020/experiments/exp020/manifests/subgroups_T.csv", index=False)
