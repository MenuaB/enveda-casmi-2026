"""EXP024: write manifests/result.json (and manifests/decision.json via decide.py) from the live submission list, the BENCH summary and the run records.
    make_result.py   (run from the repo root; reads Kaggle for the public scores)"""
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
E = REPO / "experiments/exp024"
PY = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"
rows = subprocess.run([PY, str(E / "scripts/kaggle_ops.py"), "submissions"], capture_output=True, text=True).stdout.splitlines()
subs = {}
for line in rows:
    try:
        d = json.loads(line)
    except Exception:
        continue
    m = re.match(r"EXP024 (B0|B1W05|B1W20|B1|B2)\b", d.get("description") or "")
    if m:
        subs[m.group(1)] = {"submission": int(d["ref"]), "status": d["status"], "public": float(d["publicScore"]) if d.get("publicScore") else None, "date_utc": d["date"]}
pub = {k: subs.get(k, {}).get("public") for k in ("B0", "B1", "B2", "B1W05", "B1W20")}
tmp = E / "manifests/_scores.json"
tmp.write_text(json.dumps(pub))
subprocess.run([sys.executable, str(E / "scripts/decide.py"), str(E / "reports/part_c/part_c_summary.json"), str(tmp), str(E / "manifests/decision.json")], check=True, capture_output=True)
tmp.unlink()
decision = json.loads((E / "manifests/decision.json").read_text())
summ = json.loads((E / "reports/part_c/part_c_summary.json").read_text())
sel = json.loads((E / "manifests/source_selection.json").read_text())
commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=REPO).stdout.strip()
result = {
    "experiment": "EXP024", "title": "Base refresh to the public frontier + Mirror adduct coverage", "branch": "exp/024-frontier-refresh-20261026", "commit_at_write": commit,
    "base": {"previous": {"system": "R (exp019-r v1)", "public": 0.439}, "new": decision["new_base"], "new_system": "B0 (exp024-b0 v1)" if decision["new_base"] == "B0" else decision["new_base"], "fallback": "R"},
    "verdict": "B0, a faithful reproduction of ahmedberatozer/casmi26-v22-n1-challenger, scores .463 (= its source, +.024 over R): rule 1 met, new base. The Mirror in the N1 slot (B1 .466, B2 %s) is not adopted: public inside the noise, BENCH POOL -.0125 [-.0275, -.0014] on all molecules (five negative-mode lists), +.002 overall; retrieval-limited (truth scored for 65 of 498 Mirror-eligible BENCH molecules)." % pub["B2"],
    "source": {"selected": sel["selected"]["source"], "notebook_sha256": sel["selected"]["notebook_sha256"], "stated_public": 0.463, "version_pull_blocked": "403 for versioned pulls; only the latest of dmitriigluzdov / flexonafft could be pulled and is not v16 / v47", "selection_recorded_before_any_score": True},
    "submissions": subs,
    "rule1": decision["rule1"], "rule2": decision["rule2"], "decision": {"choice": decision["choice"], "new_base": decision["new_base"]},
    "bench_v1": {"molecules": summ["summary"]["n_molecules"], "groups": summ["summary"]["groups"], "mirror_covered_no_H": summ["summary"]["mirror_covered_no_H"], "mrr": summ["summary"]["mrr"], "top1": summ["summary"]["top1"],
                 "official_parity_B0": summ["summary"]["official_parity_B0"], "tables": "experiments/exp024/reports/part_c/PART_C_TABLES.md", "run": "bx_bench (Mirror stage offline, arms by replay_overlay.py)"},
    "hidden_run_time_h": {"B0": 4.0, "B1": 4.3, "note": "submission to COMPLETE by polling, includes queueing"},
    "rehearsals": {"b0_visible": "400 molecules, 92 min H100, receipt ok", "shadow400_29gb": {"B0": 9564, "B1": 14106, "B2": 9413, "unit": "s wall on H100, no OOM", "tree_anon_pss_peak_gb": 10.3}, "mirror_parity_pairs": 200, "fastpath_proofs": "4/4 scenarios for B0, B1, B2, B1W05, B1W20"},
    "resources": {"h100_hours_wall": 22.8, "disk_gb": 14, "kaggle_kernel_versions": 5, "competition_submissions": 5, "gpu_quota_s": "4175 -> 6224 of 21600 (refresh 2026-10-31)"},
}
(E / "manifests/result.json").write_text(json.dumps(result, indent=1) + "\n")
print(json.dumps({k: result[k] for k in ("base", "decision")}, indent=1), pub)
