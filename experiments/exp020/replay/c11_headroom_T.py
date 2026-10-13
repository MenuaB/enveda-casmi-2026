"""EXP020 C11 (half T): headroom of the integration on the core-adduct PUBCHEM molecules: rank distribution of the truth under R, the integrated MF, and the standalone Mirror-first list."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_exp020 as EV, integrate as INT, mf_lists as MFL, state20 as S20
if __name__ == "__main__":
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels(); labT = lab[lab.half == "T"]
    mf = MFL.mf_state("mirror_T10k", labT.molecule_id.tolist(), 0.5, 4.0, "mean", 500, 4000, 4)
    pop = labT[labT.molecule_id.isin(mf) & ~labT.mirror_seen & (labT.stratum == "PUBCHEM") & (labT.adduct_group == "core")].reset_index(drop=True); pm = pop.molecule_id.tolist()
    R = S20.resolver(extra_smiles={s for v in mf.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]})
    kc = EV.key_cache(); base = INT.base_lists(state, R, pm)
    only = {m for m in pm if state.base_pre[m][2] < 0.7}
    new = INT.run_i2(state, R, mf, 1.5, 25, only=only, mids=pm)[0]
    kc.fill({s for L in list(base.values()) + list(new.values()) for s in L})
    truth = dict(zip(pop.molecule_id, pop.truth_key))
    def rank(keys, t): return keys.index(t) + 1 if t in keys else 0
    rows = []
    for m in pm:
        t = truth[m]
        rows.append(dict(mid=m, R=rank([kc[s] for s in base[m]], t), MF_int=rank([kc[s] for s in new[m]], t), MF_all=rank(mf[m]["all"]["keys"][:25], t), MF_np=rank(mf[m]["nonpool"]["keys"][:25], t),
                         channel=rank(state.pc_pre[m]["pc_keys"][:25], t), lib_max=state.base_pre[m][2]))
    d = pd.DataFrame(rows)
    def stat(c): 
        r = d[c]; return dict(top1=round((r == 1).mean(), 3), top3=round(((r > 0) & (r <= 3)).mean(), 3), top25=round((r > 0).mean(), 3), mrr=round(np.where(r > 0, 1.0 / r.replace(0, 1), 0).mean(), 3))
    print("core PUBCHEM clean n =", len(d))
    for c in ("channel", "R", "MF_int", "MF_all", "MF_np"): print(f"{c:8s}", stat(c))
    # where MF standalone has the truth at 1 but R / MF_int does not
    t1 = d[(d.MF_all == 1)]
    print("MF standalone top-1:", len(t1), "| of those R top-1:", int((t1.R == 1).sum()), "MF_int top-1:", int((t1.MF_int == 1).sum()), "| R rank mean (when present)", t1[t1.R > 0].R.mean(), "MF_int", t1[t1.MF_int > 0].MF_int.mean())
    print(t1[["mid", "R", "MF_int", "channel", "lib_max"]].head(25).round(2).to_string(index=False))
