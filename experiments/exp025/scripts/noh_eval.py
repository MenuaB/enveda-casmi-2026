"""EXP025 Part C: paired BENCH evaluation of NOH variants against B0 (labels used for evaluation only).

    noh_eval.py REPLAY_DIR OUT_DIR --labels L1,L2 --half T [--candidate NAME --purpose WHY]   half T is free; half C needs --candidate/--purpose and is ledgered once
Reports per label: rows changed, HAS_H rows byte-unchanged (asserted), paired MRR contrasts vs B0 on the NO_H groups, the combined NH4_WL + NEG_ONLY population, the strata and every adduct
group, molecule-level CI ("significantly worse" = upper bound < 0) and scaffold-cluster CI ("significantly better" = lower bound > 0).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import part_c as PC  # noqa: E402

EB, EV = PC.EB, PC.EV
LEDGER = REPO / "experiments/exp025/manifests/c_ledger.jsonl"
EB.C_LEDGER = LEDGER


def groups_of(labels: pd.DataFrame) -> dict:
    return {"NH4_WL": labels.group == "NH4_WL", "NEG_ONLY": labels.group == "NEG_ONLY", "OTHER": labels.group == "OTHER", "NO_H": labels.group != "HAS_H",
            "NH4_WL+NEG_ONLY": labels.group.isin(["NH4_WL", "NEG_ONLY"]), "HAS_H": labels.group == "HAS_H"}


def adduct_sets(labels: pd.DataFrame) -> dict:
    out = {}
    for name in ("[M+NH4]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M+Na]+", "[M+K]+", "[M-H]-", "[M+Cl]-", "[M-H2O-H]-", "[M+CH2O2-H]-"):
        out[f"has {name}"] = labels.adducts.fillna("").map(lambda s: name in s.split("|"))
    return out


def evaluate(replay: Path, labels_list: list, half: str, n_boot: int, ref_label: str = "B0", clean_only: bool = False) -> dict:
    labels = PC.add_groups(EB.load_labels())
    labels = labels[labels.half == half]
    if clean_only:      # Mirror-clean molecules only (the rule population for anything that touches the forward-model slot)
        labels = labels[labels.population_clean]
    labels = labels.reset_index(drop=True)
    kc = EB.key_cache()
    arms = {}
    for lab in [ref_label] + labels_list:
        sub = pd.read_csv(replay / f"submission_{lab}.csv", dtype=str, keep_default_na=False)
        arms[lab] = {r.molecule_id: [s for s in r.smiles.split(";") if s] for r in sub.itertuples(index=False)}
    rr = {lab: EB.per_molecule_rr(lists, labels, kc) for lab, lists in arms.items()}
    result = {}
    for lab in labels_list:
        m = labels[["molecule_id", "group", "stratum", "scaffold", "adducts"]].merge(rr[ref_label][["molecule_id", "rr"]].rename(columns={"rr": "rr_a"}), on="molecule_id").merge(
            rr[lab][["molecule_id", "rr"]].rename(columns={"rr": "rr_b"}), on="molecule_id")
        m["d"] = m.rr_b - m.rr_a
        has_h = labels.group == "HAS_H"
        unchanged = all(arms[lab][mid] == arms[ref_label][mid] for mid in labels.molecule_id[has_h])
        rows = []

        def cell(kind, name, mask):
            s = m[mask.to_numpy()] if hasattr(mask, "to_numpy") else m[mask]
            if len(s) == 0:
                rows.append(dict(kind=kind, name=name, n=0))
                return
            mol = EV.paired_bootstrap(s.d.to_numpy(), None, n=n_boot, seed=25)
            clu = EV.paired_bootstrap(s.d.to_numpy(), PC.cluster_ids(s), n=n_boot, seed=25) if len(s) > 1 else mol
            rows.append(dict(kind=kind, name=name, n=int(len(s)), mrr_b0=float(s.rr_a.mean()), mrr_fix=float(s.rr_b.mean()), diff=float(s.d.mean()), lo_mol=mol["lo"], hi_mol=mol["hi"],
                             lo_clu=clu["lo"], hi_clu=clu["hi"], harm=bool(mol["hi"] < 0), benefit=bool(clu["lo"] > 0), changed=int((s.d != 0).sum()), top1_b0=float((s.rr_a == 1).mean()), top1_fix=float((s.rr_b == 1).mean())))

        cell("all", "ALL", pd.Series(True, index=m.index))
        for name, mask in groups_of(m).items():
            cell("group", name, mask)
        for s in PC.STRATA:
            cell("stratum", s, m.stratum == s)
            cell("stratum_noh", s + "|NO_H", (m.stratum == s) & (m.group != "HAS_H"))
        for name, mask in adduct_sets(m).items():
            cell("adduct", name, mask)
        table = pd.DataFrame(rows)
        result[lab] = dict(half=half, has_h_rows_unchanged=bool(unchanged), rows_changed=int(sum(arms[lab][mid] != arms[ref_label][mid] for mid in labels.molecule_id)), table=table)
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("replay", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--half", required=True, choices=("T", "C"))
    ap.add_argument("--candidate", default=None)
    ap.add_argument("--purpose", default=None)
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--pops", default="all", help="comma list of populations to evaluate in ONE call (one ledger entry for half C): all, clean")
    a = ap.parse_args()
    labs = a.labels.split(",")
    if a.half == "C":
        if not a.candidate or not a.purpose:
            sys.exit("a half-C read needs --candidate and --purpose (ledgered once per candidate)")
        for lab in labs:
            if EB.c_reads(a.candidate, a.purpose) > 0:
                sys.exit(f"half C already read for {a.candidate} / {a.purpose}")
        EB.log_c_read(a.candidate, a.purpose, {"halves": ["C"], "labels": labs, "replay": str(a.replay)})
    a.out.mkdir(parents=True, exist_ok=True)
    summary = {}
    for pop in a.pops.split(","):
        res = evaluate(a.replay, labs, a.half, a.n, clean_only=(pop == "clean"))
        for lab, r in res.items():
            r["table"].to_csv(a.out / f"eval_{lab}_{a.half}_{pop}.csv", index=False)
            t = r["table"]
            pick = lambda kind, name: t[(t.kind == kind) & (t.name == name)].iloc[0].to_dict()
            summary[f"{lab}|{pop}"] = dict(half=a.half, population=pop, has_h_rows_unchanged=r["has_h_rows_unchanged"], rows_changed=r["rows_changed"], all=pick("all", "ALL"), combined=pick("group", "NH4_WL+NEG_ONLY"),
                                           no_h=pick("group", "NO_H"), nh4_wl=pick("group", "NH4_WL"), neg_only=pick("group", "NEG_ONLY"), other=pick("group", "OTHER"),
                                           any_harm=[f"{x.kind}:{x.name}" for x in t.itertuples() if getattr(x, "harm", False) and x.n >= 8])
            s_ = summary[f"{lab}|{pop}"]
            print(lab, a.half, pop, {k: (round(v["diff"], 4), round(v["lo_mol"], 4), round(v["hi_mol"], 4), round(v["lo_clu"], 4), v["n"], v["changed"]) for k, v in s_.items() if isinstance(v, dict) and "diff" in v},
                  "HAS_H unchanged", r["has_h_rows_unchanged"], "harm", s_["any_harm"], flush=True)
    (a.out / f"summary_{a.half}.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
