"""EXP020 B9 (half T, Mirror-clean PUBCHEM): Mirror evidence with the adduct re-labelled for the forward model (NH4 / water-loss / formate / chloride -> [M+H]+ / [M-H]-) vs native adducts, same candidates.
Per adduct group: truth in the scored set, standalone MRR and recall@25 of the combined list (a = .5, b in {0, 1, 2, 4}), N = 500 / 1000.   python b9_remap_eval.py"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
import b5_combine as B5

def load(mid, remap_tag, use_remap, n_max=1000):
    f = C.D20 / "scores/mirror_T10k" / f"{mid}.npz"
    s = np.load(f, allow_pickle=False)
    pos, S, sids = s["pos"][:n_max], s["S"][:n_max].copy(), [str(x) for x in s["spectrum_ids"]]
    if use_remap:
        fr = C.D20 / "scores" / remap_tag / f"{mid}.npz"
        if fr.exists():
            r = np.load(fr, allow_pickle=False)
            assert (r["pos"][:n_max] == pos).all()
            for j, sid in enumerate([str(x) for x in r["spectrum_ids"]]):
                if sid in sids:
                    S[:, sids.index(sid)] = r["S"][:n_max, j]
        else:
            pass
    d = pd.read_parquet(C.D20 / f"cand/mol/{mid}.parquet", columns=["key", "smiles", "in_pool", "fz", "fp1", "pop", "in_train"]).iloc[pos].reset_index(drop=True)
    d["fwd_mean"] = np.nanmean(S, axis=1) if S.size else np.nan
    d["n_sp"] = S.shape[1]; d["pre_rank"] = np.arange(len(d))
    return d

if __name__ == "__main__":
    lab = pd.read_parquet(C.BENCH / "labels.parquet").merge(pd.read_parquet(C.BENCH / "strata.parquet"), on="molecule_id")
    lab = lab[(lab.half == "T") & (lab.stratum == "PUBCHEM") & (~lab.mirror_seen)]
    done = {p.stem for p in (C.D20 / "scores/mirror_T1k_remap").glob("*.npz")}
    lab = lab[lab.molecule_id.isin(done)]
    rows = []
    for r in lab.itertuples():
        for use in (False, True):
            d = load(r.molecule_id, "mirror_T1k_remap", use)
            for b in (0.0, 1.0, 2.0, 4.0):
                for N in (500, 1000):
                    top, _ = B5.final_list(d, 0.5, b, "mean", N, True, k=25)
                    k = top.key.tolist()
                    rows.append(dict(group=r.adduct_group, remap=use, b=b, N=N, mrr=B5.rr_of(k, r.truth_key), r25=float(r.truth_key in k), in_set=float((d[d.pre_rank < N].key == r.truth_key).any())))
    t = pd.DataFrame(rows)
    print("molecules with remapped scores:", lab.shape[0], lab.adduct_group.value_counts().to_dict())
    for g, sub in t.groupby("group"):
        print(g); print(sub.pivot_table(index=["b"], columns=["remap", "N"], values="mrr").round(3).to_string())
        print("in_set@1000", sub[(sub.N == 1000)].in_set.mean().round(3))
