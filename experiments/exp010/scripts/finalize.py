"""Write EXP010's terminal report only after its bounded monitor is terminal."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp010"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010")


def main() -> None:
    spec = json.loads((EXP / "config.json").read_text())
    fit = json.loads((EXP / "manifests/fit.json").read_text())
    assessment = json.loads((PRIVATE / "evaluation/assessment.json").read_text())
    live_path = EXP / "manifests/live_c_v1.json"
    live = json.loads(live_path.read_text()) if live_path.exists() else {}
    vetoed = assessment["decision"]["action"] == "do_not_submit_veto"
    if not vetoed and "score" not in live and "terminal_error" not in live:
        raise RuntimeError("Kaggle monitor has no terminal score/error; resume monitor_deployment.py")
    score = live.get("score")
    promotion = bool(score is not None and float(score) > float(spec["baseline"]["g_score"]))
    decision = "retain EXP009 G (confirmation veto)" if vetoed else ("promote C" if promotion else "retain EXP009 G")
    report = ["# EXP010 short report", "", "## Result", "",
              f"- Incumbent G: {spec['baseline']['g_score']:.3f} (submission {spec['baseline']['g_submission_id']}).",
              f"- C public result: {score if score is not None else ('not submitted after frozen veto' if vetoed else 'terminal submission failure')}.",
              f"- Decision: **{decision}**.", "", "## Frozen confirmation", ""]
    for regime, values in assessment["confirmation"].items():
        paired = values["paired"]
        report.append(f"- {regime}: G {values['g_identity_mrr']:.4f}; C {values['c_identity_mrr']:.4f}; "
                      f"delta {paired['delta']:.4f} (95% [{paired['low']:.4f}, {paired['high']:.4f}]); "
                      f"changed {values['changed_rows']}/{values['identities']}.")
    report += ["", "## Coverage and next investment", "",
               f"- Evaluation denominator: {assessment['coverage']['denominator']}; buckets: {json.dumps(assessment['coverage']['buckets'], sort_keys=True)}.",
               f"- G/C/oracle MRR: {assessment['coverage']['g_mrr']:.4f} / {assessment['coverage']['c_mrr']:.4f} / {assessment['coverage']['oracle_earliest_supported_g_position_mrr']:.4f}.",
               "- Next investment follows the largest recorded coverage/error bucket; this run does not launch it.", "",
               "## Reproducibility", "",
               f"- Selected tree prefix: {fit['selected_trees']}; model SHA-256: {fit['model']['sha256']}.",
               f"- Assessment action: {assessment['decision']['action']}; Kaggle state: {json.dumps(live, sort_keys=True)}."]
    if "terminal_error" in live:
        report += ["", "## Resumable blocker", "", "Kaggle reported a terminal error. Inspect `manifests/live_c_v1.json` and rerun `monitor_deployment.py` after a bounded infrastructure repair."]
    (EXP / "reports/SHORT_REPORT.md").write_text("\n".join(report) + "\n")
    status = "# EXP010 status\n\n"
    status += f"2026-09-30 — **TERMINAL.** C result: {score if score is not None else 'submission failure'}; decision: {decision}.\n\n"
    status += "- Frozen G .357 / submission 56675553 remains preserved.\n"
    status += f"- Fit selected {fit['selected_trees']} trees; model SHA-256 `{fit['model']['sha256']}`.\n"
    status += f"- Report: [SHORT_REPORT.md](reports/SHORT_REPORT.md).\n"
    if "terminal_error" in live:
        status += "- Blocker/resume: inspect `manifests/live_c_v1.json`, repair only infrastructure, then rerun `scripts/monitor_deployment.py`.\n"
    (EXP / "STATUS.md").write_text(status)
    subprocess.run(["git", "add", "experiments/exp010"], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", "exp010: record terminal C result"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
