"""EXP020 C12 (half T, exploratory): after the frozen MF integration (I3lib .7 + I2 w 1.5), promote the Mirror-first top non-pool candidate to rank 1 when its evidence beats the pool's:
   conditions: lib_max < lib_tau, MF top-1 forward score >= f_min, >= best pool forward score + delta, and the combined-score gap to the 2nd non-pool candidate >= gap_min (z units).
Grid on half T only (Mirror-clean); nothing here is read on half C."""
import itertools, sys, json
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_exp020 as EV, integrate as INT, mf_lists as MFL, state20 as S20
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")

def promote(lists_i, mf, state, R, lib_tau, f_min, delta, gap_min):
    out, n = {}, 0
    for mid, li in lists_i.items():
        v = mf.get(mid)
        out[mid] = li
        if not v or not v["nonpool"]["smiles"] or state.base_pre[mid][2] >= lib_tau:
            continue
        top = v["nonpool"]["smiles"][0]; sc = v["nonpool"]["score"]
        ft = v["fwd"].get(top)
        gap = (sc[0] - sc[1]) if len(sc) > 1 else 9.9
        pc = INT.pool_confidence(state, mid)
        if ft is None or ft < f_min or gap < gap_min or (pc is not None and ft < pc + delta):
            continue
        kt = R.sk(top) or top
        new = [top] + [s for s in li if (R.sk(s) or s) != kt]
        out[mid] = new[:25]; n += 1
    return out, n

if __name__ == "__main__":
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels(); labT = lab[lab.half == "T"]
    mf = MFL.mf_state("mirror_T10k", labT.molecule_id.tolist(), 0.5, 4.0, "mean", 500, 4000, 4)
    pop = labT[labT.molecule_id.isin(mf) & ~labT.mirror_seen].reset_index(drop=True); pm = pop.molecule_id.tolist()
    R = S20.resolver(extra_smiles={s for v in mf.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]})
    ice_extra = json.loads((D20 / "obs/ice_extra_T.json").read_text())
    kc = EV.key_cache(); base = INT.base_lists(state, R, pm); kc.fill({s for L in base.values() for s in L}); rr_r = EV.per_molecule_rr(base, pop, kc)
    only = {m for m in pm if state.base_pre[m][2] < 0.7}
    li = INT.run_i2(state, R, mf, 1.5, 25, only=only, mids=pm, ice_extra=ice_extra)[0]
    rows = []
    def add(name, lists, n=None):
        kc.fill({s for L in lists.values() for s in L})
        t = EV.contrast(rr_r, EV.per_molecule_rr(lists, pop, kc), pop, halves=("T",)); t.insert(0, "variant", name); t["n_promoted"] = n; rows.append(t)
        print(f"{name:34s} prom={n}", " | ".join(f"{r.stratum[:4]} n={r.n} {r.diff:+.4f} [{r.lo_mol:+.4f},{r.hi_mol:+.4f}]" for r in t[t.n > 0].itertuples()), flush=True)
    add("I3lib0.7+I2 (frozen MF)", li, 0)
    for lib_tau, f_min, delta, gap in itertools.product((0.7, 0.9), (0.2, 0.3, 0.4), (-0.1, 0.0, 0.1), (0.0, 0.5)):
        l2, n = promote(li, mf, state, R, lib_tau, f_min, delta, gap)
        add(f"promote lib<{lib_tau} f>={f_min} d={delta} gap>={gap}", l2, n)
    pd.concat(rows).to_csv(D20 / "eval/c12_promote_T.csv", index=False)
