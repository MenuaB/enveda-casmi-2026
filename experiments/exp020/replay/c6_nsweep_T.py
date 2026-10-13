"""EXP020 C6: how many candidates need Mirror scores? I3lib + I2 (w3 = 1.5, k = 25) on half T with the Mirror-first list built from the first N preselected candidates (N sweep), vs the no-forward list.
    python c6_nsweep_T.py --a 0.5 --b 4 --w3 1.5 --lib-tau 0.7"""
import argparse, sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_exp020 as EV, integrate as INT, mf_lists as MFL, state20 as S20

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="mirror_T10k"); ap.add_argument("--a", type=float, default=0.5); ap.add_argument("--b", type=float, default=4.0)
    ap.add_argument("--w3", type=float, default=1.5); ap.add_argument("--lib-tau", type=float, default=0.7); ap.add_argument("--two-step-x", type=int, default=4000); ap.add_argument("--max-spectra", type=int, default=4)
    ap.add_argument("--ns", default="50,100,200,300,500,1000,2000"); ap.add_argument("--ice-extra", default="")
    a = ap.parse_args()
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels(); labT = lab[lab.half == "T"]
    full = MFL.mf_state(a.tag, labT.molecule_id.tolist(), a.a, a.b, "mean", 1000, a.two_step_x, a.max_spectra)
    pop = labT[labT.molecule_id.isin(full) & ~labT.mirror_seen].reset_index(drop=True); pm = pop.molecule_id.tolist()
    import json
    ice_extra = json.loads(Path(a.ice_extra).read_text()) if a.ice_extra else None
    R = S20.resolver(extra_smiles={s for v in full.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]})
    kc = EV.key_cache(); base = INT.base_lists(state, R, pm); kc.fill({s for L in base.values() for s in L}); rr_r = EV.per_molecule_rr(base, pop, kc)
    only = {m for m in pm if state.base_pre[m][2] < a.lib_tau}
    rows = []
    for n in [int(x) for x in a.ns.split(",")] + [-1]:
        mf = MFL.mf_state(a.tag, pm, a.a, a.b, "nofwd" if n == -1 else "mean", 1000 if n == -1 else n, a.two_step_x, a.max_spectra)
        smis = {s for v in mf.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]}
        R = S20.resolver(extra_smiles=smis)
        lists = INT.run_i2(state, R, mf, a.w3, 25, only=only, mids=pm, ice_extra=ice_extra)[0]
        kc.fill({s for L in lists.values() for s in L})
        t = EV.contrast(rr_r, EV.per_molecule_rr(lists, pop, kc), pop, halves=("T",)); t.insert(0, "variant", f"N{n}" if n > 0 else "nofwd_N1000"); rows.append(t)
        print(f"{'N'+str(n) if n>0 else 'nofwd N1000':14s}", " | ".join(f"{r.stratum[:4]} n={r.n} {r.diff:+.4f} [{r.lo_mol:+.4f},{r.hi_mol:+.4f}] ch={r.changed}" for r in t[t.n > 0].itertuples()), flush=True)
    pd.concat(rows).to_csv("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/eval/c6_nsweep_T.csv", index=False)
