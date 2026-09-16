"""Tests for the intentionally offline-safe model compatibility audit."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from casmi_exp001.compatibility import (
    LOCALLY_OBSERVED,
    OFFLINE_ENVIRONMENT_VARIABLE,
    UNTESTED,
    audit_compatibility,
    probe_remote_head,
)


class RemoteProbeTest(unittest.TestCase):
    def test_offline_override_does_not_start_git(self) -> None:
        with patch.dict(os.environ, {OFFLINE_ENVIRONMENT_VARIABLE: "1"}, clear=False):
            with patch("casmi_exp001.compatibility.subprocess.run") as run:
                result = probe_remote_head("https://github.com/example/project.git")
        run.assert_not_called()
        self.assertEqual(result["status"], "not_attempted_offline")
        self.assertIsNone(result["commit"])
        self.assertEqual(result["evidence_category"], UNTESTED)

    def test_timeout_is_a_nonfatal_untested_result(self) -> None:
        with patch(
            "casmi_exp001.compatibility.subprocess.run",
            side_effect=subprocess.TimeoutExpired("git", 1),
        ):
            result = probe_remote_head(
                "https://github.com/example/project.git", enabled=True, timeout_seconds=1
            )
        self.assertEqual(result["status"], "timed_out")
        self.assertIsNone(result["commit"])
        self.assertEqual(result["evidence_category"], UNTESTED)

    def test_success_pins_only_remote_head(self) -> None:
        digest = "a" * 40
        completed = subprocess.CompletedProcess(
            ["git", "ls-remote"], 0, stdout=f"{digest}\tHEAD\n", stderr=""
        )
        with patch("casmi_exp001.compatibility.subprocess.run", return_value=completed) as run:
            result = probe_remote_head("https://github.com/example/project.git", enabled=True)
        self.assertEqual(result["status"], "pinned_remote_head")
        self.assertEqual(result["commit"], digest)
        self.assertEqual(result["evidence_category"], LOCALLY_OBSERVED)
        command = run.call_args.args[0]
        self.assertEqual(command[:3], ["git", "ls-remote", "--exit-code"])
        self.assertEqual(command[-1], "HEAD")


class CompatibilityAuditTest(unittest.TestCase):
    def test_missing_prerequisites_write_compatibility_only_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.dict(os.environ, {OFFLINE_ENVIRONMENT_VARIABLE: "true"}, clear=False):
                outcome = audit_compatibility(
                    root=root,
                    config={"generation": {}},
                    config_path=root / "configs" / "exp001.yaml",
                    run=None,
                    cohort="all",
                    regime="not-applicable",
                )
            manifest_path = root / "manifests" / "asset_manifest.json"
            table_path = root / "tables" / "model_support.csv"
            self.assertEqual(outcome["summary"]["decision"], "compatibility_only")
            self.assertTrue(manifest_path.is_file())
            self.assertTrue(table_path.is_file())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["audit_mode"], "metadata_only_no_download_no_model_execution")
            self.assertFalse(
                manifest["input_readiness"]["raw_spectra"]["value"]["clean_raw_spectrum_path"]
            )
            self.assertFalse(
                manifest["input_readiness"]["deployable_formula"]["value"]["deployable_formula_path"]
            )
            self.assertFalse(manifest["input_readiness"]["allocated_gpu"]["value"]["allocated_gpu"])
            self.assertEqual([model["model"] for model in manifest["models"]], ["FRIGID", "MSFlow"])
            self.assertTrue(
                all(model["compatibility"]["status"] == "compatibility_only" for model in manifest["models"])
            )
            with table_path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([row["model"] for row in rows], ["FRIGID", "MSFlow"])
            self.assertTrue(all(row["compatibility_status"] == "compatibility_only" for row in rows))


if __name__ == "__main__":
    unittest.main()
