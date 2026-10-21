"""EXP022: assemble manifests/result.json from the experiment's manifests (Part A gate, Part B BENCH profile, Part C receipts, Part D profile, ledger)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
M = HERE / "manifests"


def load(name: str):
    path = M / name
    return json.load(open(path)) if path.exists() else None


def main() -> None:
    gate, bench, profile, scores = load("part_a_gate.json"), load("bench_deep.json"), load("deep_profile.json"), load("probe_scores.json")
    ledger = [json.loads(line) for line in open(M / "events_ledger.jsonl")]
    subs = [r for r in ledger if r["event"] == "submitted"]
    pushes = [r for r in ledger if r["event"] == "push_response"]
    quota = [r for r in ledger if r["event"] in ("quota", "quota_before_push", "quota_after_commit")]
    receipts = {p: load(f"kaggle_receipt_d{p[1]}_v1.json") for p in ("D1", "D2", "D3", "D4", "D5")}
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=HERE).stdout.strip()
    result = {
        "experiment": "EXP022", "title": "Deep probes to split R's zero-credit molecules", "branch": "exp/022-deep-probes-20261020", "commit_at_write": commit,
        "base": {"system": "R (exp019-r v1)", "public": 0.439, "changed": False},
        "part_a": gate, "part_b": {k: bench[k] for k in ("n", "deep_lengths", "conversion", "hidden_expectation_from_bench")} | {
            "tables": {k: bench["tables"][k] for k in ("ALL", "WEAK (lib_max<.7)", "LIB", "POOL", "PUBCHEM", "PUBCHEM core", "PUBCHEM non-core", "ABSENT")}},
        "part_c": {"kernels": [r["response"]["ref"] for r in pushes], "versions": len(pushes), "receipts_ok": {p: (r or {}).get("ok") for p, r in receipts.items()},
                   "submissions": [{"label": r["label"], "ref": r["response"].get("ref"), "utc": r["utc"]} for r in subs]},
        "part_d": profile, "public_scores": scores,
        "resources": {"local_h100_hours": 7.56, "local_runs": {"obs_mini": 1796, "obs_visible": 5155, "obs_bench": 20271},
                      "kaggle_versions": len(pushes), "kaggle_submissions": len(subs), "quota_last": quota[-1] if quota else None,
                      "disk_gb": 5.6, "repairs": []},
    }
    (M / "result.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    print(json.dumps({k: result[k] for k in ("base", "part_c", "resources")}, indent=2, default=str)[:3000])


if __name__ == "__main__":
    main()
