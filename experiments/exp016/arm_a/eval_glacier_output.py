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
        out.append(result)
        print(json.dumps(result), flush=True)
    target = art / "manifests" / f"iso_{ranker.lower()}_v11.json"
    target.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()

