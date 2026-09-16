from __future__ import annotations

import json
import tempfile
from pathlib import Path
import unittest

from casmi_exp001.report import write_reports


CONFIG = {
    "decision_screening": {
        "candidate_survival_fraction_for_ranker": 0.70,
        "conditional_hit1_below_for_ranker": 0.50,
        "min_multiview_confirmation_identities": 100,
        "multiview_mrr_gain_absolute": 0.02,
    }
}


class ReportStageTest(unittest.TestCase):
    def _write(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_renders_saved_metrics_without_filling_missing_stages(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write(
                root / "tables" / "baselines.csv",
                "method,cohort,regime,pool,n_molecules,full_pool_coverage,mass_filter_coverage,shortlist_coverage,conditional_mrr_at_25,conditional_hit_at_1,mrr_at_25,hit_at_1,hit_at_5,hit_at_10,hit_at_25,seconds_per_molecule,failures\n"
                "entropy,smoke,R2,reference,64,0.75,0.70,0.60,0,0.25,0,0,0,0,0,0.125,0\n",
            )
            self._write(
                root / "tables" / "paired_comparisons.csv",
                "baseline_method,comparison_method,cohort,regime,n_molecules,delta_mrr_at_25,ci_low,ci_high,n_improved,n_worsened\n"
                "quality_single,mean_score,development,R2,64,0.01,-0.02,0.04,20,15\n",
            )
            self._write(
                root / "manifests" / "data_manifest.json", "{}\n")
            self._write(
                root / "manifests" / "splits_manifest.json", "{}\n")
            self._write(
                root / "docs" / "SOURCE_LOG.md",
                "Score is molecule-level MRR@25 with tautomer canonicalization and InChIKey14 matching.\n",
            )
            result = write_reports(
                root=root,
                config=CONFIG,
                config_path=root / "configs" / "exp001.yaml",
                run=None,
                cohort="all",
                regime="not-applicable",
            )
            self.assertEqual(len(result["artifacts"]), 2)
            decision = (root / "reports" / "EXP001_DECISION.md").read_text(encoding="utf-8")
            full = (root / "reports" / "EXP001_FULL_REPORT.md").read_text(encoding="utf-8")
            self.assertIn("0.7500 / 0.6000", decision)
            self.assertIn("0.0000", full)
            self.assertIn("No model execution/support record: **not run**.", full)
            self.assertIn("official specification", full)
            self.assertIn("ion_audit.csv`: **not run**.", full)
            self.assertNotIn("0.266", decision)

    def test_invalid_metric_is_flagged_not_interpreted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write(
                root / "tables" / "baselines.csv",
                "method,cohort,regime,n,mrr_at_25\n"
                "mass_only,smoke,R1,64,nan\n",
            )
            write_reports(
                root=root,
                config=CONFIG,
                config_path=root / "configs" / "exp001.yaml",
                run=None,
                cohort="all",
                regime="not-applicable",
            )
            full = (root / "reports" / "EXP001_FULL_REPORT.md").read_text(encoding="utf-8")
            self.assertIn("invalid (`nan`)", full)
            self.assertIn("is not finite (`nan`)", full)


    def test_renders_multiview_failure_accounting_and_audit_gate(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write(
                root / "tables" / "baselines.csv",
                "method,cohort,regime,n_molecules,full_pool_coverage,mass_eligible_coverage,shortlist_coverage,conditional_mrr_at_25,conditional_hit_at_1,mrr_at_25,hit_at_1,hit_at_5,hit_at_10,hit_at_25\n"
                "fallback,confirmation,R2,120,0.8,0.8,0.75,0.2,0.3,0.15,0.1,0.1,0.1,0.1\n",
            )
            pair_rows = [
                "comparison,cohort,regime,n_common_eligible,mrr_delta,ci95_low,ci95_high,n_improved,n_worsened,status",
                *(
                    f"{method}-V0,confirmation,R2,120,0.03,0.01,0.05,60,20,paired_bootstrap_complete"
                    for method in ("V1", "V2", "V3", "V4", "V5", "O1")
                ),
            ]
            self._write(root / "tables" / "paired_comparisons.csv", "\n".join(pair_rows) + "\n")
            multiview_rows = [
                "baseline_id,cohort,regime,candidate_cap,view_budget,n_molecules,n_common_eligible,n_fallback_to_V0,mrr_at_25,hit_at_1,candidate_universe_fixed,calibration_evaluation_status,notes",
                *(
                    f"{method},confirmation,R2,200,all,120,120,0,0.2,0.1,True,confirmation_frozen,{method} note"
                    for method in ("V0", "V1", "V2", "V3", "V4", "V5", "O1")
                ),
            ]
            self._write(root / "tables" / "multiview.csv", "\n".join(multiview_rows) + "\n")
            self._write(
                root / "tables" / "candidate_failure_accounting.csv",
                "producing_run_id,query_id,cohort,regime,candidate_cap,B0_failure_stage,B1_failure_stage,B2_failure_stage\n"
                "run-multi,q1,confirmation,R2,200,answer_absent_full_P0,answer_present_but_not_ranked_top25,answer_ranked_top25\n"
                "run-multi,q2,confirmation,R2,200,answer_ranked_top25,answer_ranked_top25,answer_ranked_top25\n",
            )
            self._write(root / "manifests" / "data_manifest.json", "{}\n")
            self._write(root / "manifests" / "audit_manifest.json", "{}\n")
            self._write(root / "manifests" / "splits_manifest.json", "{}\n")
            self._write(
                root / "manifests" / "audit_validation_manifest.json",
                json.dumps(
                    {
                        "validation_status": "passed",
                        "audit_key": "audit-test",
                        "validation_key": "validation-test",
                        "row_metadata_integrity": {"usable_labeled_rows": 120},
                        "identity_alignment_compatibility": {
                            "status": "incompatible_auxiliary_identity_mismatch",
                            "official_identity_matches": 100,
                            "official_identity_mismatches": 20,
                        },
                    }
                )
                + "\n",
            )
            self._write(
                root / "docs" / "SOURCE_LOG.md",
                "Score is molecule-level MRR@25 with tautomer canonicalization and InChIKey14 matching.\n",
            )
            result = write_reports(
                root=root,
                config=CONFIG,
                config_path=root / "configs" / "exp001.yaml",
                run=None,
                cohort="all",
                regime="not-applicable",
            )
            decision = (root / "reports" / "EXP001_DECISION.md").read_text(encoding="utf-8")
            full = (root / "reports" / "EXP001_FULL_REPORT.md").read_text(encoding="utf-8")
            self.assertEqual(result["summary"]["multiview_rows"], 7)
            self.assertEqual(result["summary"]["candidate_failure_summary_rows"], 5)
            self.assertEqual(result["summary"]["audit_validation_status"], "passed")
            self.assertIn("**Audit-artifact validation gate: passed.**", decision)
            self.assertIn("does **not** compare with an executable official scorer", full)
            self.assertIn("`tables/multiview.csv`", full)
            self.assertIn("| V0 | V1 | V1-V0 | confirmation | R2 | 120 |", full)
            self.assertIn("| V0 | O1 | O1-V0 | confirmation | R2 | 120 |", full)
            self.assertIn("| O1 | confirmation | R2 | 200 | all | 120 |", full)
            self.assertIn("| run-multi | confirmation | R2 | 200 | B0 | answer_absent_full_P0 | 1 / 2 |", full)
            self.assertIn("100 auxiliary-field matches; 20 auxiliary-field mismatches", full)
            self.assertEqual(full.count("### Next experiment"), 1)

    def test_failed_audit_validation_gate_blocks_interpretation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write(
                root / "tables" / "baselines.csv",
                "method,cohort,regime,n_molecules,mrr_at_25\n"
                "mass_only,smoke,R2,64,0.1\n",
            )
            self._write(root / "manifests" / "audit_manifest.json", "{}\n")
            self._write(
                root / "manifests" / "audit_validation_manifest.json",
                '{"validation_status": "failed", "audit_key": "audit-test"}\n',
            )
            write_reports(
                root=root,
                config=CONFIG,
                config_path=root / "configs" / "exp001.yaml",
                run=None,
                cohort="all",
                regime="not-applicable",
            )
            decision = (root / "reports" / "EXP001_DECISION.md").read_text(encoding="utf-8")
            full = (root / "reports" / "EXP001_FULL_REPORT.md").read_text(encoding="utf-8")
            self.assertIn("**Audit-artifact validation gate: failed.**", decision)
            self.assertIn("not eligible for an interpretive claim", full)
            self.assertIn("establish official scorer fidelity", decision)
            self.assertEqual(full.count("### Next experiment"), 1)


if __name__ == "__main__":
    unittest.main()
