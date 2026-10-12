"""EXP019 driver: replay proofs, the A3 sanity check, the Part-B audit, R, U1/U1b and the half-C acceptance read. Rules: PREREG.md.

    run_audit.py proof            replay G1i and P from their own dumps; compare with the real submission.csv (exact) and G1_OBS with G1
    run_audit.py lists            replay every grid variant on the observation-stage scores; write lists (no labels)
    run_audit.py sanity           A3: F1 (replayed from P's dump) - P per stratum  [half-C read, ledgered: neither is a candidate]
    run_audit.py audit-T          Part B on half T: contrasts, classification, R  [writes manifests/audit_T.* and R.json]
    run_audit.py u1-T             U1 / U1b against G1 and against R on half T
    run_audit.py audit-C          Part B table on half C, read ONCE after R.json is committed  [ledgered]
    run_audit.py accept NAME      acceptance read of one candidate on half C, once  [ledgered]
Half-C cells are only computed through evaluate_bench's ledgered paths. Lists are saved under $D19/eval/lists/ and contain no label information.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bench_variants as BV  # noqa: E402
import evaluate_bench as EB  # noqa: E402

FR = BV.FR
REPO = EB.REPO
D19 = EB.D19
RUNS = D19 / "runs"
G1_RUN, P_RUN = RUNS / "bench_g1i", RUNS / "bench_p"
OBS = D19 / "obs"
EVAL = D19 / "eval"
LISTS = EVAL / "lists"
MAN = REPO / "experiments/exp019/manifests"


def sample_ids() -> list:
    return list(pd.read_csv(EB.BENCH / "sample_submission.csv").molecule_id.astype(str))


def load_scores() -> BV.Scores:
    te = pd.read_parquet(EB.BENCH / "test.parquet")
    return BV.Scores(te, OBS / "g1i_ice.json", OBS / "g1i_gl.json", OBS / "g1i_mirror.json")


def resolver(name: str, states: list) -> "FR.Resolver":
    R = FR.Resolver(D19 / f"cache/resolver_{name}.pkl")
    smiles = set()
    for st in states:
        for tup in st.base_pre.values():
            smiles.update(tup[0])
        for p in st.pc_pre.values():
            smiles.update(p.get("pc", []))
        for e in st.eng.values():
            smiles.update(e.get("smiles", []))
    R.prefill(sorted(smiles))
    R.save()
    return R


def save_lists(name: str, lists: dict) -> None:
    LISTS.mkdir(parents=True, exist_ok=True)
    (LISTS / f"{name}.json").write_text(json.dumps(lists))


def read_lists(name: str) -> dict:
    return json.loads((LISTS / f"{name}.json").read_text())


def labels_for(halves: tuple) -> pd.DataFrame:
    lab = EB.load_labels()
    return lab[lab.half.isin(halves)].reset_index(drop=True)


# ------------------------------------------------------------------------------------------------------------- proof
def cmd_proof(a) -> None:
    ids = sample_ids()
    out = {}
    cache_names = {"G1": "g1i", "P": "p"}
    for arm, run in (("G1", G1_RUN), ("P", P_RUN)):
        real = FR.read_submission(run / "submission.csv")
        raw = FR.load_state(run, "F3" if arm == "G1" else "P", ids)
        post = FR.load_post_state(run, ids)
        R = resolver(cache_names[arm], [raw])
        S = BV.settings() if arm == "G1" else FR.Settings.for_arm("P")
        final_raw, stats_raw, _ = FR.replay(raw, S, R)
        final_post, stats_post, _ = FR.replay(post, S, R, from_post=True)
        out[arm] = {"run": str(run), "molecules": len(ids), "from_raw_state": FR.compare(final_raw, real), "from_post_dump": FR.compare(final_post, real),
                    "settings": {k: v for k, v in S.__dict__.items() if k not in ("extras", "u2")}, "stats_raw": stats_raw}
        save_lists(f"native_{arm}", final_raw)
    out["exact"] = bool(all(out[k][v]["n_mismatched"] == 0 for k in ("G1", "P") for v in ("from_raw_state", "from_post_dump")))
    if (OBS / "g1i_mirror.json").exists():
        sc = load_scores()
        raw = FR.load_state(G1_RUN, "F3", ids)
        R = resolver("g1i", [raw])
        obs_lists, _, _ = FR.replay(BV.make_state(raw, sc, "mirror"), BV.settings(), R)
        real = FR.read_submission(G1_RUN / "submission.csv")
        out["G1_OBS_vs_G1_real"] = FR.compare(obs_lists, real)
        out["G1_OBS_vs_G1_real"]["top1_different"] = int(sum(obs_lists[m][:1] != real[m][:1] for m in real))
        out["obs_coverage_spectra"] = sc.coverage
        save_lists("G1_OBS", obs_lists)
    (MAN / "replay_proof_bench.json").write_text(json.dumps(out, indent=2, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: (v if k in ("exact",) else {kk: vv for kk, vv in v.items() if kk in ("from_raw_state", "from_post_dump", "n_mismatched", "molecules", "exact", "top1_different")}) for k, v in out.items() if k != "obs_coverage_spectra"}, indent=1, default=str)[:3000])
    if not out["exact"]:
        sys.exit("replay is NOT exact: do not use BENCH for selection until this is resolved")


# ------------------------------------------------------------------------------------------------------------- lists
def cmd_lists(a) -> None:
    ids = sample_ids()
    sc = load_scores()
    raw = FR.load_state(G1_RUN, "F3", ids)
    praw = FR.load_state(P_RUN, "P", ids)
    R = resolver("g1i", [raw])
    Rp = resolver("p", [praw])
    stats = {}
    for name, (comp, kind, over, mode) in BV.GRID.items():
        t0 = time.time()
        lists, st, _ = FR.replay(BV.make_state(raw, sc, mode), BV.settings(over), R)
        save_lists(name, lists)
        stats[name] = {"component": comp, "kind": kind, "overrides": over, "gl_mode": mode, "stats": st, "secs": round(time.time() - t0, 1)}
        print(name, stats[name]["secs"], flush=True)
    f1, st, _ = FR.replay(praw, FR.Settings.for_arm("F1"), Rp)
    save_lists("F1_from_P", f1)
    stats["F1_from_P"] = {"stats": st}
    (EVAL / "grid_stats.json").write_text(json.dumps(stats, indent=1, sort_keys=True, default=str) + "\n")


# ------------------------------------------------------------------------------------------------------------- sanity
def cmd_sanity(a) -> None:
    labels = EB.load_labels()
    kc = EB.key_cache()
    f1, p = read_lists("F1_from_P"), read_lists("native_P")
    rr_f1, rr_p = EB.per_molecule_rr(f1, labels, kc), EB.per_molecule_rr(p, labels, kc)
    tab = EB.contrast(rr_p, rr_f1, labels, halves=("T", "C", "all"), candidate="sanity_F1_minus_P", purpose="A3 sanity check")
    pd.set_option("display.width", 220)
    print(tab.round(4).to_string())
    failed = bool(tab[tab.half == "all"].harm.any())
    out = {"table": tab.to_dict("records"), "harm_in_any_stratum_all_molecules": failed, "rule": "fails iff F1 - P has molecule-level CI upper bound < 0 in any stratum (all molecules)"}
    (MAN / "sanity_a3.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    tab.to_csv(MAN / "sanity_a3.csv", index=False)
    print("SANITY CHECK", "FAILED" if failed else "passed")


# ------------------------------------------------------------------------------------------------------------- audit (T)
def classify(tab_by_variant: dict) -> dict:
    """Component classification from the removal variants' half-T contrasts (variant - G1_OBS). See PREREG.md."""
    out = {}
    for name, (comp, kind, _, _) in BV.GRID.items():
        if kind not in ("removal", "removal_ours", "addition"):
            continue
        t = tab_by_variant[name]
        t = t[t.subset == ""] if "subset" in t else t
        hurts = [r.stratum for r in t.itertuples() if r.n and r.benefit]    # removing it significantly RAISES the stratum (cluster CI)
        helps = [r.stratum for r in t.itertuples() if r.n and r.harm]       # removing it significantly LOWERS the stratum (molecule CI)
        cls = "mixed" if (hurts and helps) else "harmful" if hurts else "supported" if helps else "neutral"
        changed = int(t.changed.sum()) if "changed" in t else 0
        if changed == 0:
            cls = "untestable: exact no-op on BENCH (changes no list)"
        out[name] = {"component": comp, "kind": kind, "class": cls, "removal_helps_strata": hurts, "removal_hurts_strata": helps, "lists_changed_T": changed}
    return out


def cmd_audit_t(a) -> None:
    lab = labels_for(("T",))
    kc = EB.key_cache()
    base = EB.per_molecule_rr(read_lists("G1"), lab, kc)
    tabs, mrr = {}, {}
    for name in BV.GRID:
        if name == "G1":
            continue
        rr = EB.per_molecule_rr(read_lists(name), lab, kc)
        tabs[name] = EB.contrast(base, rr, lab, halves=("T",))
        mrr[name] = EB.mrr_by_cell(rr, lab, halves=("T",))
    tab = pd.concat([t.assign(variant=n, component=BV.GRID[n][0], kind=BV.GRID[n][1]) for n, t in tabs.items()])
    tab.to_csv(MAN / "audit_T.csv", index=False)
    cls = classify(tabs)
    removable = {n: c for n, c in cls.items() if BV.GRID[n][1] == "removal"}
    harmful = sorted(n for n, c in removable.items() if c["class"] == "harmful")
    R_over = {}
    for n in harmful:
        R_over.update(BV.GRID[n][2])
    rdef = {"defined_on": "half T only", "rule": "G1 minus every borrowed component classified harmful (removal variants only)", "removed_variants": harmful,
            "overrides_on_G1": R_over, "classification": cls}
    (MAN / "audit_T.json").write_text(json.dumps({"classification": cls, "base_mrr_T": EB.mrr_by_cell(base, lab, halves=("T",)).to_dict("records")}, indent=1, sort_keys=True, default=str) + "\n")
    (MAN / "R.json").write_text(json.dumps(rdef, indent=1, sort_keys=True, default=str) + "\n")
    pd.set_option("display.width", 250)
    print(EB.mrr_by_cell(base, lab, halves=("T",)).round(4).to_string())
    for n, c in cls.items():
        print(f"{n:28s} {c['class']:55s} helps={c['removal_hurts_strata']} hurts={c['removal_helps_strata']} changed={c['lists_changed_T']}")
    print("R removes:", harmful, "->", R_over)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["proof", "lists", "sanity", "audit-T", "u1-T", "audit-C", "accept"])
    ap.add_argument("name", nargs="?")
    a = ap.parse_args()
    {"proof": cmd_proof, "lists": cmd_lists, "sanity": cmd_sanity, "audit-T": cmd_audit_t}[a.cmd](a)


if __name__ == "__main__":
    main()
