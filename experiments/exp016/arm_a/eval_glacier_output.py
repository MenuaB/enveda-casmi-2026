#!/usr/bin/env python
import json
import os
from pathlib import Path

import pandas as pd

from casmi_harness import iso, paths
from casmi_harness.design import h32


def main():
    art = Path(os.environ["EXP016_ART"])
    d = art / "tmp" / "iso_v11"
    score_file = Path(os.environ.get("GLACIER_SCORES", d / "b4_scores.parquet"))
    ranker = os.environ.get("GLACIER_RANKER", "B4_glacier_msg")
    scores = pd.read_parquet(score_file)
    panel = pd.read_parquet(Path(paths.HARNESS) / "iso_panel.parquet")
    pmap = dict(zip(panel.sidx.astype(str), panel.panel))
    truth = dict(zip(panel.sidx.astype(str), panel.truth))
    scores["sidx"], scores["counts"], scores["draw"] = zip(*scores.qid.map(lambda q: q.split("_")))
    scores["score"] = scores.score.fillna(-1.0)
    coverage = scores.groupby("qid").agg(n_scored=("n_scored", "max"), n_obs=("n_obs", "max"))
    out = []
    for count in ("3", "6"):
        recs = []
        for (sidx, draw), g in scores[scores.counts == count].groupby(["sidx", "draw"]):
            g = g.assign(tb=g.key.map(h32) * 1e-12).sort_values(["score", "tb"], ascending=False).reset_index(drop=True)
            recs.append({"sidx": sidx, "panel": pmap[sidx], "draw": int(draw),
                         "rank": int(g.index[g.key == truth[sidx]][0]) + 1, "n": len(g)})
        result = iso.summarize_iso(pd.DataFrame(recs), ranker, float(count), 5, tag="iso_v1.1_fold0")
        cov = coverage[coverage.index.str.split("_").str[1] == count]
        result["coverage_any_scored"] = float((cov.n_scored > 0).mean())
        result["coverage_all_obs_scored"] = float((cov.n_scored == cov.n_obs).mean())
        # The fine-tuned model supports both modes. Rank each draw again using only
        # its positive or negative spectra so the planned polarity breakdown is
        # measured without changing the combined primary metric.
        by_polarity = {}
        for label, score_col, n_col in (("POS", "score_pos", "n_scored_pos"),
                                        ("NEG", "score_neg", "n_scored_neg")):
            if score_col not in scores or n_col not in scores:
                continue
            recs_pol = []
            subset = scores[scores.counts == count]
            eligible = subset.groupby("qid")[n_col].max()
            eligible = set(eligible[eligible > 0].index)
            for (sidx, draw), g in subset[subset.qid.isin(eligible)].groupby(["sidx", "draw"]):
                g = g.assign(pol_score=g[score_col].fillna(-1.0), tb=g.key.map(h32) * 1e-12)
                g = g.sort_values(["pol_score", "tb"], ascending=False).reset_index(drop=True)
                recs_pol.append({"sidx": sidx, "panel": pmap[sidx], "draw": int(draw),
                                 "rank": int(g.index[g.key == truth[sidx]][0]) + 1, "n": len(g)})
            if recs_pol:
                pol_result = iso.summarize_iso(pd.DataFrame(recs_pol), ranker, float(count), 5,
                                               tag=f"iso_v1.1_fold0_{label.lower()}")
                by_polarity[label] = {k: v for k, v in pol_result.items()
                                      if k in ("ALL", "HOST", "EXT")}
        result["by_polarity"] = by_polarity
        out.append(result)
        print(json.dumps(result), flush=True)
    target = art / "manifests" / f"iso_{ranker.lower()}_v11.json"
    target.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
