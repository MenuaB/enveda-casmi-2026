"""Small integrity tests for the supplied utilities, not scientific experiments."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("inspect_parquet", ROOT / "scripts/inspect_parquet.py")
inspection = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inspection)
try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:
    pa = None


@unittest.skipIf(pa is None, "pyarrow not installed")
class ParquetInventoryTest(unittest.TestCase):
    def test_metadata_and_bounded_scan(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.parquet"
            table = pa.table({"source": ["a", None, "b", "c", "d"],
                              "peaks": [[1.0], [], None, [2.0, 3.0], [4.0]]})
            pq.write_table(table, path, row_group_size=2)
            footer = inspection.inspect(path)
            self.assertEqual(footer["rows"], 5)
            self.assertEqual(len(footer["row_groups"]), 3)
            self.assertIsNone(footer["scan"])
            scanned = inspection.inspect(path, scan_rows=3, columns=["source"], hash_file=True)
            self.assertEqual(scanned["scan"]["observed_rows"], 3)
            self.assertEqual(scanned["scan"]["top_level_null_counts"], {"source": 1})
            self.assertEqual(len(scanned["sha256"]), 64)
            self.assertEqual(inspection.inspect(path, scan_rows=100)["scan"]["observed_rows"], 5)
            with self.assertRaises(ValueError):
                inspection.inspect(path, columns=["unknown"])
            with self.assertRaises(ValueError):
                inspection.inspect(path, scan_rows=-1)


class PreflightTest(unittest.TestCase):
    def test_token_value_not_in_report(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "preflight.json"
            sentinel = "FAKE_TOKEN_FOR_LOCAL_TEST_ONLY_123456"
            env = dict(os.environ)
            env["KAGGLE_API_TOKEN"] = sentinel
            result = subprocess.run([sys.executable, str(ROOT / "scripts/preflight.py"),
                                     "--output", str(output)], env=env,
                                    capture_output=True, text=True, check=True)
            content = output.read_text()
            self.assertNotIn(sentinel, content + result.stdout + result.stderr)
            self.assertTrue(json.loads(content)["credential_presence_only"]["KAGGLE_API_TOKEN"])


if __name__ == "__main__":
    unittest.main()
