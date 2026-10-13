"""EXP020 B7: Part B table on half T (Mirror-clean molecules) for one recipe: per stratum n, truth in the scored set, recall@25/@100, MRR of the Mirror-first list (all candidates and non-pool only),
the PubChem channel's list and R's final list on the same molecules, paired CIs of (Mirror-first - channel). Labels used for counting only.
    python b7_report_T.py --tag mirror_T10k --a 0.5 --b 4 --agg mean --n 1000 [--two-step-x 4000]
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
import b5_combine as B5

def boot(d, n=10000, seed=20):
    rng = np.random.default_rng(seed); d = np.asarray(d, float)
    if len(d) < 2: return (float("nan"), float("nan"))
    m = rng.choice(d, (n, len(d))).mean(1)
    return (float(np.quantile(m, .025)), float(np.quantile(m, .975)))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="mirror_T10k"); ap.add_argument("--a", type=float, default=0.5); ap.add_argument("--b", type=float, default=4.0)
    ap.add_argument("--agg", default="mean"); ap.add_argument("--n", type=int, default=1000); ap.add_argument("--two-step-x", type=int, default=0)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    lab = pd.read_parquet(C.BENCH / "labels.parquet").merge(pd.read_parquet(C.BENCH / "strata.parquet"), on="molecule_id")
    lab = lab[(lab.half == "T")]
    pcl = json.loads((C.G1_RUN / "pc_lists.json").read_text())
    rows = []
    for r in lab.itertuples():
        d = B5.load_molecule(r.molecule_id, a.tag, a.two_step_x)
        if d is None: continue
        top, _ = B5.final_list(d, a.a, a.b, a.agg, a.n, False, k=100)
        topn, _ = B5.final_list(d, a.a, a.b, a.agg, a.n, True, k=100)
        keys, keysn = top.key.tolist(), topn.key.tolist()
        ch = pcl.get(r.molecule_id, {}).get("pc_keys", [])
        rows.append(dict(stratum=r.stratum, mid=r.molecule_id, in_set=float((d[d.pre_rank < a.n].key == r.truth_key).any()), rr_mf=B5.rr_of(keys, r.truth_key), r25_mf=float(r.truth_key in keys[:25]),
                         r100_mf=float(r.truth_key in keys[:100]), rr_mf_np=B5.rr_of(keysn, r.truth_key), r25_mf_np=float(r.truth_key in keysn[:25]), rr_ch=B5.rr_of(ch, r.truth_key), r25_ch=float(r.truth_key in ch[:25]),
                         no_fwd=bool(not d["fwd_" + a.agg].notna().any())))
    df = pd.DataFrame(rows)
    out = []
    for s in ("LIB", "POOL", "PUBCHEM", "ABSENT"):
        g = df[df.stratum == s]
        dd = (g.rr_mf_np - g.rr_ch).to_numpy()
        lo, hi = boot(dd)
        out.append(dict(stratum=s, n=len(g), truth_in_scored_set=g.in_set.mean(), recall25_mirror_first=g.r25_mf.mean(), recall100_mirror_first=g.r100_mf.mean(), mrr_mirror_first_all=g.rr_mf.mean(),
                        mrr_mirror_first_nonpool=g.rr_mf_np.mean(), recall25_nonpool=g.r25_mf_np.mean(), mrr_channel=g.rr_ch.mean(), recall25_channel=g.r25_ch.mean(), diff_nonpool_vs_channel=dd.mean() if len(dd) else None,
                        ci_lo=lo, ci_hi=hi, molecules_without_forward_score=int(g.no_fwd.sum())))
    t = pd.DataFrame(out)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(t.round(4).to_string(index=False))
    if a.out:
        Path(a.out).write_text(json.dumps(dict(recipe=vars(a), table=t.to_dict("records")), indent=1))
