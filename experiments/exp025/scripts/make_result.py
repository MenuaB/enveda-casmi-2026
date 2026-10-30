"""EXP025: write manifests/result.json (and manifests/decision.json via decide.py) from the live submission list, the half-C ledger and the run records.
    make_result.py   (reads Kaggle for the public scores; unscored arms stay null)"""
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
E = REPO / "experiments/exp025"
PY = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"
rows = subprocess.run([PY, str(E / "scripts/kaggle_ops.py"), "submissions"], capture_output=True, text=True).stdout.splitlines()
subs = {}
for line in rows:
    try:
        d = json.loads(line)
    except Exception:
        continue
    m = re.match(r"EXP025 (A0N|A0M|A0V1|A0V2|A0|NOH probe)\b", d.get("description") or "")
    if m:
        key = "NOHP" if m.group(1) == "NOH probe" else m.group(1)
        subs[key] = {"submission": int(d["ref"]), "status": d["status"], "public": float(d["publicScore"]) if d.get("publicScore") else None, "date_utc": d["date"]}
pub = {k: subs.get(k, {}).get("public") for k in ("A0", "NOHP", "A0N", "A0M", "A0V1", "A0V2")}
pub["B0"] = 0.463
tmp = E / "manifests/_scores.json"
tmp.write_text(json.dumps(pub))
subprocess.run([sys.executable, str(E / "scripts/decide.py"), str(tmp), str(E / "manifests/decision.json")], check=True, capture_output=True)
tmp.unlink()
decision = json.loads((E / "manifests/decision.json").read_text())
sel = json.loads((E / "manifests/source_selection.json").read_text())
ledger = [json.loads(x) for x in (E / "manifests/c_ledger.jsonl").read_text().splitlines() if x.strip()]
commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=REPO).stdout.strip()
result = {
    "experiment": "EXP025", "title": "Sync to the .477 frontier + fix retrieval for molecules without [M+H]+", "branch": "exp/025-sync-and-noh-retrieval-20261029", "commit_at_write": commit,
    "base": {"previous": {"system": "B0 (exp024-b0 v1)", "public": 0.463}, "new": decision["new_base"], "fallback": "B0"},
    "source": {"selected": sel["selected"]["source"], "notebook_sha256": sel["selected"]["notebook_sha256"], "selection_recorded_before_any_score": True},
    "submissions": subs, "public": pub,
    "rule_A": decision["rule_A"], "noh_probe": decision["noh_probe"], "fixes": decision["fixes"], "decision": {"new_base": decision["new_base"]},
    "noh_taxonomy": {"report": "experiments/exp025/reports/NOH_TAXONOMY.md", "commit": "b0faa71", "n_no_H": 580, "W": 0, "S": 45, "F": 14, "E": 454, "R": 67},
    "half_c_ledger": ledger,
    "fix_dose_response_FP_on_A0": {"W3_0": pub["A0"], "W3_0.5": pub["A0V1"], "W3_1.0": pub["A0N"], "W3_2.0": pub["A0V2"], "note": "public score falls monotonically with the third-engine weight (about -.008 per unit weight); BENCH half C said +.0192 on NH4_WL + NEG_ONLY"},
    "verdict": "A0 (busyaprime .477 notebook, packaging-only deviations) scores .477 = its source: rule A met, new base, B0 fallback. The NOH third-engine fix passes BENCH half C but loses publicly (A0N .468, A0M .464, variants .471 / .461); the NOH probe is .075 (bound <= .005 fails): no fix adopted; robust = A0, no aggressive candidate above it.",
    "hidden_run_time_h": {"A0": 4.5, "note": "submission to COMPLETE by polling, includes queueing; A0N / A0M / A0V1 about 5-6.4"},
    "rehearsals": {"minis_48_molecules": {"A0": "37.7 min H100", "A0N": "38.1 min", "A0M": "39.0 min"}, "port_parity": "manifests/parity_a0_a0n_mini.json (48 / 48 molecules, fix off and fix on)", "fastpath_proofs": "4/4 scenarios for NOHP, A0, A0N, A0M, A0V1, A0V2"},
    "resources": {"h100_hours_wall": 1.95, "gpu_jobs": 12, "cpu_jobs": 28, "partitions": ["research", "research_cpu"], "disk_gb": 27, "kaggle_kernel_versions": 7, "competition_submissions": 6, "submissions_per_utc_day": {"2026-10-29": 5, "2026-10-30": 1},
                  "gpu_quota_s": "6224 -> 9204 of 21600 (refresh 2026-10-31)", "refused_pushes": 0},
}
(E / "manifests/result.json").write_text(json.dumps(result, indent=1) + "\n")
print(json.dumps({k: result[k] for k in ("base", "decision", "public")}, indent=1))
