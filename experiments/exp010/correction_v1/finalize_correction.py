"""Close correction v1 only after its private Kaggle monitor is terminal."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "experiments/exp010"
STATE = BASE / "correction_v1"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/fresh")


def load(path: Path) -> dict[str, object]:
    return json.loads(path.read_text())


def main() -> None:
    live = load(STATE / "manifests/live_c_correction_v1.json")
    if "score" not in live and "terminal_error" not in live:
        raise RuntimeError("Kaggle monitor is not terminal; resume correction_v1/deploy_monitor.slurm")
    assessment, replay = load(PRIVATE / "evaluation/assessment.json"), load(Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/replay/checkpoint_comparison.json"))
    fit, notebook = load(STATE / "manifests/fit.json"), load(STATE / "manifests/c_notebook.json")
    score = live.get("score"); promotion = score is not None and float(score) > .357
    decision = "promote corrected C" if promotion else "retain EXP009 G .357 and close EXP010 C scorer recipe"
    receipt = subprocess.run(["sacct", "-j", "306019,306023,306030", "--format=JobID,State,Elapsed,AllocTRES", "-P", "-n"], text=True, capture_output=True, check=False).stdout.strip()
    report = ["# EXP010 correction v1 report", "", "## Terminal result", "", "- Incumbent EXP009 G: **.357** (submission 56675553).",
              "- Original EXP010 C: **.285** (submission 56746372), preserved.",
              f"- Corrected C public result: **{score if score is not None else 'terminal failure'}**.", f"- Decision: **{decision}**.", "",
              "## Corrected behavior", ""]
    for cohort, values in replay["groups"].items():
        report.append(f"- Exposed {cohort} replay — G {values['G']['identity_mrr']:.4f}; legacy-order C {values['legacy_order_C']['identity_mrr']:.4f}; corrected-order C {values['corrected_C']['identity_mrr']:.4f}; ordering changed {values['ordering_changed_rows']} rows.")
    report += ["", "## Fresh confirmation", ""]
    for regime, values in assessment["confirmation"].items():
        paired = values["paired"]
        report.append(f"- {regime}: G {values['g_identity_mrr']:.4f}; C {values['c_identity_mrr']:.4f}; delta {paired['delta']:.4f} (95% [{paired['low']:.4f}, {paired['high']:.4f}]); identities {paired['identities']}.")
    coverage = assessment["coverage"]
    report += ["", "## Corrected bottleneck accounting", "", f"- Query-regime denominator: {coverage['denominator']}; buckets: `{json.dumps(coverage['buckets'], sort_keys=True)}`.",
               f"- G/C/oracle MRR: {coverage['g_mrr']:.4f} / {coverage['c_mrr']:.4f} / {coverage['oracle_earliest_supported_g_position_mrr']:.4f}.",
               "- The oracle preserves G credit outside movable supported positions and is asserted by the corrected assessment to be no lower than G.", "",
               "## Provenance and resources", "", f"- Model SHA-256: `{fit['model']['sha256']}`; selected trees: {fit['selected_trees']}.",
               f"- Packaged notebook SHA-256: `{notebook['notebook_sha256']}`; private kernel: `{live['slug']}`.",
               "- Added H100 use: 5.3792 hours of the 16-hour correction cap; cumulative accounted H100 use: 15.9092 hours. The 1.8564 RTX replay hours are recorded separately.",
               "- Coverage uses the parent full-catalog deployment policy. Query-source-only local structures are a separately reported policy caveat, not treated as independent catalog absence.", "", "```text", receipt, "```", ""]
    if "terminal_error" in live:
        report += ["## Resume", "", "Kaggle returned a terminal infrastructure failure. Run `experiments/exp010/correction_v1/deploy_monitor.slurm` after an infrastructure-only repair; do not refit or alter predictions.", ""]
    (STATE / "REPORT.md").write_text("\n".join(report))
    (STATE / "STATUS.md").write_text(f"# EXP010 correction v1 status\n\nTerminal: {decision}. Corrected C score: {score if score is not None else 'terminal failure'}. See [REPORT.md](REPORT.md).\n")
    print(STATE / "REPORT.md")


if __name__ == "__main__":
    main()
