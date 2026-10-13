"""EXP020 C9 (half T): Mirror vs frozen GLACIER as the retrieval forward model, same candidates / preselection / combination / integration (I3lib0.7 + I2 w=1.5), Mirror-clean molecules.
GLACIER scores only [M+H]+ / [M+Na]+ spectra; molecules without such a spectrum fall back to prior + fingerprint (like the Mirror for its unsupported adducts)."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "exp020/scripts"))
import evaluate_exp020 as EV, integrate as INT, mf_lists as MFL, state20 as S20, b5_combine as B5
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
A, B_, N, TS, MS = 0.5, 4.0, 500, 4000, 4

if __name__ == "__main__":
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels(); labT = lab[lab.half == "T"]
    sets = {"mirror": MFL.mf_state("mirror_T10k", labT.molecule_id.tolist(), A, B_, "mean", N, TS, MS),
            "glacier": MFL.mf_state("glacier_T3k", labT.molecule_id.tolist(), A, B_, "mean", N, TS, MS),
            "nofwd": MFL.mf_state("mirror_T10k", labT.molecule_id.tolist(), A, B_, "nofwd", N, TS, MS)}
    pm = [m for m in labT[~labT.mirror_seen].molecule_id if all(m in v for v in sets.values())]
    pop = labT[labT.molecule_id.isin(pm)].reset_index(drop=True)
    R = S20.resolver(extra_smiles={s for v in sets.values() for m_ in v.values() for s in m_["all"]["smiles"] + m_["nonpool"]["smiles"]})
    kc = EV.key_cache(); base = INT.base_lists(state, R, pm); kc.fill({s for L in base.values() for s in L}); rr_r = EV.per_molecule_rr(base, pop, kc)
    only = {m for m in pm if state.base_pre[m][2] < 0.7}
    has_gl = {m: sets["glacier"][m]["has_fwd"] for m in pm}
    print("molecules", len(pm), "with a GLACIER-covered spectrum:", sum(has_gl.values()))
    for name, mf in sets.items():
        # standalone non-pool list MRR on PUBCHEM
        truth = dict(zip(labT.molecule_id, labT.truth_key)); stratum = dict(zip(labT.molecule_id, labT.stratum))
        rrs = [B5.rr_of(mf[m]["nonpool"]["keys"], truth[m]) for m in pm if stratum[m] == "PUBCHEM"]
        rrs_cov = [B5.rr_of(mf[m]["nonpool"]["keys"], truth[m]) for m in pm if stratum[m] == "PUBCHEM" and has_gl[m]]
        lists = INT.run_i2(state, R, mf, 1.5, 25, only=only, mids=pm)[0]
        kc.fill({s for L in lists.values() for s in L})
        t = EV.contrast(rr_r, EV.per_molecule_rr(lists, pop, kc), pop, halves=("T",))
        print(f"{name:8s} standalone PUBCHEM MRR {np.mean(rrs):.4f} (n={len(rrs)}; GLACIER-covered n={len(rrs_cov)}: {np.mean(rrs_cov):.4f}) | integrated:", " | ".join(f"{r.stratum[:4]} {r.diff:+.4f} [{r.lo_mol:+.4f},{r.hi_mol:+.4f}] ch={r.changed}" for r in t[t.n > 0].itertuples()), flush=True)
