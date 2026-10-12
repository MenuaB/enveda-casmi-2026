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


def shard_job_is_primary() -> bool:
    import os
    return os.environ.get("EXP019_SHARD_SECONDARY") != "1"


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
    n0 = len(R.score_key)
    R.prefill(sorted(smiles))
    if len(R.score_key) != n0 and shard_job_is_primary():  # concurrent jobs must not race on the cache file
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
        state = json.loads((run / "run_state.json").read_text()) if (run / "run_state.json").exists() else {}
        if state.get("status") != "complete":
            out[arm] = {"run": str(run), "status": "run not complete: skipped"}
            continue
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
    out["exact"] = bool(all(out[k][v]["n_mismatched"] == 0 for k in ("G1", "P") if "from_raw_state" in out[k] for v in ("from_raw_state", "from_post_dump")))
    if all((OBS / n).exists() for n in ("g1i_ice.json", "g1i_gl.json", "g1i_mirror.json")):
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
    R = resolver("g1i", [raw])
    stats = {}
    shard = tuple(int(x) for x in a.name.split("/")) if a.name else (0, 1)  # "k/n": this job replays variants i with i % n == k
    for i, (name, (comp, kind, over, mode)) in enumerate(BV.GRID.items()):
        if i % shard[1] != shard[0]:
            continue
        t0 = time.time()
        lists, st, _ = FR.replay(BV.make_state(raw, sc, mode), BV.settings(over), R)
        save_lists(name, lists)
        stats[name] = {"component": comp, "kind": kind, "overrides": over, "gl_mode": mode, "stats": st, "secs": round(time.time() - t0, 1)}
        if name == "G1":  # G1 replayed on the observation-stage scores vs the REAL G1 output (differences = score noise between two GPU runs)
            real = FR.read_submission(G1_RUN / "submission.csv")
            cmp_ = FR.compare(lists, real)
            cmp_["top1_different"] = int(sum(lists[m][:1] != real[m][:1] for m in real))
            cmp_["spectrum_coverage"] = sc.coverage
            (MAN / "replay_obs_vs_real_g1.json").write_text(json.dumps(cmp_, indent=2, sort_keys=True, default=str) + "\n")
        print(name, stats[name]["secs"], flush=True)
    EVAL.mkdir(parents=True, exist_ok=True)
    (EVAL / f"grid_stats_{shard[0]}of{shard[1]}.json").write_text(json.dumps(stats, indent=1, sort_keys=True, default=str) + "\n")


def cmd_lists_f1(a) -> None:
    """F1 replayed from P's pre-rerank dump (no observation scores needed): the A3 sanity arm."""
    ids = sample_ids()
    praw = FR.load_state(P_RUN, "P", ids)
    Rp = resolver("p", [praw])
    f1, st, _ = FR.replay(praw, FR.Settings.for_arm("F1"), Rp)
    save_lists("F1_from_P", f1)
    print("F1_from_P", st["stage3"])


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
        if kind == "addition":  # the variant ADDS a component G1 leaves off: "helps" = adding it lowers a stratum (G1's off setting is supported)
            cls = {"mixed": "mixed", "harmful": "adding it helps (G1's off setting hurts)", "supported": "adding it hurts (G1's off setting supported)", "neutral": "neutral"}[cls]
        changed = int(t.changed.sum()) if "changed" in t else 0
        if changed == 0:
            cls = "untestable: exact no-op on BENCH half T (changes no list)"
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
    # diagnostic: the REAL G1 output (native scores, partial coverage) against G1 replayed on the observation scores (full coverage), half T
    rr_native = EB.per_molecule_rr(read_lists("native_G1"), lab, kc)
    tabs["native_G1_vs_G1_OBS"] = EB.contrast(base, rr_native, lab, halves=("T",))
    mrr["native_G1"] = EB.mrr_by_cell(rr_native, lab, halves=("T",))
    tab = pd.concat([t.assign(variant=n, component=BV.GRID.get(n, ("diagnostic", "diagnostic"))[0], kind=BV.GRID.get(n, ("diagnostic", "diagnostic"))[1]) for n, t in tabs.items()])
    tab.to_csv(MAN / "audit_T.csv", index=False)
    cls = classify({k: v for k, v in tabs.items() if k in BV.GRID})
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
    print("== native G1 minus G1_OBS (half T)")
    print(tabs["native_G1_vs_G1_OBS"][["stratum", "n", "mrr_a", "mrr_b", "diff", "lo_mol", "hi_mol", "changed"]].round(4).to_string(index=False))
    print("== all variants, half T: variant - G1_OBS")
    pd.set_option("display.max_rows", 400)
    tt = tab[(tab.n > 0) & (tab.stratum != "ABSENT")]
    print(tt[["variant", "stratum", "n", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "harm", "benefit", "changed"]].round(4).to_string(index=False))


# ------------------------------------------------------------------------------------------------------- candidates
def candidate_defs() -> dict:
    """name -> (overrides on G1, gl_mode, touches_forward_slot). R comes from R.json (frozen from half T before anything is read on C)."""
    r = json.loads((MAN / "R.json").read_text())["overrides_on_G1"]
    return {"G1": ({}, "mirror", False), "R": (dict(r), "mirror", False),
            "R+U1": (dict(r), "u1", True), "R+U1b": (dict(r, gl2_weight=0.5), "u1b", True),
            "G1+U1": ({}, "u1", True), "G1+U1b": (dict(gl2_weight=0.5), "u1b", True)}


def cmd_cand_lists(a) -> None:
    ids = sample_ids()
    sc = load_scores()
    raw = FR.load_state(G1_RUN, "F3", ids)
    R = resolver("g1i", [raw])
    for name, (over, mode, _) in candidate_defs().items():
        lists, st, _ = FR.replay(BV.make_state(raw, sc, mode), BV.settings(over), R)
        save_lists(name if name != "G1" else "G1_cand", lists)
        print(name, st["stage3"], flush=True)


def population(labels: pd.DataFrame, touches_forward: bool) -> pd.DataFrame:
    return labels[~labels.mirror_seen].reset_index(drop=True) if touches_forward else labels


def rule_verdict(tab: pd.DataFrame, touches_forward: bool) -> dict:
    rows = tab[tab.n > 0]
    harm = sorted(rows[rows.harm == True].stratum)  # noqa: E712
    benefit = sorted(rows[rows.benefit == True].stratum)  # noqa: E712
    lib = rows[rows.stratum == "LIB"]
    lib_diff = float(lib["diff"].iloc[0]) if len(lib) else None
    ok1, ok2 = not harm, bool(benefit)
    ok3 = lib_diff is None or lib_diff >= -0.005
    return {"population": "mirror-clean" if touches_forward else "all molecules", "harm_strata": harm, "benefit_strata": benefit, "lib_point_estimate": lib_diff,
            "rule1_no_stratum_significantly_worse": ok1, "rule2_some_stratum_significantly_better": ok2, "rule3_lib_loses_at_most_.005": bool(ok3),
            "rule4_mechanism": "to be written by hand in docs/FINAL_CANDIDATES.md (never automatic)",
            "numeric_rules_pass": bool(ok1 and ok2 and ok3)}


def cmd_u1_t(a) -> None:
    labT = labels_for(("T",))
    kc = EB.key_cache()
    defs = candidate_defs()
    rr = {n: EB.per_molecule_rr(read_lists(n if n != "G1" else "G1"), labT, kc) for n in ("G1",)}
    for n in defs:
        if n != "G1":
            rr[n] = EB.per_molecule_rr(read_lists(n), labT, kc)
    pd.set_option("display.width", 250)
    out = {}
    for cand, ref in (("R", "G1"), ("R+U1", "G1"), ("R+U1", "R"), ("R+U1b", "G1"), ("R+U1b", "R"), ("G1+U1", "G1"), ("G1+U1b", "G1")):
        for pop_name, touches in (("all", False), ("mirror_clean", True)):
            tab = EB.contrast(rr[ref], rr[cand], population(labT, touches), halves=("T",))
            out[f"{cand} - {ref} [{pop_name}]"] = tab.to_dict("records")
            print(f"== {cand} - {ref} [{pop_name}]  (half T)")
            print(tab[["stratum", "n", "mrr_a", "mrr_b", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "harm", "benefit", "changed"]].round(4).to_string(index=False))
    (MAN / "u1_T.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")


def u2_context(extra_dirs=None):
    """Label-free U2 inputs: lib_max, the deep list, forward scores (U1-routed means over spectra, including the scored deep tail), pool and channel lists."""
    import u2 as U2
    ids = sample_ids()
    sc = load_scores()
    raw = FR.load_state(G1_RUN, "F3", ids)
    gl_ps = {pid: dict(row) for pid, row in sc.gl_ps.items()}
    mir_ps = {pid: dict(row) for pid, row in sc.mir_ps.items()}
    for src, dst in ((OBS / "g1i_gl_tail.json", gl_ps), (OBS / "g1i_mirror_tail.json", mir_ps)):
        for pid, row in BV.O.load(src).items():
            dst.setdefault(pid, {}).update(row)
    fwd = BV.O.routed_scores(gl_ps, mir_ps, sc.spectra)
    deep = {m: d["pc"] for m, d in json.loads((D19 / "runs/pc200/pc_lists_k200.json").read_text()).items()}
    ctx = U2.Context({m: t[2] for m, t in raw.base_pre.items()}, deep, fwd, {m: list(t[0][:25]) for m, t in raw.base_pre.items()},
                     {m: list(p["pc"][:25]) for m, p in raw.pc_pre.items() if p.get("pc")})
    return U2, sc, raw, ctx


def cmd_u2_t(a) -> None:  # a.name: "v1" (default) or "v2"
    """Define U2's rule on half T only: replay every rule of the fixed grid on R (Mirror slot) and on R+U1b, evaluate on T (Mirror-clean population for
    the selection; all molecules reported). Selection (fixed in advance): among rules with NO stratum harmed (molecule-level CI upper < 0) on the clean
    population versus the same base without U2, take the largest PUBCHEM clean gain; ties: smaller k, larger tau, larger delta. Writes u2_rules.json."""
    U2, sc, raw, ctx = u2_context()
    gname = a.name or "v1"
    grid = {"v1": U2.GRID_V1, "v2": U2.GRID_V2}[gname]
    R = resolver("g1i", [raw])
    r_over = json.loads((MAN / "R.json").read_text())["overrides_on_G1"]
    labT = labels_for(("T",))
    kc = EB.key_cache()
    bases = {"R": (dict(r_over), "mirror"), "R+U1b": (dict(r_over, gl2_weight=0.5), "u1b")}
    out, rows = {}, []
    for bname, (over, mode) in bases.items():
        base_lists, _, _ = FR.replay(BV.make_state(raw, sc, mode), BV.settings(over), R)
        rr0 = EB.per_molecule_rr(base_lists, labT, kc)
        for rule in grid:
            hook = U2.U2Hook(rule, ctx)
            lists, _, _ = FR.replay(BV.make_state(raw, sc, mode), BV.settings(dict(over, u2=hook)), R)
            rr1 = EB.per_molecule_rr(lists, labT, kc)
            for pop_name, pop in (("mirror_clean", labT[~labT.mirror_seen].reset_index(drop=True)), ("all", labT)):
                tab = EB.contrast(rr0, rr1, pop, halves=("T",))
                for r in tab.itertuples():
                    rows.append(dict(base=bname, rule=rule.name(), population=pop_name, stratum=r.stratum, n=r.n, diff=r.diff, lo_mol=r.lo_mol, hi_mol=r.hi_mol,
                                     lo_clu=r.lo_clu, hi_clu=r.hi_clu, harm=bool(r.harm), benefit=bool(r.benefit), changed=r.changed, inserted=hook.stats["inserted"],
                                     inserted_molecules=hook.stats["inserted_molecules"]))
    tab = pd.DataFrame(rows)
    tab.to_csv(MAN / f"u2_T_{gname}.csv", index=False)
    sel = {}
    for bname in bases:
        t = tab[(tab.base == bname) & (tab.population == "mirror_clean")]
        ok = []
        for rule in {r for r in t.rule}:
            tr = t[t.rule == rule]
            if tr.harm.any():
                continue
            g = float(tr[tr.stratum == "PUBCHEM"]["diff"].iloc[0])
            rl = next(x for x in grid if x.name() == rule)
            ok.append((g, -rl.k, rl.tau, rl.delta, rule))
        ok.sort(reverse=True)
        sel[bname] = {"best": ok[0][4] if ok else None, "gain_pubchem_clean_T": ok[0][0] if ok else None, "n_eligible_rules": len(ok), "n_rules": len(grid)}
        if ok:
            best = next(x for x in grid if x.name() == ok[0][4])
            sel[bname]["rule"] = U2.rule_to_json(best)
    (MAN / f"u2_rules_{gname}.json").write_text(json.dumps({"defined_on": "half T only", "grid": gname, "selection": "no stratum harmed (clean population); max PUBCHEM clean gain; ties: smaller k, larger tau, larger delta",
                                                    "grid_size": len(grid), "selected": sel}, indent=1, sort_keys=True, default=str) + "\n")
    pd.set_option("display.width", 250)
    for bname in bases:
        t = tab[(tab.base == bname) & (tab.population == "mirror_clean") & (tab.stratum == "PUBCHEM")].sort_values("diff", ascending=False)
        print(f"== U2 on {bname}: top rules by PUBCHEM clean gain (half T)")
        print(t[["rule", "n", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "harm", "benefit", "changed", "inserted_molecules"]].head(12).round(4).to_string(index=False))
    print(json.dumps(sel, indent=1, default=str))


def cmd_u2_lists(a) -> None:
    """After u2_rules.json is frozen: lists (all molecules, no labels) of the U2 candidates built on R and on R+U1b."""
    U2, sc, raw, ctx = u2_context()
    R = resolver("g1i", [raw])
    r_over = json.loads((MAN / "R.json").read_text())["overrides_on_G1"]
    sel = json.loads((MAN / "u2_rules.json").read_text())["selected"]
    for bname, cand, mode, over in (("R", "R+U2", "mirror", dict(r_over)), ("R+U1b", "R+U1b+U2", "u1b", dict(r_over, gl2_weight=0.5))):
        if not sel.get(bname, {}).get("rule"):
            print(bname, "no eligible rule: no U2 candidate")
            continue
        hook = U2.U2Hook(U2.rule_from_json(sel[bname]["rule"]), ctx)
        lists, st, _ = FR.replay(BV.make_state(raw, sc, mode), BV.settings(dict(over, u2=hook)), R)
        save_lists(cand, lists)
        print(cand, sel[bname]["rule"], hook.stats)


def cmd_screen_t(a) -> None:
    """The acceptance rule evaluated on half T for the candidates (a T-only screen: only candidates that pass here are read on half C)."""
    labT = labels_for(("T",))
    kc = EB.key_cache()
    base = EB.per_molecule_rr(read_lists("G1"), labT, kc)
    out = {}
    for cand in ("R", "R+U1", "R+U1b", "R+U2", "R+U1b+U2"):
        f = LISTS / f"{cand}.json"
        if not f.exists():
            continue
        touches = cand != "R"
        pop = population(labT, touches)
        rr = EB.per_molecule_rr(read_lists(cand), pop, kc)
        tab = EB.contrast(EB.per_molecule_rr(read_lists("G1"), pop, kc), rr, pop, halves=("T",))
        out[cand] = {"verdict_T": rule_verdict(tab, touches), "table": tab.to_dict("records")}
        print("==", cand, "[", out[cand]["verdict_T"]["population"], "]")
        print(tab[["stratum", "n", "mrr_a", "mrr_b", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "harm", "benefit", "changed"]].round(4).to_string(index=False))
        print({k: v for k, v in out[cand]["verdict_T"].items() if k.startswith("rule") or k in ("harm_strata", "benefit_strata", "numeric_rules_pass")})
    (MAN / "screen_T.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")


def cmd_audit_c(a) -> None:
    """Part-B table on half C, read ONCE, after R.json is committed. Descriptive: it cannot change R."""
    if EB.c_reads("audit_table", "Part-B audit table on half C") >= 1:
        raise SystemExit("the Part-B audit table was already read on half C once; PREREG allows one read")
    lab = labels_for(("C",))
    kc = EB.key_cache()
    base = EB.per_molecule_rr(read_lists("G1"), lab, kc)
    rows = []
    first = True
    for name, (comp, kind, _, _) in BV.GRID.items():
        if name == "G1":
            continue
        touches = kind == "removal_ours"
        rr = EB.per_molecule_rr(read_lists(name), lab, kc)
        tab = EB.contrast(base, rr, population(lab, touches), halves=("C",), candidate="audit_table" if first else "audit_table_cont", purpose="Part-B audit table on half C" if first else "Part-B audit table on half C (continuation of the same single read)")
        first = False
        rows.append(tab.assign(variant=name, component=comp, kind=kind, population="mirror-clean" if touches else "all"))
    tab = pd.concat(rows)
    tab.to_csv(MAN / "audit_C.csv", index=False)
    print(tab[tab.n > 0][["variant", "stratum", "n", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "harm", "benefit", "changed"]].round(4).to_string(index=False))


def cmd_accept(a) -> None:
    name = a.name
    defs = candidate_defs()
    if name not in defs and not (LISTS / f"{name}.json").exists():
        raise SystemExit(f"unknown candidate {name}")
    touches = defs[name][2] if name in defs else True  # U2 candidates use forward scores: Mirror-clean population
    if EB.c_reads(name, "acceptance") >= 1:
        raise SystemExit(f"candidate {name} was already read on half C once (see manifests/c_ledger.jsonl); the rule is one acceptance read per candidate")
    lab = labels_for(("C",))
    kc = EB.key_cache()
    pop = population(lab, touches)
    base = EB.per_molecule_rr(read_lists("G1"), pop, kc)
    cand = EB.per_molecule_rr(read_lists(name), pop, kc)
    tab = EB.contrast(base, cand, pop, halves=("C",), candidate=name, purpose="acceptance")
    v = rule_verdict(tab, touches)
    other = population(lab, not touches)  # the other population, reported next to the rule's own (not ledgered separately: same single read)
    tab2 = EB.contrast(EB.per_molecule_rr(read_lists("G1"), other, kc), EB.per_molecule_rr(read_lists(name), other, kc), other, halves=("C",), candidate=name, purpose="acceptance (companion population)")
    rec = {"candidate": name, "reference": "G1 (OBS replay)", "verdict": v, "table": tab.to_dict("records"),
           "companion_population": "all molecules" if touches else "mirror-clean", "companion_table": tab2.to_dict("records")}
    (MAN / f"accept_{name.replace('+', '_')}.json").write_text(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n")
    pd.set_option("display.width", 250)
    print(tab[["stratum", "n", "mrr_a", "mrr_b", "diff", "lo_mol", "hi_mol", "lo_clu", "hi_clu", "harm", "benefit", "changed"]].round(4).to_string(index=False))
    print(json.dumps(v, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["proof", "lists", "lists-f1", "sanity", "audit-T", "cand-lists", "u1-T", "u2-T", "u2-lists", "screen-T", "audit-C", "accept"])
    ap.add_argument("name", nargs="?")
    a = ap.parse_args()
    {"proof": cmd_proof, "lists": cmd_lists, "lists-f1": cmd_lists_f1, "sanity": cmd_sanity, "audit-T": cmd_audit_t, "cand-lists": cmd_cand_lists, "u1-T": cmd_u1_t, "u2-T": cmd_u2_t, "u2-lists": cmd_u2_lists, "screen-T": cmd_screen_t,
     "audit-C": cmd_audit_c, "accept": cmd_accept}[a.cmd](a)


if __name__ == "__main__":
    main()
