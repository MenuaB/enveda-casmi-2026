from __future__ import annotations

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


if __name__ == "__main__":
    unittest.main()
