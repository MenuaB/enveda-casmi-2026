"""Failure-resilient stage-ledger tests."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from casmi_exp001.util import (
    StageRun,
    managed_stage,
    reconcile_orphaned_stage_run,
    sha256_file,
)


class StageLedgerRecoveryTest(unittest.TestCase):
    def _run(self, root: Path) -> StageRun:
        config = root / "configs" / "exp001.yaml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text("seed: 17\n", encoding="utf-8")
        return StageRun(
            root=root,
            stage="audit",
            config_path=config,
            command="python -m casmi_exp001.run --stage audit",
            cohort="smoke",
            regime="R2",
            normalizer_version="fixture-normalizer",
        )

    @staticmethod
    def _ledger(root: Path) -> list[dict[str, object]]:
        return [
            json.loads(line)
            for line in (root / "manifests" / "experiment_ledger.jsonl").read_text(
                encoding="utf-8"
            ).splitlines()
        ]

    def test_keyboard_interrupt_records_cancelled_and_reraises(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = self._run(root)
            with self.assertRaises(KeyboardInterrupt):
                with managed_stage(run, seed=17):
                    raise KeyboardInterrupt()

            records = self._ledger(root)
            self.assertEqual([record["event"] for record in records], ["started", "cancelled"])
            self.assertEqual(records[-1]["seed"], 17)
            self.assertEqual(records[-1]["error_summary"], "KeyboardInterrupt")
            terminal = json.loads((run.directory / "run_terminal.json").read_text(encoding="utf-8"))
            self.assertEqual(terminal["event"], "cancelled")

    def test_reconcile_preserves_start_metadata_hashes_artifacts_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = self._run(root)
            run.start(seed=17)
            started = json.loads((run.directory / "run_started.json").read_text(encoding="utf-8"))
            artifact = root / "tables" / "partial.csv"
            artifact.parent.mkdir(parents=True)
            artifact.write_text("metric,value\ncoverage,0.5\n", encoding="utf-8")

            terminal = reconcile_orphaned_stage_run(
                root,
                run.run_id,
                status="cancelled",
                artifact_paths=[artifact],
                error_summary="operator cancelled after safe archive",
            )
            self.assertEqual(terminal["event"], "cancelled")
            self.assertEqual(terminal["started_timestamp_utc"], started["timestamp_utc"])
            for field in (
                "run_id",
                "stage",
                "command",
                "cohort",
                "regime",
                "seed",
                "config_sha256",
                "normalizer_version",
            ):
                self.assertEqual(terminal[field], started[field])
            self.assertEqual(terminal["artifact_hashes"]["tables/partial.csv"], sha256_file(artifact))

            later = root / "tables" / "later.csv"
            later.write_text("not added\n", encoding="utf-8")
            repeated = reconcile_orphaned_stage_run(
                root, run.run_id, status="failed", artifact_paths=[later]
            )
            self.assertEqual(repeated, terminal)
            self.assertNotIn("tables/later.csv", repeated["artifact_hashes"])
            self.assertEqual(
                [record["event"] for record in self._ledger(root)],
                ["started", "cancelled"],
            )

    def test_reconcile_can_mark_an_orphan_failed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = self._run(root)
            run.start(seed=17)
            terminal = reconcile_orphaned_stage_run(root, run.run_id, status="failed")
            self.assertEqual(terminal["event"], "failed")
            self.assertIn("Recovered orphaned", terminal["error_summary"])


if __name__ == "__main__":
    unittest.main()
