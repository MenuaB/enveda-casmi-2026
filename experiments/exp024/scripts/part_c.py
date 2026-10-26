"""EXP024 Part C: paired BENCH v1 contrasts of the arms (B1 / B2 / Mirror-weight variants vs B0) per stratum and per adduct group.

Inputs: a BX run directory holding `submission_<LABEL>.csv` for every label (B0, B1, B2, B1W05, B1W20) and the per-arm audit files.
Labels are read only here (BENCH v1 labels.parquet via the EXP019 evaluator); every pipeline run saw the unlabeled test.parquet only.

Adduct groups (from the molecule's own adduct set, `strata.adducts`):
    HAS_H     the molecule has an [M+H]+ spectrum (the H1 run scores it; B1/B2 must leave it alone)
    NH4_WL    no [M+H]+, positive mode, with [M+NH4]+ / [M-H2O+H]+ / [M-2H2O+H]+ (the N1 proxy molecules, plus [M-2H2O+H]+-only ones)
    NEG_ONLY  no [M+H]+, negative mode only
    OTHER     the rest (no [M+H]+: [M+Na]+, [M+K]+, [M]+, mixed polarity without NH4 / water loss)
Populations: ALL, CLEAN (molecules whose structure the Mirror was not fine-tuned on: the rule population for anything touching the forward-model slot,
EXP019 PREREG), SEEN.

Contrast = arm_b - arm_a in reciprocal rank per molecule; CIs: molecule-level percentile bootstrap (harm = upper bound < 0) and scaffold-cluster bootstrap
(benefit = lower bound > 0), 10,000 resamples, as in EXP019. Reads that touch half C are ledgered once per candidate (experiments/exp019/manifests/c_ledger.jsonl).

    part_c.py RUN_DIR OUT_DIR [--labels B0,B1,B2,B1W05,B1W20]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp018/replay"))
sys.path.insert(0, str(REPO / "experiments/exp019/replay"))
import evaluate as EV  # noqa: E402
import evaluate_bench as EB  # noqa: E402

TRAINED = ("[M+Na]+", "[M+K]+", "[M+NH4]+", "[M-H2O+H]+", "[M]+", "[M-H]-", "[M+Cl]-")
GROUPS = ("HAS_H", "NH4_WL", "NEG_ONLY", "OTHER")
STRATA = ("LIB", "POOL", "PUBCHEM", "ABSENT")
CONTRASTS = (("B0", "B1"), ("B0", "B2"), ("B1", "B2"), ("B1", "B1W05"), ("B1", "B1W20"), ("B0", "B1W05"), ("B0", "B1W20"))
SEED = 24


def add_groups(df: pd.DataFrame) -> pd.DataFrame:
    adducts = df.adducts.fillna("").map(lambda s: [a for a in s.split("|") if a])
    has_h = adducts.map(lambda a: "[M+H]+" in a)
    neg_only = df.polarity_stratum.eq("negative")
    nh4wl = adducts.map(lambda a: any(x in a for x in ("[M+NH4]+", "[M-H2O+H]+", "[M-2H2O+H]+")))
    group = np.where(has_h, "HAS_H", np.where(neg_only, "NEG_ONLY", np.where(nh4wl, "NH4_WL", "OTHER")))
    out = df.copy()
    out["group"] = group
    out["mirror_covered"] = adducts.map(lambda a: any(x in TRAINED for x in a))
    out["population_clean"] = ~out.mirror_seen.fillna(False).astype(bool)
    return out


def cluster_ids(sub: pd.DataFrame) -> np.ndarray:
    scaf = sub.scaffold.fillna("")
    return scaf.where(scaf != "", "acyc:" + sub.molecule_id).to_numpy()


def cell(rows: list, tag: dict, sub: pd.DataFrame, n: int) -> None:
    if len(sub) == 0:
        rows.append(dict(**tag, n=0))
        return
    mol = EV.paired_bootstrap(sub.d.to_numpy(), None, n=n, seed=SEED)
    clu = EV.paired_bootstrap(sub.d.to_numpy(), cluster_ids(sub), n=n, seed=SEED) if len(sub) > 1 else mol
    rows.append(dict(**tag, n=int(len(sub)), mrr_a=float(sub.rr_a.mean()), mrr_b=float(sub.rr_b.mean()), diff=float(sub.d.mean()),
                     lo_mol=mol["lo"], hi_mol=mol["hi"], lo_clu=clu["lo"], hi_clu=clu["hi"], harm=bool(mol["hi"] < 0), benefit=bool(clu["lo"] > 0),
                     top1_a=float((sub.rr_a == 1).mean()), top1_b=float((sub.rr_b == 1).mean()), changed=int((sub.d != 0).sum())))


def contrast_tables(a: pd.DataFrame, b: pd.DataFrame, labels: pd.DataFrame, n: int = 10000) -> pd.DataFrame:
    m = labels.merge(a[["molecule_id", "rr"]].rename(columns={"rr": "rr_a"}), on="molecule_id").merge(
        b[["molecule_id", "rr"]].rename(columns={"rr": "rr_b"}), on="molecule_id")
    m["d"] = m.rr_b - m.rr_a
    rows: list = []
    for pop, mask in (("ALL", np.ones(len(m), bool)), ("CLEAN", m.population_clean.to_numpy()), ("SEEN", ~m.population_clean.to_numpy())):
        p = m[mask]
        cell(rows, dict(population=pop, axis="all", level="all"), p, n)
        for s in STRATA:
            cell(rows, dict(population=pop, axis="stratum", level=s), p[p.stratum == s], n)
        for g in GROUPS:
            cell(rows, dict(population=pop, axis="group", level=g), p[p.group == g], n)
        cell(rows, dict(population=pop, axis="group", level="NO_H"), p[p.group != "HAS_H"], n)
        cell(rows, dict(population=pop, axis="mirror_covered", level="covered_no_H"), p[(p.group != "HAS_H") & p.mirror_covered], n)
        for s in STRATA:
            for g in GROUPS:
                sub = p[(p.stratum == s) & (p.group == g)]
                if len(sub) >= 8:
                    cell(rows, dict(population=pop, axis="stratum_x_group", level=f"{s}|{g}"), sub, n)
    return pd.DataFrame(rows)


def to_md(df: pd.DataFrame) -> str:
    """Markdown table without the optional `tabulate` dependency."""
    cols = list(df.columns)
    fmt = lambda v: ("" if v != v else f"{v:.4f}") if isinstance(v, (float, np.floating)) else str(v)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--labels", default="B0,B1,B2,B1W05,B1W20")
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--ledger-reads", action="store_true", help="append the half-C ledger rows for these candidates (once)")
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    labels = add_groups(EB.load_labels())
    kc = EB.key_cache()
    arms = {}
    for lab in a.labels.split(","):
        sub = pd.read_csv(a.run_dir / f"submission_{lab}.csv", dtype=str, keep_default_na=False)
        arms[lab] = {r.molecule_id: [s for s in r.smiles.split(";") if s] for r in sub.itertuples(index=False)}
    rr = {lab: EB.per_molecule_rr(lists, labels, kc) for lab, lists in arms.items()}
    summary = {"n_molecules": int(len(labels)), "groups": labels.group.value_counts().to_dict(),
               "mirror_covered_no_H": int(((labels.group != "HAS_H") & labels.mirror_covered).sum()),
               "mrr": {lab: float(r.rr.mean()) for lab, r in rr.items()}, "top1": {lab: float((r.rr == 1).mean()) for lab, r in rr.items()}}
    try:
        summary["official_parity_B0"] = EV.official_parity(arms["B0"], labels)
        summary["official_parity_B0"]["own_mrr"] = float(rr["B0"].rr.mean())
    except Exception as e:  # official scorer needs its own env; report, do not fail
        summary["official_parity_B0"] = f"unavailable: {e!r}"[:200]
    if a.ledger_reads:
        for lab in arms:
            if lab != "B0" and EB.c_reads(lab, "exp024 part C all-halves") == 0:
                EB.log_c_read(lab, "exp024 part C all-halves", {"halves": ["T", "C"], "kind": "contrast"})
    tables = {}
    for base, cand in CONTRASTS:
        if base in rr and cand in rr:
            t = contrast_tables(rr[base], rr[cand], labels, a.n)
            tables[f"{cand}-{base}"] = t
            t.to_csv(a.out_dir / f"contrast_{cand}_minus_{base}.csv", index=False)
    # rule-2 mechanism checks (B1 / B2 vs B0), on CLEAN and ALL
    checks = {}
    for cand in ("B1", "B2"):
        t = tables.get(f"{cand}-B0")
        if t is None:
            continue
        res = {}
        for pop in ("CLEAN", "ALL"):
            s = t[t.population == pop]
            strata = s[(s.axis == "stratum") & s.level.isin(["LIB", "POOL", "PUBCHEM"])]
            groups = s[(s.axis == "group") & s.level.isin(GROUPS)]
            noh = groups[groups.level != "HAS_H"]
            res[pop] = {
                "any_stratum_significantly_worse": bool(strata.harm.fillna(False).any()),
                "any_group_significantly_worse": bool(groups.harm.fillna(False).any()),
                "no_H_groups_point_estimates": {r.level: (float(r["diff"]) if r.n else None) for _, r in noh.iterrows()},
                "no_H_groups_all_nonneg": bool(all((r["diff"] >= 0) for _, r in noh.iterrows() if r.n)),
                "HAS_H_changed": int(groups[groups.level == "HAS_H"].changed.sum()),
                "no_H_pooled": {k: (float(v) if v == v else None) for k, v in s[(s.axis == "group") & (s.level == "NO_H")].iloc[0][["diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu"]].items()}
                if len(s[(s.axis == "group") & (s.level == "NO_H")]) else None,
            }
        checks[cand] = res
    out = {"summary": summary, "rule2_mechanism_checks": checks}
    (a.out_dir / "part_c_summary.json").write_text(json.dumps(out, indent=2, default=str) + "\n")

    def md(t: pd.DataFrame, pop: str, axes: tuple) -> str:
        s = t[(t.population == pop) & t.axis.isin(axes)][["axis", "level", "n", "mrr_a", "mrr_b", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "changed", "harm", "benefit"]]
        return to_md(s)

    with open(a.out_dir / "PART_C_TABLES.md", "w") as f:
        f.write("# EXP024 Part C: paired BENCH v1 contrasts\n\n")
        f.write(f"Molecules {summary['n_molecules']}; groups {summary['groups']}; Mirror-covered no-[M+H]+ molecules {summary['mirror_covered_no_H']}.\n\n")
        f.write(f"MRR: {json.dumps({k: round(v, 4) for k, v in summary['mrr'].items()})}; top-1: {json.dumps({k: round(v, 4) for k, v in summary['top1'].items()})}\n\n")
        for name, t in tables.items():
            for pop in ("CLEAN", "ALL", "SEEN"):
                f.write(f"## {name}, population {pop}\n\n")
                f.write(md(t, pop, ("all", "stratum", "group", "mirror_covered")) + "\n\n")
                f.write(f"<details><summary>stratum x group cells ({pop})</summary>\n\n" + md(t, pop, ("stratum_x_group",)) + "\n\n</details>\n\n")
    print(json.dumps(out, indent=2, default=str)[:6000])


if __name__ == "__main__":
    main()
