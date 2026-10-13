"""EXP020 acceptance read on half C: ONE read per candidate, ledgered (manifests/c_ledger.jsonl) before the numbers exist. Rules: manifests/frozen_C_integration.json.

    python c8_accept.py MF|FP

Candidate lists are replayed exactly like on half T (replay20 on EXP019's G1i dump + observation-stage scores; the Mirror-first lists come from the half-C Mirror scores `mirror_C500`).
Population for the rule: Mirror-clean molecules; companions: all molecules and Mirror-seen molecules (reported separately). Reference R = EXP019's R replayed on the same scores.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_exp020 as EV  # noqa: E402
import integrate as INT  # noqa: E402
import mf_lists as MFL  # noqa: E402
import state20 as S20  # noqa: E402

REPO = HERE.parents[2]
MAN = REPO / "experiments/exp020/manifests"
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
FROZEN = json.loads((MAN / "frozen_C_integration.json").read_text())
FROZEN_T = json.loads((MAN / "frozen_T.json").read_text())
A, B_ = FROZEN_T["part_B"]["combination"]["a"], FROZEN_T["part_B"]["combination"]["b"]
N, X = FROZEN_T["part_B"]["preselection"]["N_max"], FROZEN_T["part_B"]["preselection"]["X"]
MAX_SP = 4


def recall25(rr: pd.DataFrame, pop: pd.DataFrame) -> pd.DataFrame:
    m = pop[["molecule_id", "stratum"]].merge(rr[["molecule_id", "rank"]], on="molecule_id")
    return m.groupby("stratum")["rank"].apply(lambda r: float(r.notna().mean())).rename("recall25")


def main(name: str, dry_t: bool = False) -> None:
    if name not in FROZEN["candidates_read_on_C"]:
        raise SystemExit(f"unknown candidate {name}")
    if not dry_t and EV.c_reads(name, "acceptance") >= 1:
        raise SystemExit(f"candidate {name} was already read on half C once (manifests/c_ledger.jsonl); one acceptance read per candidate")
    spec = FROZEN["candidates_read_on_C"][name]
    ids, sc, raw, state = S20.load()
    lab = EV.load_labels()
    half = "T" if dry_t else "C"                                 # --dry-T: the same code path on half T (no ledger entry), to catch bugs before the single half-C read
    labC = lab[lab.half == half].reset_index(drop=True)          # labels are read here only to define strata / population (truth columns are used by per_molecule_rr below)
    agg = "mean" if spec["forward"] else "nofwd"
    mf = MFL.mf_state("mirror_T10k" if dry_t else "mirror_C500", labC.molecule_id.tolist(), A, B_, agg, N, X, MAX_SP)
    pm = [m for m in labC.molecule_id if m in mf]
    smiles = {s for v in mf.values() for s in v["all"]["smiles"] + v["nonpool"]["smiles"]}
    R = S20.resolver(extra_smiles=smiles)
    only = {m for m in pm if state.base_pre[m][2] < spec["lib_tau"]}
    base = INT.base_lists(state, R, pm)
    cand = INT.run_i2(state, R, mf, spec["w3"], spec["k"], only=only, mids=pm)[0]
    kc = EV.key_cache()
    kc.fill({s for L in list(base.values()) + list(cand.values()) for s in L})
    pop_all = labC[labC.molecule_id.isin(pm)].reset_index(drop=True)
    pop_clean = pop_all[~pop_all.mirror_seen].reset_index(drop=True)
    pop_seen = pop_all[pop_all.mirror_seen].reset_index(drop=True)
    out = {"candidate": name, "spec": spec, "n_molecules_scored": len(pm), "applied_to_molecules": len(only)}
    tabs = {}
    for label, pop in (("clean", pop_clean), ("all", pop_all), ("seen", pop_seen)):
        rr_r, rr_c = EV.per_molecule_rr(base, pop, kc), EV.per_molecule_rr(cand, pop, kc)
        purpose = "acceptance" if label == "clean" else f"acceptance (companion population: {label})"
        t = EV.contrast(rr_r, rr_c, pop, halves=(half,), candidate=name, purpose=purpose) if not dry_t else EV.contrast(rr_r, rr_c, pop, halves=("T",))
        rec_r, rec_c = recall25(rr_r, pop), recall25(rr_c, pop)
        t["recall25_a"] = t.stratum.map(rec_r); t["recall25_b"] = t.stratum.map(rec_c)
        tabs[label] = t
        out[f"table_{label}"] = t.to_dict("records")
    t = tabs["clean"]
    rows = t[t.n > 0].set_index("stratum")
    pub = rows.loc["PUBCHEM"]
    rule1 = bool(pub["diff"] >= 0.02 and pub.lo_mol > 0 and pub.lo_clu > 0 and pub.recall25_b > pub.recall25_a)
    harm = sorted(rows[rows.harm].index.tolist())
    lib = rows.loc["LIB"]["diff"] if "LIB" in rows.index else 0.0
    out["verdict"] = {"rule1_pubchem_gain_ge_.02_ci_above_0_recall25_higher": rule1, "pubchem": {k: float(pub[k]) for k in ("n", "mrr_a", "mrr_b", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "recall25_a", "recall25_b")},
                      "rule2_no_stratum_harm": not harm, "harm_strata": harm, "rule3_lib_ge_-.005": bool(lib >= -0.005), "lib_diff": float(lib),
                      "rule4_mechanism": "written by hand in docs/FINAL_CANDIDATES.md (never automatic)", "numeric_rules_pass": bool(rule1 and not harm and lib >= -0.005)}
    if dry_t:
        print("DRY RUN on half T (no ledger, nothing written)")
    else:
        (MAN / f"accept_{name}.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    pd.set_option("display.width", 250)
    for label, tt in tabs.items():
        print(f"== {name}: population {label}")
        if (tt.n > 0).any():
            print(tt[tt.n > 0][["stratum", "n", "mrr_a", "mrr_b", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "recall25_a", "recall25_b", "changed", "harm", "benefit"]].round(4).to_string(index=False))
        else:
            print("(no molecules in this population)")
    print(json.dumps(out["verdict"], indent=1))


if __name__ == "__main__":
    main(sys.argv[1], "--dry-T" in sys.argv)
