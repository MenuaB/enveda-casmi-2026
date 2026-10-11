"""EXP018 A2: score P, F1, F3 on SHADOW, calibrate against the leaderboard, and measure what the Mirror adds.

    python analyze_a2.py --runs-dir D18/runs --out D18/eval/a2

Pre-registered readings (fixed before any SHADOW score existed):
  * Calibration PASSES iff the paired 95% bootstrap CI of (F1 - P) on all 1,200 SHADOW molecules is above zero. The public
    gap is +.040. The same contrast is also reported on the visible-test-like subset (adduct group != water-loss only), on S1
    and S2, and with a scaffold-cluster bootstrap; none of those changes the verdict, they qualify it.
  * (F3 - F1) is read on the Mirror-clean molecules (the Mirror was not trained on them). Mirror-seen molecules are reported
    next to it as a measure of the leak.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate as EV  # noqa: E402
import fusion_replay as FR  # noqa: E402

SYSTEMS = {"P": "shadow_p", "F1": "shadow_f1", "F3": "shadow_f3"}


def subsets(strata: pd.DataFrame) -> dict:
    """Named boolean masks aligned with strata.index (labels+strata frame)."""
    return {
        "mirror_clean": ~strata.mirror_seen,
        "mirror_seen": strata.mirror_seen,
        "visible_like(core+v7_other)": strata.adduct_group != "waterloss_only",
        "clean&visible_like": (~strata.mirror_seen) & (strata.adduct_group != "waterloss_only"),
        "clean&S1": (~strata.mirror_seen) & (strata.half == "S1"),
        "clean&S2": (~strata.mirror_seen) & (strata.half == "S2"),
        "clean&negative_mode(neg|both)": (~strata.mirror_seen) & (strata.polarity_stratum != "positive"),
        "clean&positive_only": (~strata.mirror_seen) & (strata.polarity_stratum == "positive"),
    }


def diff_rows(a: pd.DataFrame, b: pd.DataFrame, strata: pd.DataFrame, masks: dict, n: int, seed: int) -> pd.DataFrame:
    m = strata[["molecule_id", "scaffold"]].merge(a[["molecule_id", "rr"]].rename(columns={"rr": "a"}), on="molecule_id").merge(
        b[["molecule_id", "rr"]].rename(columns={"rr": "b"}), on="molecule_id")
    m = m.merge(strata.drop(columns=["scaffold"]), on="molecule_id")
    m["d"] = m.b - m.a
    sc = m.scaffold.fillna("").where(m.scaffold.fillna("") != "", "acyc:" + m.molecule_id)
    rows = []

    def add(axis, level, mask):
        sub = m[mask.to_numpy()]
        if not len(sub):
            return
        mol = EV.paired_bootstrap(sub.d.to_numpy(), None, n=n, seed=seed)
        clu = EV.paired_bootstrap(sub.d.to_numpy(), sc[mask.to_numpy()].to_numpy(), n=n, seed=seed)
        rows.append(dict(axis=axis, level=level, n=len(sub), mrr_a=float(sub.a.mean()), mrr_b=float(sub.b.mean()), diff=mol["mean"],
                         lo=mol["lo"], hi=mol["hi"], lo_cluster=clu["lo"], hi_cluster=clu["hi"], p_le_0=mol["p_le_0"]))

    add("all", "all", pd.Series(True, index=m.index))
    for ax in EV.STRATA_AXES:
        for lvl in sorted(m[ax].astype(str).unique()):
            add(ax, lvl, m[ax].astype(str) == lvl)
    full_masks = subsets(m)
    for name, mask in full_masks.items():
        add("subset", name, mask)
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, default=EV.D18 / "runs")
    ap.add_argument("--out", type=Path, default=EV.D18 / "eval/a2")
    ap.add_argument("--n-boot", type=int, default=10000)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    labels = EV.load_labels()
    kc = EV.KeyCache()
    lists, rrs, parity = {}, {}, {}
    for name, run in SYSTEMS.items():
        lists[name] = FR.read_submission(a.runs_dir / run / "submission.csv")
        rrs[name] = EV.per_molecule_rr(lists[name], labels, kc)
        rrs[name].to_parquet(a.out / f"rr_{name}.parquet", index=False)
        parity[name] = EV.official_parity(lists[name], labels)
        parity[name]["key_based_mrr"] = float(rrs[name].rr.mean())
        parity[name]["gap"] = parity[name]["official_mrr"] - parity[name]["key_based_mrr"]
    summary = {"molecules": int(len(labels)), "systems": {}}
    masks = subsets(labels)
    for name in SYSTEMS:
        r = rrs[name].merge(labels, on="molecule_id")
        summary["systems"][name] = {
            "mrr_all": float(r.rr.mean()), "top1_all": float(r.top1.mean()), "recall25_all": float((r["rank"].notna()).mean()),
            "mrr_clean": float(r.rr[~r.mirror_seen].mean()), "mrr_seen": float(r.rr[r.mirror_seen].mean()),
            "mrr_visible_like": float(r.rr[r.adduct_group != "waterloss_only"].mean()), "parity": parity[name],
        }
    tables = {}
    for tag, (x, y) in {"F1_minus_P": ("P", "F1"), "F3_minus_F1": ("F1", "F3"), "F3_minus_P": ("P", "F3")}.items():
        tables[tag] = diff_rows(rrs[x], rrs[y], labels, masks, a.n_boot, 18)
        tables[tag].to_csv(a.out / f"diff_{tag}.csv", index=False)
    allrow = tables["F1_minus_P"].query("axis=='all'").iloc[0]
    summary["calibration"] = {
        "F1_minus_P_all": {k: float(allrow[k]) for k in ("diff", "lo", "hi", "lo_cluster", "hi_cluster")},
        "public_gap": 0.040,
        "passes": bool(allrow["lo"] > 0),
        "passes_cluster_bootstrap": bool(allrow["lo_cluster"] > 0),
        "rule": "paired 95% CI of F1 - P on all SHADOW molecules above zero",
    }
    c = tables["F3_minus_F1"]
    cl = c.query("axis=='subset' and level=='mirror_clean'").iloc[0]
    se = c.query("axis=='subset' and level=='mirror_seen'").iloc[0]
    summary["mirror"] = {"clean": {k: float(cl[k]) for k in ("n", "diff", "lo", "hi", "lo_cluster", "hi_cluster")},
                         "seen": {k: float(se[k]) for k in ("n", "diff", "lo", "hi", "lo_cluster", "hi_cluster")}}
    (a.out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    pd.set_option("display.width", 200, "display.max_columns", 20)
    print(json.dumps(summary, indent=2, sort_keys=True))
    for tag, t in tables.items():
        print(f"\n== {tag}")
        print(t.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
