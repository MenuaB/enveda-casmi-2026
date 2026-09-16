from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from casmi_exp001.report import write_reports


CONFIG = {
    "decision_screening": {
        "candidate_survival_fraction_for_ranker": 0.70,
        "conditional_hit1_below_for_ranker": 0.50,
        "min_multiview_confirmation_identities": 100,
        "multiview_mrr_gain_absolute": 0.02,
    }
}


class ReportEvidenceEligibilityTest(unittest.TestCase):
    """Regression coverage for evidence that must never be silently pooled."""

    def _write(self, root: Path, relative: str, text: str) -> Path:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def _write_audit_gate(self, root: Path) -> None:
        self._write(root, "manifests/data_manifest.json", "{}\n")
        self._write(root, "manifests/audit_manifest.json", "{}\n")
        self._write(root, "manifests/splits_manifest.json", "{}\n")
        self._write(
            root,
            "manifests/audit_validation_manifest.json",
            json.dumps({"validation_status": "passed", "audit_key": "audit", "validation_key": "validation"}) + "\n",
        )

    def _render(self, root: Path) -> tuple[str, str]:
        write_reports(
            root=root,
            config=CONFIG,
            config_path=root / "configs" / "exp001.yaml",
            run=None,
            cohort="all",
            regime="not-applicable",
        )
        return (
            (root / "reports" / "EXP001_DECISION.md").read_text(encoding="utf-8"),
            (root / "reports" / "EXP001_FULL_REPORT.md").read_text(encoding="utf-8"),
        )

    @staticmethod
    def _section(text: str, heading: str, next_heading: str) -> str:
        return text.split(heading, 1)[1].split(next_heading, 1)[0]

    def test_superseded_b2_is_retained_but_excluded_from_primary_and_decision(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_audit_gate(root)
            self._write(
                root,
                "tables/baselines.csv",
                "producing_run_id,cohort,regime,candidate_cap,baseline_id,method,n_molecules,full_pool_coverage,mass_eligible_coverage,shortlist_coverage,conditional_mrr_at_25,conditional_hit_at_1,mrr_at_25,hit_at_1,hit_at_5,hit_at_10,hit_at_25\n"
                "old-run,smoke,R2,200,B2,old-b2,100,0.90,0.90,0.90,0.95,0.10,0.855,0.10,0.30,0.60,0.90\n"
                "repaired-run,smoke,R2,200,B2,repaired-b2,100,0.20,0.20,0.20,0.90,0.90,0.18,0.18,0.18,0.18,0.18\n",
            )
            self._write(
                root,
                "manifests/result_supersessions.json",
                json.dumps(
                    {
                        "version": "test",
                        "entries": [
                            {
                                "kind": "baseline",
                                "producing_run_id": "old-run",
                                "identifier": "B2",
                                "cohort": "smoke",
                                "regime": "R2",
                                "candidate_cap": 200,
                                "reason": "test raw-SMILES repair",
                                "replacement_run_id": "repaired-run",
                            }
                        ],
                    }
                )
                + "\n",
            )

            decision, full = self._render(root)

            five_numbers = self._section(decision, "## Five protocol decision numbers", "## Supported initial premise")
            verdict = self._section(decision, "## Verdict", "Confidence and scope")
            self.assertIn("repaired-b2", five_numbers)
            self.assertNotIn("old-b2", five_numbers)
            self.assertNotIn("old-b2", verdict)
            self.assertIn("old-b2", full)
            self.assertIn("superseded", full)

    def test_only_frozen_selected_confirmation_pair_can_support_multiview(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_audit_gate(root)
            selection = {
                "version": "exp001-deployable-fusion-selection-v1",
                "status": "frozen_development_selection_not_confirmation_evidence",
                "view_filter_version": "primary-exact-polarity-adduct-v1",
                "selected": {
                    "baseline": "V0",
                    "comparison": "V1-V0",
                    "method": "V1",
                    "candidate_cap": 200,
                    "regime": "R2",
                    "view_budget": "all",
                },
            }
            selection_path = self._write(
                root,
                "manifests/multiview_selection.json",
                json.dumps(selection, sort_keys=True) + "\n",
            )
            selection_sha256 = hashlib.sha256(selection_path.read_bytes()).hexdigest()
            self._write(
                root,
                "tables/baselines.csv",
                "producing_run_id,cohort,regime,candidate_cap,baseline_id,method,n_molecules,full_pool_coverage,mass_eligible_coverage,shortlist_coverage,conditional_mrr_at_25,conditional_hit_at_1,mrr_at_25,hit_at_1,hit_at_5,hit_at_10,hit_at_25\n"
                "baseline-confirm,confirmation,R2,200,B0,control,200,0.40,0.40,0.40,0.80,0.80,0.32,0.32,0.32,0.32,0.32\n",
            )
            header = (
                "producing_run_id,cohort,regime,candidate_cap,view_budget,comparison,mrr_delta,n_molecules,ci95_low,ci95_high,"
                "n_improved,n_worsened,status,candidate_universe_fixed,calibration_evaluation_status,view_filter_version,"
                "frozen_selection_manifest,frozen_selection_manifest_sha256,frozen_selection_comparison\n"
            )
            common = (
                ",confirmation,R2,200,all,{},{},200,{},{},30,20,paired_bootstrap_complete,True,"
                "confirmation_frozen_development_calibration,primary-exact-polarity-adduct-v1,"
                "manifests/multiview_selection.json,{},V1-V0\n"
            )
            # Put an oracle and an unselected deployable fusion before the selected pair:
            # an implementation that takes the first positive confirmation row will fail.
            rows = [
                "confirmation-run" + common.format("O1-V0", "0.70", "0.60", "0.80", selection_sha256),
                "confirmation-run" + common.format("V2-V0", "0.50", "0.40", "0.60", selection_sha256),
                "confirmation-run" + common.format("V1-V0", "0.03", "0.01", "0.05", selection_sha256),
            ]
            self._write(root, "tables/paired_comparisons.csv", header + "".join(rows))

            decision, _ = self._render(root)
            verdict = self._section(decision, "## Verdict", "Confidence and scope")

            self.assertIn("V1 minus V0", verdict)
            self.assertIn("0.0300", verdict)
            self.assertNotIn("O1 minus V0", verdict)
            self.assertNotIn("V2 minus V0", verdict)

    def test_unselected_or_oracle_gain_cannot_rescue_failed_selected_pair(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_audit_gate(root)
            selection = {
                "version": "exp001-deployable-fusion-selection-v1",
                "status": "frozen_development_selection_not_confirmation_evidence",
                "view_filter_version": "primary-exact-polarity-adduct-v1",
                "selected": {
                    "baseline": "V0",
                    "comparison": "V1-V0",
                    "method": "V1",
                    "candidate_cap": 200,
                    "regime": "R2",
                    "view_budget": "all",
                },
            }
            selection_path = self._write(
                root,
                "manifests/multiview_selection.json",
                json.dumps(selection, sort_keys=True) + "\n",
            )
            selection_sha256 = hashlib.sha256(selection_path.read_bytes()).hexdigest()
            self._write(
                root,
                "tables/baselines.csv",
                "producing_run_id,cohort,regime,candidate_cap,baseline_id,method,n_molecules,full_pool_coverage,mass_eligible_coverage,shortlist_coverage,conditional_mrr_at_25,conditional_hit_at_1,mrr_at_25,hit_at_1,hit_at_5,hit_at_10,hit_at_25\n"
                "baseline-confirm,confirmation,R2,200,B0,control,200,0.40,0.40,0.40,0.80,0.80,0.32,0.32,0.32,0.32,0.32\n",
            )
            header = (
                "producing_run_id,cohort,regime,candidate_cap,view_budget,comparison,mrr_delta,n_molecules,ci95_low,ci95_high,"
                "n_improved,n_worsened,status,candidate_universe_fixed,calibration_evaluation_status,view_filter_version,"
                "frozen_selection_manifest,frozen_selection_manifest_sha256\n"
            )
            row = (
                "confirmation-run,confirmation,R2,200,all,{}, {},200,{}, {},30,20,paired_bootstrap_complete,True,"
                "confirmation_frozen_development_calibration,primary-exact-polarity-adduct-v1,"
                "manifests/multiview_selection.json,{}\n"
            )
            rows = [
                row.format("O1-V0", "0.70", "0.60", "0.80", selection_sha256),
                row.format("V2-V0", "0.50", "0.40", "0.60", selection_sha256),
                row.format("V1-V0", "-0.01", "-0.03", "0.01", selection_sha256),
            ]
            self._write(root, "tables/paired_comparisons.csv", header + "".join(rows))

            decision, _ = self._render(root)
            verdict = self._section(decision, "## Verdict", "Confidence and scope")

            self.assertNotIn("Simple multiview fusion met", verdict)
            self.assertNotIn("O1 minus V0", verdict)
            self.assertNotIn("V2 minus V0", verdict)

    def test_smoke_failure_rows_render_the_evaluation_cohort_not_parent_split(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_audit_gate(root)
            self._write(
                root,
                "tables/baselines.csv",
                "producing_run_id,cohort,regime,candidate_cap,baseline_id,method,n_molecules,mrr_at_25\n"
                "smoke-run,smoke,R1,200,B0,mass-only,2,0.0\n",
            )
            self._write(
                root,
                "tables/candidate_failure_accounting.csv",
                "producing_run_id,query_id,cohort,regime,candidate_cap,B0_failure_stage\n"
                "smoke-run,q1,development,R1,200,answer_absent_full_P0\n"
                "smoke-run,q2,development,R1,200,answer_ranked_top25\n",
            )

            _, full = self._render(root)
            failure_section = self._section(full, "### Failure-stage evidence", "Absent aggregate failure attribution")

            self.assertIn("| smoke-run | smoke / development |", failure_section)
            self.assertNotIn("| smoke-run | development |", failure_section)


    def test_held_out_b0_shortlist_shortfall_selects_coverage_with_expansion_caveat(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_audit_gate(root)
            self._write(
                root,
                "tables/baselines.csv",
                "producing_run_id,cohort,regime,candidate_cap,baseline_id,method,n_molecules,full_pool_coverage,mass_eligible_coverage,shortlist_coverage,conditional_mrr_at_25,conditional_hit_at_1,mrr_at_25,hit_at_1,hit_at_5,hit_at_10,hit_at_25\n"
                "confirm-b0,confirmation,R2,200,B0,quality-single,512,0.58,0.58,0.51,0.66,0.53,0.34,0.27,0.34,0.34,0.34\n",
            )

            decision, _ = self._render(root)

            self.assertIn("Candidate coverage is the most defensible immediate premise", decision)
            self.assertIn("P0 shortlist survival is 0.5100", decision)
            self.assertIn("does not establish that any particular P1 source or generator will improve accuracy", decision)


    def test_advanced_derived_audit_tables_do_not_override_passed_immutable_gate(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_audit_gate(root)
            self._write(root, "tables/data_inventory.csv", "current\n")
            self._write(
                root,
                "manifests/stage_checkpoints/audit.json",
                json.dumps(
                    {
                        "stage": "audit",
                        "status": "completed",
                        "artifact_hashes": {"tables/data_inventory.csv": "0" * 64},
                    }
                )
                + "\n",
            )
            self._write(
                root,
                "tables/baselines.csv",
                "producing_run_id,cohort,regime,candidate_cap,baseline_id,method,n_molecules,shortlist_coverage,mrr_at_25\n"
                "confirm-b0,confirmation,R2,200,B0,quality-single,512,0.51,0.34\n",
            )

            decision, full = self._render(root)

            self.assertIn("Candidate coverage is the most defensible immediate premise", decision)
            self.assertIn("expected derived/append-only artifacts advanced", full)
            self.assertNotIn("recorded artifact hashes changed", full)

    def test_multiview_common_eligible_denominator_fills_blank_legacy_column(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_audit_gate(root)
            selection = {
                "status": "frozen_development_selection_not_confirmation_evidence",
                "view_filter_version": "primary-exact-polarity-adduct-v1",
                "selected": {
                    "baseline": "V0",
                    "comparison": "V1-V0",
                    "method": "V1",
                    "candidate_cap": 200,
                    "regime": "R2",
                    "view_budget": "all",
                },
            }
            selection_path = self._write(
                root, "manifests/multiview_selection.json", json.dumps(selection) + "\n"
            )
            selection_sha256 = hashlib.sha256(selection_path.read_bytes()).hexdigest()
            self._write(
                root,
                "tables/baselines.csv",
                "producing_run_id,cohort,regime,candidate_cap,baseline_id,method,n_molecules,shortlist_coverage,mrr_at_25\n"
                "confirm-b0,confirmation,R2,200,B0,quality-single,512,0.51,0.34\n",
            )
            self._write(
                root,
                "tables/paired_comparisons.csv",
                "producing_run_id,cohort,regime,candidate_cap,view_budget,comparison,n_molecules,n_common_eligible,mrr_delta,ci95_low,ci95_high,n_improved,n_worsened,status,candidate_universe_fixed,calibration_evaluation_status,view_filter_version,frozen_selection_manifest,frozen_selection_manifest_sha256,frozen_selection_comparison\n"
                f"confirm-mv,confirmation,R2,200,all,V1-V0,,120,0.03,0.01,0.05,60,20,paired_bootstrap_complete,True,confirmation_frozen_development_calibration,primary-exact-polarity-adduct-v1,manifests/multiview_selection.json,{selection_sha256},V1-V0\n",
            )

            decision, _ = self._render(root)

            self.assertIn("N=120", decision)


if __name__ == "__main__":
    unittest.main()
