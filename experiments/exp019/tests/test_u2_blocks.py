"""EXP019: the U2 source blocks that go into the notebook must equal the replay's U2 (hook and per-spectrum routing) on BENCH, exactly.

    (a) `_u2_routed` (embedded helper) == obs_scores.routed_scores on the observation-stage per-spectrum scores (GLACIER + Mirror, superset + deep tail);
    (b) `_u2_apply` (embedded hook, run with the notebook's own data shapes: BASE[m] = (top-25 smiles, keys, lib_max), PC[m]['pc'], PC_DEEP[m]['pc'])
        == the replay's U2Hook applied to the same stage-2 lists, for every one of the 1,135 BENCH molecules.
Run on CPU (cpu_job.slurm). Writes manifests/test_u2_blocks.json; exit code 1 on any difference."""
from __future__ import annotations

import importlib.util
import json
import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp019/replay"))
sys.path.insert(0, str(REPO / "experiments/exp019/scripts"))
import pandas as pd  # noqa: E402

import run_audit as RA  # noqa: E402
import u2 as U2  # noqa: E402
import u2_notebook_blocks as NB  # noqa: E402

FR, BV = RA.FR, RA.BV


def main() -> int:
    ids = RA.sample_ids()
    sc = RA.load_scores()
    te = pd.read_parquet(RA.EB.BENCH / "test.parquet")
    raw = FR.load_state(RA.G1_RUN, "F3", ids)
    # ---- (a) routing -------------------------------------------------------------------------------------------------------------------
    gl_ps = {pid: dict(row) for pid, row in sc.gl_ps.items()}
    mir_ps = {pid: dict(row) for pid, row in sc.mir_ps.items()}
    for src, dst in ((RA.OBS / "g1i_gl_tail.json", gl_ps), (RA.OBS / "g1i_mirror_tail.json", mir_ps)):
        for pid, row in BV.O.load(src).items():
            dst.setdefault(pid, {}).update(row)
    expected = BV.O.routed_scores(gl_ps, mir_ps, sc.spectra)
    ns = {"ice_fuse": FR.ice_fuse}
    exec(compile(NB.HELPERS, "u2_helpers", "exec"), ns)
    got = ns["_u2_routed"](gl_ps, mir_ps, te)
    same_a = got == expected
    # ---- (b) hook ----------------------------------------------------------------------------------------------------------------------
    r_over = json.loads((RA.MAN / "R.json").read_text())["overrides_on_G1"]
    S = BV.settings(dict(r_over))
    R = RA.resolver("g1i", [raw])
    state = BV.make_state(raw, sc, "mirror")
    base_post, pc_post = FR.stage1(state, S, R)
    v4, _ = FR.stage2(base_post, pc_post, state.mids, S)
    deep = {m: d["pc"] for m, d in json.loads((RA.D19 / "runs/pc200/pc_lists_k200.json").read_text()).items()}
    # replay hook with the frozen rule
    ctx = U2.Context({m: t[2] for m, t in raw.base_pre.items()}, deep, expected, {m: list(t[0][:25]) for m, t in raw.base_pre.items()},
                     {m: list(p["pc"][:25]) for m, p in raw.pc_pre.items() if p.get("pc")})
    rule = U2.rule_from_json(json.loads((RA.MAN / "u2_rules.json").read_text())["selected"]["R"]["rule"])
    hook = U2.U2Hook(rule, ctx)
    want = {m: hook(m, v4[m], state, S, R) for m in state.mids}
    # embedded hook, notebook data shapes
    chem = FR.chem
    BASE = {m: (list(base_post[m][0]), list(base_post[m][1]), base_post[m][2]) for m in base_post}
    PC = {m: pc_post[m] for m in pc_post}
    PC_DEEP = {m: {"pc": deep[m]} for m in deep}
    ns2 = {"BASE": BASE, "PC": PC, "PC_DEEP": PC_DEEP, "U2_FWD": got, "chem": chem}
    exec(compile(NB.HOOK, "u2_hook", "exec"), ns2)
    have = {m: ns2["_u2_apply"](m, list(v4[m])) for m in state.mids}
    diff = [m for m in state.mids if have[m] != want[m]]
    changed_vs_input = sum(have[m] != v4[m] for m in state.mids)
    rule_json = {"embedded": NB.RULE, "frozen": U2.rule_to_json(rule)}
    out = {"routing_identical": bool(same_a), "molecules": len(state.mids), "hook_identical": len(diff) == 0, "hook_differences": diff[:5],
           "lists_changed_by_u2": int(changed_vs_input), "embedded_stats": ns2["U2_STATS"], "replay_stats": hook.stats, "rule": rule_json,
           "rule_matches_frozen": {k: (NB.RULE[k] == rule_json["frozen"][k]) for k in NB.RULE}}
    out["passed"] = bool(same_a and not diff and all(out["rule_matches_frozen"].values()))
    (REPO / "experiments/exp019/manifests/test_u2_blocks.json").write_text(json.dumps(out, indent=2, sort_keys=True, default=str) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True, default=str))
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
