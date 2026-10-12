"""EXP019: a finished notebook run of R or R+U2 must be reproduced EXACTLY by the replay, from the run's own post-rerank dump (stages 2-3) and, for R+U2, its U2 dump.

    check_run_vs_replay.py --run RUN_DIR --arm {R,RU2} --out report.json
R   : G1 settings with lib_tau = 1e9.     RU2 : R plus the frozen U2 rule applied to every stage-2 list (hook inputs: the run's BASE, PC, PC_DEEP, U2_FWD).
Exit code 1 on any differing list. Labels are not used."""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp019/replay"))
import bench_variants as BV  # noqa: E402
import u2 as U2  # noqa: E402

FR = BV.FR
D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--arm", choices=("R", "RU2"), required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    real = FR.read_submission(a.run / "submission.csv")
    mids = list(real)
    r_over = json.loads((REPO / "experiments/exp019/manifests/R.json").read_text())["overrides_on_G1"]
    S = BV.settings(dict(r_over))
    R = FR.Resolver(None)
    post = FR.load_post_state(a.run, mids)
    smiles = set()
    for tup in post.base_pre.values():
        smiles.update(tup[0])
    for p in post.pc_pre.values():
        smiles.update(p.get("pc", []))
    for e in post.eng.values():
        smiles.update(e.get("smiles", []))
    extra = {}
    if a.arm == "RU2":
        d = pickle.load(open(a.run / "exp019_u2_dump.pkl", "rb"))
        extra = {"receipt": d["receipt"], "molecules_with_forward_scores": len(d["U2_FWD"])}
        if not d["U2_FWD"]:
            raise SystemExit(f"the run's U2 stage was OFF: {d['receipt']}")
        rule = U2.rule_from_json(json.loads((REPO / "experiments/exp019/manifests/u2_rules.json").read_text())["selected"]["R"]["rule"])
        ctx = U2.Context({m: t[2] for m, t in post.base_pre.items()}, {m: v["pc"] for m, v in d["PC_DEEP"].items()}, d["U2_FWD"],
                         {m: list(t[0][:25]) for m, t in post.base_pre.items()}, {m: list(p["pc"][:25]) for m, p in post.pc_pre.items() if p.get("pc")})
        hook = U2.U2Hook(rule, ctx)
        S = BV.settings(dict(r_over, u2=hook))
        extra["hook_stats"] = hook.stats
        for v in d["PC_DEEP"].values():
            smiles.update(v["pc"])
    R.prefill(sorted(smiles))
    final, stats, _ = FR.replay(post, S, R, from_post=True)
    cmp_ = FR.compare(final, real)
    out = {"run": str(a.run), "arm": a.arm, "molecules": len(mids), "identical_lists": cmp_["exact"], "n_mismatched": cmp_["n_mismatched"], "mismatched_examples": cmp_["mismatched"][:5],
           "replay_stats": stats, **extra}
    out["passed"] = bool(cmp_["n_mismatched"] == 0)
    a.out.write_text(json.dumps(out, indent=2, sort_keys=True, default=str) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True, default=str))
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
