"""EXP018: where the truth is reachable, by SHADOW stratum: truth key present in the engine-1 base list, engine-2 list,
PubChem list and the final top-25 of a run (official identity). Reachability, not rank."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate as EV  # noqa: E402
import fusion_replay as FR  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--pc-deep", action="store_true", help="use pc_lists.json (deep list for G2J) instead of the dump's 25-long list")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    labels = EV.load_labels()
    kc = EV.KeyCache()
    sub = FR.read_submission(a.run / "submission.csv")
    post = FR.load_post_state(a.run, list(sub))
    pc = post.pc_pre
    if a.pc_deep:
        import json
        pc = json.load(open(a.run / "pc_lists.json"))
    allsm = set()
    for m in labels.molecule_id:
        allsm.update(post.base_pre.get(m, ([],))[0]); allsm.update(post.eng.get(m, {}).get("smiles", [])); allsm.update((pc.get(m) or {}).get("pc", [])); allsm.update(sub.get(m, []))
    kc.fill(allsm)
    rows = []
    for m, t in zip(labels.molecule_id, labels.truth_key):
        def has(lst):
            return int(any(kc[s] == t for s in lst))
        rows.append(dict(molecule_id=m, in_base25=has(post.base_pre.get(m, ([],))[0]), in_eng40=has(post.eng.get(m, {}).get("smiles", [])),
                         in_pc=has((pc.get(m) or {}).get("pc", [])), in_final25=has(sub.get(m, []))))
    df = pd.DataFrame(rows).merge(labels[["molecule_id", "stratum_truth", "adduct_group", "mirror_seen", "source"]], on="molecule_id")
    df["in_any_source"] = ((df.in_base25 + df.in_eng40 + df.in_pc) > 0).astype(int)
    out = pd.concat([df.groupby("stratum_truth")[["in_base25", "in_eng40", "in_pc", "in_any_source", "in_final25"]].mean().assign(n=df.groupby("stratum_truth").size()),
                     df.groupby("adduct_group")[["in_base25", "in_eng40", "in_pc", "in_any_source", "in_final25"]].mean().assign(n=df.groupby("adduct_group").size()),
                     df[["in_base25", "in_eng40", "in_pc", "in_any_source", "in_final25"]].mean().to_frame("ALL").T.assign(n=len(df))])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    out.round(4).to_csv(a.out)
    print(out.round(3).to_string())


if __name__ == "__main__":
    main()
