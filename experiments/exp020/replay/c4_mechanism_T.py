"""EXP020 C4 (half T): mechanism diagnostics of the chosen integration (labels counted only): where the truth comes from and how its rank changes."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_exp020 as EV, integrate as INT, mf_lists as MFL, state20 as S20
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
if __name__ == "__main__":
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels(); labT = lab[lab.half == "T"]
    out = {}
    for name, agg, w3 in (("MF", "mean", 1.5), ("FP", "nofwd", 1.0)):
        mf = MFL.mf_state("mirror_T10k", labT.molecule_id.tolist(), 0.5, 4.0, agg, 500, 4000, 4)
        pop = labT[labT.molecule_id.isin(mf) & ~labT.mirror_seen & (labT.stratum == "PUBCHEM")].reset_index(drop=True); pm = pop.molecule_id.tolist()
        R = S20.resolver(extra_smiles={s for v in mf.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]})
        kc = EV.key_cache(); base = INT.base_lists(state, R, pm)
        only = {m for m in pm if state.base_pre[m][2] < 0.7}
        new = INT.run_i2(state, R, mf, w3, 25, only=only, mids=pm)[0]
        kc.fill({s for L in list(base.values()) + list(new.values()) for s in L})
        truth = dict(zip(pop.molecule_id, pop.truth_key))
        rows = []
        for m in pm:
            t = truth[m]
            kb = [kc[s] for s in base[m]]; kn = [kc[s] for s in new[m]]
            rb = kb.index(t) + 1 if t in kb else 0; rn = kn.index(t) + 1 if t in kn else 0
            pc = state.pc_pre.get(m, {}).get("pc_keys", []); eng = (state.eng.get(m) or {}).get("keys", [])
            rows.append(dict(mid=m, applied=m in only, r_before=rb, r_after=rn, in_channel25=t in pc[:25], in_engine2=t in eng[:40], in_mf25=t in mf[m]["all"]["keys"][:25] if m in mf else False,
                             in_mf_nonpool25=t in mf[m]["nonpool"]["keys"][:25] if m in mf else False))
        d = pd.DataFrame(rows)
        gained = d[(d.r_before == 0) & (d.r_after > 0)]; lost = d[(d.r_before > 0) & (d.r_after == 0)]
        both = d[(d.r_before > 0) & (d.r_after > 0)]
        out[name] = dict(n=len(d), applied=int(d.applied.sum()), truth_in_list_before=int((d.r_before > 0).sum()), truth_in_list_after=int((d.r_after > 0).sum()), gained=len(gained), lost=len(lost),
                         both_improved=int((both.r_after < both.r_before).sum()), both_worse=int((both.r_after > both.r_before).sum()), top1_before=int((d.r_before == 1).sum()), top1_after=int((d.r_after == 1).sum()),
                         gained_by_source=dict(channel25=int(gained.in_channel25.sum()), engine2=int(gained.in_engine2.sum()), mf25=int(gained.in_mf25.sum()), mf_nonpool25=int(gained.in_mf_nonpool25.sum())),
                         gained_mean_rank=float(gained.r_after.mean()) if len(gained) else None, improved_mean_rank_change=float((both.r_after - both.r_before)[both.r_after != both.r_before].mean()))
        print(name, json.dumps(out[name]))
    (D20 / "eval/c4_mechanism_T.json").write_text(json.dumps(out, indent=1))
