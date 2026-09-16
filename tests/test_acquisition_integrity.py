"""Regression tests for official acquisition integrity gates.

These tests use synthetic byte-sized files only. They validate provenance and
file-completeness behavior, not the competition data or scientific results.
"""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from casmi_exp001.data import (
    _complete_staged_file,
    _partial_marker,
    _promote_immutable,
    _required_listing_files,
    _revalidate_pinned_release,
    _validate_expected_file,
    _write_staging_sidecar,
    parse_kaggle_listing,
)
from casmi_exp001.util import sha256_file


COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
ACTUAL_CAPTURED_LISTING = """name,size,creationDate
sample_submission.csv,43619,2026-09-15 14:32:27.860000
test.parquet,4848729,2026-09-15 14:32:31.106000
train.parquet,3033286496,2026-09-15 14:33:35.886000
"""

# Small artifacts keep the staging tests fast; they are not a data sample.
SYNTHETIC_LISTING = """name,size,creationDate
sample_submission.csv,5,2026-09-15 14:32:27.860000
test.parquet,12,2026-09-15 14:32:31.106000
train.parquet,12,2026-09-15 14:33:35.886000
"""


def _valid_parquet_bytes() -> bytes:
    return b"PAR1ABCDPAR1"


class KaggleListingParseTest(unittest.TestCase):
    def test_captured_listing_parses_exact_names_and_byte_counts(self) -> None:
        listing = parse_kaggle_listing(ACTUAL_CAPTURED_LISTING)
        expected = _required_listing_files(listing)
        self.assertEqual(
            list(expected), ["sample_submission.csv", "test.parquet", "train.parquet"]
        )
        self.assertEqual(expected["train.parquet"].byte_count, 3033286496)
        self.assertEqual(
            expected["train.parquet"].creation_date, "2026-09-15 14:33:35.886000"
        )
        self.assertEqual(listing.sha256, '9d4108014f677ae9a6f7080c2eb308df8e245e5defc9160f1059dad4b9b145de')

    def test_similar_substring_is_not_accepted_as_the_required_name(self) -> None:
        altered = ACTUAL_CAPTURED_LISTING.replace("train.parquet,3033286496", "old_train.parquet,3033286496")
        with self.assertRaisesRegex(RuntimeError, "train.parquet"):
            _required_listing_files(parse_kaggle_listing(altered))

    def test_unsafe_or_non_integral_listing_row_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsafe"):
            parse_kaggle_listing("name,size\n../../train.parquet,12\n")
        with self.assertRaisesRegex(ValueError, "non-integer"):
            parse_kaggle_listing("name,size\ntrain.parquet,12.0\n")


class StagingIntegrityTest(unittest.TestCase):
    def _listing_and_expected(self):
        listing = parse_kaggle_listing(SYNTHETIC_LISTING)
        return listing, _required_listing_files(listing)["train.parquet"]

    def test_staging_reuse_requires_matching_sidecar_no_marker_and_valid_parquet(self) -> None:
        listing, expected = self._listing_and_expected()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            downloads = root / "data" / "downloads"
            arbitrary = downloads / "staging_20260916T000000Z_arbitrary"
            arbitrary.mkdir(parents=True)
            (arbitrary / expected.filename).write_bytes(_valid_parquet_bytes())
            self.assertIsNone(_complete_staged_file(root, COMPETITION, listing, expected))

            staged = downloads / "staging_20260916T000001Z_bound"
            staged.mkdir()
            _write_staging_sidecar(staged, COMPETITION, listing)
            candidate = staged / expected.filename
            candidate.write_bytes(_valid_parquet_bytes())
            _partial_marker(candidate).touch()
            self.assertIsNone(_complete_staged_file(root, COMPETITION, listing, expected))

            _partial_marker(candidate).unlink()
            self.assertEqual(
                _complete_staged_file(root, COMPETITION, listing, expected), candidate
            )

    def test_staging_sidecar_is_bound_to_exact_listing_digest(self) -> None:
        listing, expected = self._listing_and_expected()
        changed_listing = parse_kaggle_listing(
            SYNTHETIC_LISTING.replace("14:33:35.886000", "14:33:36.000000")
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            staged = root / "data" / "downloads" / "staging_20260916T000001Z_bound"
            staged.mkdir(parents=True)
            _write_staging_sidecar(staged, COMPETITION, listing)
            (staged / expected.filename).write_bytes(_valid_parquet_bytes())
            changed_expected = _required_listing_files(changed_listing)["train.parquet"]
            self.assertIsNone(
                _complete_staged_file(root, COMPETITION, changed_listing, changed_expected)
            )

    def test_expected_file_rejects_wrong_size_or_parquet_footer(self) -> None:
        listing, expected = self._listing_and_expected()
        del listing
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / expected.filename
            path.write_bytes(b"PAR1BAD")
            with self.assertRaisesRegex(ValueError, "Expected 12 bytes"):
                _validate_expected_file(path, expected, require_no_partial_marker=True)
            path.write_bytes(b"PAR1ABCDNOPE")
            with self.assertRaisesRegex(ValueError, "header/footer"):
                _validate_expected_file(path, expected, require_no_partial_marker=True)

    def test_partial_file_cannot_be_promoted(self) -> None:
        listing, expected = self._listing_and_expected()
        del listing
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            staged = root / "data" / "downloads" / "staging_20260916T000001Z_bound"
            staged.mkdir(parents=True)
            candidate = staged / expected.filename
            candidate.write_bytes(_valid_parquet_bytes())
            _partial_marker(candidate).touch()
            with self.assertRaisesRegex(ValueError, "marked partial"):
                _promote_immutable(root, candidate, expected)
            self.assertTrue(candidate.exists())
            self.assertFalse((root / "data" / "raw").exists())


class PinnedReleaseCompatibilityTest(unittest.TestCase):
    def test_existing_pinned_release_is_revalidated_against_listing_and_hash(self) -> None:
        listing = parse_kaggle_listing(SYNTHETIC_LISTING)
        expected = _required_listing_files(listing)["train.parquet"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            provisional = root / "provisional.parquet"
            provisional.write_bytes(_valid_parquet_bytes())
            digest = sha256_file(provisional)
            raw = root / "data" / "raw" / f"release-{digest[:16]}" / expected.filename
            raw.parent.mkdir(parents=True)
            provisional.replace(raw)
            manifest = {
                "records": [
                    {
                        "role": "official_labeled_training",
                        "bytes": expected.byte_count,
                        "sha256": digest,
                        "path": str(raw),
                    }
                ]
            }
            manifest_path = root / "manifests" / "data_manifest.json"
            manifest_path.parent.mkdir()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(
                _revalidate_pinned_release(root, "official_labeled_training", expected),
                (raw, digest),
            )
            raw.write_bytes(b"PAR1WXYZPAR1")
            with self.assertRaisesRegex(RuntimeError, "hash mismatch"):
                _revalidate_pinned_release(root, "official_labeled_training", expected)


if __name__ == "__main__":
    unittest.main()
