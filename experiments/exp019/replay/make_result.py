"""EXP019: assemble manifests/result.json from the committed manifests (no recomputation of any score).

    make_result.py [--public '{"57114944": 0.43, "57116194": 0.44}']      public scores (string or number) keyed by submission id
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
MAN = REPO / "experiments/exp019/manifests"
G1_PUBLIC = 0.439
GUARD = 0.02


def j(name: str):
    return json.loads((MAN / name).read_text())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--public", default="{}")
    ap.add_argument("--gpu-hours", type=float, default=None)
    a = ap.parse_args()
    public = json.loads(a.public)
    build = j("bench_v1_build.json")
    leak = j("leakage_report.json")
    proof = j("replay_proof_bench.json")
    sanity = j("sanity_a3.json")
    audit = j("audit_T.json")
    R = j("R.json")
    acc_r, acc_u2 = j("accept_R.json"), j("accept_R_U2.json")
    u2 = j("u2_rules.json")
    recall = j("u2_recall_T.json")
    screen = j("screen_T.json")
    ledger = [json.loads(line) for line in (MAN / "c_ledger.jsonl").read_text().splitlines()]
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=REPO).stdout.strip()
    subs = [{"candidate": "R", "kernel": "menoobedrosian/exp019-r", "version": 1, "submission": 57114944, "path": "fast_commit", "receipt": "kaggle_receipt_r_v1.json"},
            {"candidate": "R+U2", "kernel": "menoobedrosian/exp019-ru2", "version": 1, "submission": 57116194, "path": "fast_commit", "receipt": "kaggle_receipt_ru2_v1.json"}]
    for s in subs:
        v = public.get(str(s["submission"]))
        s["public"] = None if v is None else float(v)
        s["guard_threshold"] = round(G1_PUBLIC - GUARD, 3)
        s["passes_guard"] = None if v is None else bool(float(v) >= G1_PUBLIC - GUARD)
    out = {
        "experiment": "EXP019", "branch": "exp/019-robust-bench-20261012", "commit": commit, "base": {"name": "G1", "public": G1_PUBLIC, "submission": 57082723},
        "bench": {"molecules": build["selection"] if "selection" in build else None, "selected_by_stratum": build["selected_by_stratum"], "halves": build["halves"],
                  "halves_mirror_clean": build["halves_mirror_clean"], "spectra_after_train_dedup": build["spectra_after_train_dedup"],
                  "train_duplicate_spectra": build["train_duplicate_spectra"], "realised_spectra_per_molecule": build["realised_spectra_per_molecule"]},
        "leakage_passed": leak["passed"], "replay_exact": proof["exact"], "replay_proofs": {k: proof[k] for k in ("G1", "P")},
        "sanity_a3": {"passed": not sanity["harm_in_any_stratum_all_molecules"], "table": [r for r in sanity["table"] if r["half"] == "all"]},
        "audit_T": audit["classification"], "R": {"removes": R["removed_variants"], "overrides_on_G1": R["overrides_on_G1"]},
        "u2": {"selected_rule_on_R": u2["selected"]["R"], "recall_T": recall},
        "screen_T": {k: v["verdict_T"] for k, v in screen.items()},
        "acceptance_C": {"R": acc_r["verdict"], "R+U2": acc_u2["verdict"], "R_table": acc_r["table"], "R+U2_table": acc_u2["table"], "R+U2_companion_all_molecules": acc_u2["companion_table"]},
        "c_ledger_entries": len(ledger), "submissions": subs,
        "resources": {"local_h100_hours": a.gpu_hours, "kaggle_versions": 2, "submissions": 2, "implementation_repairs": 0,
                      "kaggle_quota_used_s_by_exp019": 510.2},
    }
    (MAN / "result.json").write_text(json.dumps(out, indent=2, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k in ("commit", "leakage_passed", "replay_exact", "submissions")}, indent=2, default=str))


if __name__ == "__main__":
    main()
