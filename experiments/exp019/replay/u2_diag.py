"""EXP019 U2 diagnostic, half T only: for PUBCHEM molecules whose truth sits in the deep tail (ranks 26-200, outside the pipeline's top-25), where does the
forward model (U1-routed score) place the truth among the tail candidates, and how big is its score? Labels of half T only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_audit as RA  # noqa: E402

EB = RA.EB


def main() -> None:
    U2, sc, raw, ctx = RA.u2_context()
    lab = RA.labels_for(("T",))
    lab = lab[lab.stratum == "PUBCHEM"].reset_index(drop=True)
    kc = EB.key_cache()
    rows = []
    for r in lab.itertuples():
        m = r.molecule_id
        deep = ctx.deep.get(m) or []
        pc25 = set(ctx.pc25.get(m, []))
        tail = [x for x in deep[:200] if x not in pc25]
        if not tail:
            continue
        kc.fill(tail)
        tk = [kc[x] for x in tail]
        if r.truth_key not in tk:
            continue
        sc_m = ctx.fwd.get(m) or {}
        vals = [sc_m.get(x) for x in tail]
        truth = tail[tk.index(r.truth_key)]
        tv = sc_m.get(truth)
        have = [v for v in vals if v is not None]
        rank_fwd = int(1 + sum(v > tv for v in have)) if tv is not None else None
        pool = [sc_m.get(x) for x in ctx.base.get(m, []) if sc_m.get(x) is not None]
        pc = [sc_m.get(x) for x in pc25 if sc_m.get(x) is not None]
        rows.append(dict(molecule_id=m, lib_max=ctx.lib_max.get(m), deep_rank=1 + deep.index(truth), fwd_truth=tv, fwd_rank_in_tail=rank_fwd, n_scored_tail=len(have),
                         tail_best=max(have) if have else None, tail_median=float(np.median(have)) if have else None,
                         pool_best=max(pool) if pool else None, pc25_best=max(pc) if pc else None, adduct_group=r.adduct_group))
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    print(df.round(3).to_string(index=False))
    out = {"n_truth_in_tail": int(len(df)), "n_with_forward_score": int(df.fwd_truth.notna().sum()),
           "fwd_rank_in_tail": {"top1": int((df.fwd_rank_in_tail == 1).sum()), "top3": int((df.fwd_rank_in_tail <= 3).sum()), "top10": int((df.fwd_rank_in_tail <= 10).sum())},
           "fwd_truth_quantiles": [float(x) for x in df.fwd_truth.dropna().quantile([.1, .25, .5, .75, .9])], "tail_best_quantiles": [float(x) for x in df.tail_best.dropna().quantile([.1, .25, .5, .75, .9])]}
    (RA.MAN / "u2_diag_T.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
