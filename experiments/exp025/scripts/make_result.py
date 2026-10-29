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
}
(E / "manifests/result.json").write_text(json.dumps(result, indent=1) + "\n")
print(json.dumps({k: result[k] for k in ("base", "decision", "public")}, indent=1))
