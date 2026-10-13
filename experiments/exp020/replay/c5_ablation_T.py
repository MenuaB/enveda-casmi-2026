"""EXP020 C5: what the Mirror contributes to the third-engine gain. Same candidate sets, same I3lib + I2 integration, different orderings of the Mirror-first list:
   full   z(fwd) + a z(prior) + b z(fp)          nofwd  a z(prior) + b z(fp)  (no forward model)       fwdonly  z(fwd)
   plus the integration with k=10/25 and the Mirror scores of the new candidates still entering R's own forward re-rank (they do in every variant: the GL slot).
    python c5_ablation_T.py --a 0.5 --b 4 --n 1000 --w3 1.5 --lib-tau 0.7"""
import argparse, sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_exp020 as EV, integrate as INT, mf_lists as MFL, state20 as S20

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="mirror_T10k"); ap.add_argument("--a", type=float, default=0.5); ap.add_argument("--b", type=float, default=4.0)
    ap.add_argument("--n", type=int, default=1000); ap.add_argument("--w3", type=float, default=1.5); ap.add_argument("--lib-tau", type=float, default=0.7)
    ap.add_argument("--two-step-x", type=int, default=4000); ap.add_argument("--max-spectra", type=int, default=4)
    a = ap.parse_args()
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels(); labT = lab[lab.half == "T"]
    base_mf = MFL.mf_state(a.tag, labT.molecule_id.tolist(), a.a, a.b, "mean", a.n, a.two_step_x, a.max_spectra)
    pop = labT[labT.molecule_id.isin(base_mf) & ~labT.mirror_seen].reset_index(drop=True); pm = pop.molecule_id.tolist()
    R = S20.resolver(extra_smiles={s for v in base_mf.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]})
    kc = EV.key_cache(); base = INT.base_lists(state, R, pm); kc.fill({s for L in base.values() for s in L}); rr_r = EV.per_molecule_rr(base, pop, kc)
    only = {m for m in pm if state.base_pre[m][2] < a.lib_tau}
    rows = []
    for name, (aa, bb, agg) in {"full": (a.a, a.b, "mean"), "nofwd": (a.a, a.b, "nofwd"), "fwd_only": (0.0, 0.0, "mean"), "fwd+fp(no prior)": (0.0, a.b, "mean"), "prior+fp (a=0.5,b=4) nofwd b=8": (a.a, 8.0, "nofwd")}.items():
        mf = MFL.mf_state(a.tag, pm, aa, bb, agg, a.n, a.two_step_x, a.max_spectra)
        lists = INT.run_i2(state, R, mf, a.w3, 25, only=only, mids=pm)[0]
        kc.fill({s for L in lists.values() for s in L})
        t = EV.contrast(rr_r, EV.per_molecule_rr(lists, pop, kc), pop, halves=("T",)); t.insert(0, "variant", name); rows.append(t)
        print(f"{name:34s}", " | ".join(f"{r.stratum[:4]} n={r.n} {r.diff:+.4f} [{r.lo_mol:+.4f},{r.hi_mol:+.4f}] ch={r.changed}" for r in t[t.n > 0].itertuples()), flush=True)
    pd.concat(rows).to_csv("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/eval/c5_ablation_T.csv", index=False)
