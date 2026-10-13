"""EXP020 probe I0 (no Mirror): replace the channel list by the formula-restricted fingerprint list (z(fz) + a z(pop), non-pool top-25) and replay on half T (all molecules).
Candidates without ICEBERG / Mirror scores in the observation stage keep z = 0 in the same-formula re-ranks (that is a handicap, not a gain)."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "exp020/scripts"))
import evaluate_exp020 as EV, integrate as INT, state20 as S20, b5_combine as B5
C = B5.C

def mf0(mids, a, k=25):
    out = {}
    for m in mids:
        d = pd.read_parquet(C.D20 / f"cand/mol/{m}.parquet", columns=["smiles", "key", "in_pool", "fz", "pop"])
        d = d[~d.in_pool]
        if not len(d):
            continue
        s = B5.z(d.fz.to_numpy(float)) + a * B5.z(d["pop"].to_numpy(float))
        o = np.argsort(-s, kind="stable")[:k]
        out[m] = dict(nonpool=dict(smiles=d.smiles.to_numpy()[o].tolist(), keys=d.key.to_numpy()[o].tolist(), score=s[o].tolist()), fwd={}, all=dict(smiles=[], keys=[]))
    return out

if __name__ == "__main__":
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels(); labT = lab[lab.half == "T"]
    kc = EV.key_cache()
    results = []
    for a in (0.0, 0.25):
        mf = mf0(labT.molecule_id.tolist(), a)
        R = S20.resolver(extra_smiles={s for v in mf.values() for s in v["nonpool"]["smiles"]})
        base, _, _ = INT.F20.replay20(state, INT.r_settings(), R)
        for keep in (True, False):
            lists, st = INT.run_i1(state, R, mf, keep_stage1=keep)
            kc.fill({s for L in list(lists.values()) + list(base.values()) for s in L})
            rr_r = EV.per_molecule_rr(base, labT, kc); rr_v = EV.per_molecule_rr(lists, labT, kc)
            t = EV.contrast(rr_r, rr_v, labT, halves=("T",), subsets={"clean": pd.Series(~labT.set_index("molecule_id").mirror_seen)})
            t.insert(0, "variant", f"I0_a{a}_{'stage1' if keep else 'nostage1'}")
            results.append(t)
            print(t[t.n > 0][["variant", "stratum", "subset", "n", "mrr_a", "mrr_b", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "changed"]].round(4).to_string(index=False), flush=True)
    pd.concat(results).to_csv(C.D20 / "eval/i0_probe_T.csv", index=False)
