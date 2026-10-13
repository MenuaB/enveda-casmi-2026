"""EXP020 C7 (half T): (a) I4 guardrails on the chosen I3lib + I2 candidate: at most k_ins structures that R's list lacks, optional forward-score floor; (b) the FP-first variant's own w3 sweep.
    python c7_guard_fp_T.py"""
import json, sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_exp020 as EV, integrate as INT, mf_lists as MFL, state20 as S20
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
A, B_, N, TS, MS, TAU = 0.5, 4.0, 500, 4000, 4, 0.7

if __name__ == "__main__":
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels(); labT = lab[lab.half == "T"]
    mf = MFL.mf_state("mirror_T10k", labT.molecule_id.tolist(), A, B_, "mean", N, TS, MS)
    nofwd = MFL.mf_state("mirror_T10k", labT.molecule_id.tolist(), A, B_, "nofwd", N, TS, MS)
    pop = labT[labT.molecule_id.isin(mf) & ~labT.mirror_seen].reset_index(drop=True); pm = pop.molecule_id.tolist()
    R = S20.resolver(extra_smiles={s for m_ in (mf, nofwd) for v in m_.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]})
    ice_extra = json.loads((D20 / "obs/ice_extra_T.json").read_text())
    kc = EV.key_cache(); base = INT.base_lists(state, R, pm); kc.fill({s for L in base.values() for s in L}); rr_r = EV.per_molecule_rr(base, pop, kc)
    only = {m for m in pm if state.base_pre[m][2] < TAU}
    rows = []
    def add(name, lists):
        kc.fill({s for L in lists.values() for s in L})
        t = EV.contrast(rr_r, EV.per_molecule_rr(lists, pop, kc), pop, halves=("T",)); t.insert(0, "variant", name); rows.append(t)
        print(f"{name:30s}", " | ".join(f"{r.stratum[:4]} n={r.n} {r.diff:+.4f} [{r.lo_mol:+.4f},{r.hi_mol:+.4f}] ch={r.changed}" for r in t[t.n > 0].itertuples()), flush=True)
    lists_mf = INT.run_i2(state, R, mf, 1.5, 25, only=only, mids=pm, ice_extra=ice_extra)[0]
    add("MF I3lib0.7 I2 w1.5", lists_mf)
    fwd = {m: v["fwd"] for m, v in mf.items()}
    for k_ins in (1, 2, 3, 5):
        for min_fwd in (None, 0.25):
            add(f"MF guard k_ins={k_ins} fwd>={min_fwd}", INT.guard_insertions(lists_mf, base, R, k_ins, fwd, min_fwd))
    for w3 in (1.0, 1.5, 2.0, 3.0):
        add(f"FP I3lib0.7 I2 w{w3}", INT.run_i2(state, R, nofwd, w3, 25, only=only, mids=pm, ice_extra=ice_extra)[0])
    pd.concat(rows).to_csv(D20 / "eval/c7_guard_fp_T.csv", index=False)
