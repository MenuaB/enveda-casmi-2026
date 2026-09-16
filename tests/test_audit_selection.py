"""Synthetic tests for corrected audit/split helper semantics.

These fixtures deliberately avoid reading the CASMI release.  They verify the
selection invariants only; they are not evidence about the data or accuracy.
"""

from __future__ import annotations

from collections import Counter
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from casmi_exp001.audit import (
    AuditIntegrityError,
    _audit_key,
    _choose_query_group,
    _identity_alignment_compatibility,
    _normalization_map_summary,
    _path,
    _require_usable_normalization_map,
    _split_key,
    _verify_normalizer_readiness,
    validate_audit_output,
)
from casmi_exp001.data import resolve_columns
from casmi_exp001.normalization import NormalizationError
from casmi_exp001.util import sha256_file
from casmi_exp001.run import STAGE_TARGETS


def _row(
    row_index: int,
    *,
    group: str = "source|identity:QUERY",
    content_hash: str | None,
    quality: float = 1.0,
    usable: bool = True,
    energy_class: str = "singleton",
    collision_energy_json: str | None = "[10.0]",
) -> dict[str, object]:
    return {
        "row_index": row_index,
        "group_key": group,
        "content_hash": content_hash,
        "quality": quality,
        "usable": usable,
        "energy_class": energy_class,
        "collision_energy_json": collision_energy_json,
    }


class QueryGroupSelectionTest(unittest.TestCase):
    def test_filters_unusable_deduplicates_content_and_prioritizes_energy_diversity(self) -> None:
        rows = [
            _row(0, content_hash="same", quality=0.1),
            _row(1, content_hash="same", quality=0.99),
            _row(2, content_hash="same-energy-second", quality=0.98),
            _row(3, content_hash="energy-20", quality=0.30, collision_energy_json="[20.0]"),
            _row(4, content_hash="merged", quality=0.20, energy_class="merged", collision_energy_json="[10.0,20.0]"),
            _row(5, content_hash="missing", quality=0.10, energy_class="missing", collision_energy_json=None),
            _row(6, content_hash="bad-spectrum", quality=1.0, usable=False),
            _row(7, content_hash=None, quality=1.0, usable=True),
        ]
        group, selected, accounting = _choose_query_group(rows, max_views=4)
        self.assertEqual(group, "source|identity:QUERY")
        self.assertEqual(accounting["views_usable_before_content_dedup"], 6)
        self.assertEqual(accounting["views_after_content_dedup_before_cap"], 5)
        self.assertEqual(accounting["energy_conditions_before_cap"], 4)
        self.assertEqual(
            [row["content_hash"] for row in selected],
            ["same", "energy-20", "merged", "missing"],
        )
        self.assertEqual(selected[0]["row_index"], 1)
        self.assertNotIn("same-energy-second", [row["content_hash"] for row in selected])
        self.assertNotIn("bad-spectrum", [row["content_hash"] for row in selected])

    def test_group_choice_uses_deduplicated_usable_content_not_raw_row_count(self) -> None:
        rows = [
            _row(0, group="raw-heavy", content_hash="duplicate", quality=0.2),
            _row(1, group="raw-heavy", content_hash="duplicate", quality=0.3),
            _row(2, group="raw-heavy", content_hash="duplicate", quality=0.4),
            _row(3, group="diverse", content_hash="first", quality=0.5),
            _row(4, group="diverse", content_hash="second", quality=0.6, collision_energy_json="[20.0]"),
            _row(5, group="diverse", content_hash="unusable", quality=1.0, usable=False),
        ]
        group, selected, accounting = _choose_query_group(rows, max_views=16)
        self.assertEqual(group, "diverse")
        self.assertEqual([row["content_hash"] for row in selected], ["second", "first"])
        self.assertEqual(accounting["views_usable_before_content_dedup"], 2)
        self.assertEqual(accounting["views_after_content_dedup_before_cap"], 2)

    def test_rejects_rows_without_usable_content_hashes(self) -> None:
        with self.assertRaisesRegex(ValueError, "No usable content-hashed"):
            _choose_query_group(
                [
                    _row(0, content_hash="present", usable=False),
                    _row(1, content_hash=None, usable=True),
                ],
                max_views=16,
            )


class AuditSplitHelperTest(unittest.TestCase):
    def test_path_and_immutable_key_helpers_are_deterministic_and_sensitive(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config_path = root / "exp001.yaml"
            config_path.write_text("seed: 123\n", encoding="utf-8")
            self.assertEqual(_path(root, "data/processed/audit"), root / "data/processed/audit")
            absolute = root / "already-absolute"
            self.assertEqual(_path(root, str(absolute)), absolute)
            audit_key = _audit_key("a" * 64, config_path)
            self.assertEqual(audit_key, _audit_key("a" * 64, config_path))
            self.assertNotEqual(audit_key, _audit_key("b" * 64, config_path))
            self.assertRegex(audit_key, r"^[0-9a-f]{16}$")
            audit = {"training_sha256": "a" * 64, "audit_key": audit_key}
            split_key = _split_key(audit, config_path)
            self.assertEqual(split_key, _split_key(audit, config_path))
            self.assertNotEqual(split_key, _split_key({**audit, "audit_key": "different"}, config_path))


class AuditIntegrityGuardTest(unittest.TestCase):
    _IDENTITY = "ABCDEFGHIJKLMN"

    def test_row_level_malformed_structure_remains_quarantinable(self) -> None:
        summary = _normalization_map_summary(
            {
                "CCO": {
                    "identity": self._IDENTITY,
                    "canonical_tautomer_smiles": "CCO",
                    "normalization_error": None,
                },
                "not-a-smiles": {
                    "identity": None,
                    "canonical_tautomer_smiles": None,
                    "normalization_error": "RDKit could not parse SMILES 'not-a-smiles'.",
                },
            }
        )
        self.assertEqual(summary["scored_identity_structure_strings"], 1)
        self.assertEqual(summary["quarantined_structure_strings"], 1)
        self.assertEqual(summary["error_categories"], {"malformed_structure": 1})
        _require_usable_normalization_map(summary)

    def test_zero_normalized_structures_is_fatal(self) -> None:
        summary = _normalization_map_summary(
            {
                "not-a-smiles": {
                    "identity": None,
                    "canonical_tautomer_smiles": None,
                    "normalization_error": "RDKit could not generate an InChIKey for 'not-a-smiles'.",
                }
            }
        )
        with self.assertRaisesRegex(AuditIntegrityError, "No release structure produced a scored identity"):
            _require_usable_normalization_map(summary)

    def test_known_good_normalizer_failure_is_not_quarantined(self) -> None:
        with patch("casmi_exp001.audit.require_official_rdkit_version"), patch(
            "casmi_exp001.audit.normalize_smiles",
            side_effect=NormalizationError("RDKit could not generate an InChIKey for 'CCO'."),
        ):
            with self.assertRaisesRegex(AuditIntegrityError, "known-good CCO sentinel"):
                _verify_normalizer_readiness()

    def test_identity_alignment_status_is_explicit(self) -> None:
        compatible = _identity_alignment_compatibility(
            {"source_a": Counter(provided=3, valid_format=2, match=2, mismatch=0, missing_or_invalid=1)},
            valid_labeled_rows=3,
        )
        self.assertEqual(compatible["status"], "compatible_all_valid_auxiliary_identities_match")
        self.assertEqual(compatible["agreement_fraction_among_valid_provided"], 1.0)

        mismatch = _identity_alignment_compatibility(
            {"source_a": Counter(provided=2, valid_format=2, match=1, mismatch=1)},
            valid_labeled_rows=2,
        )
        self.assertEqual(mismatch["status"], "incompatible_auxiliary_identity_mismatch")
        self.assertEqual(mismatch["official_identity_mismatches"], 1)

    def test_audit_validate_stage_is_routable(self) -> None:
        self.assertEqual(STAGE_TARGETS["audit_validate"], "casmi_exp001.audit:validate_audit_output")


try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:  # pragma: no cover - bootstrap environments may omit Arrow.
    pa = None
    pq = None


@unittest.skipIf(pa is None, "pyarrow not installed")
class AuditValidationArtifactTest(unittest.TestCase):
    def test_validator_reuses_map_and_records_auxiliary_identity_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data_path = root / "data" / "raw" / "train.parquet"
            data_path.parent.mkdir(parents=True)
            release_schema = pa.schema(
                [
                    pa.field("normalized_smiles", pa.string()),
                    pa.field("ingest_lib", pa.string()),
                    pa.field("inchikey14", pa.string()),
                    pa.field("adduct", pa.string()),
                    pa.field("precursor_mz", pa.float64()),
                    pa.field("ms2_mzs", pa.list_(pa.float64())),
                    pa.field("ms2_normalized_intensities", pa.list_(pa.float64())),
                    pa.field("ionization_mode", pa.string()),
                    pa.field("collision_energy_ev", pa.list_(pa.float64())),
                ]
            )
            identity = "ABCDEFGHIJKLMN"
            pq.write_table(
                pa.Table.from_pylist(
                    [
                        {
                            "normalized_smiles": "CCO",
                            "ingest_lib": "fixture_source",
                            "inchikey14": identity,
                            "adduct": "[M+H]+",
                            "precursor_mz": 47.0,
                            "ms2_mzs": [20.0],
                            "ms2_normalized_intensities": [1.0],
                            "ionization_mode": "positive",
                            "collision_energy_ev": [10.0],
                        }
                    ],
                    schema=release_schema,
                ),
                data_path,
            )
            columns = resolve_columns(release_schema)
            processed = root / "data" / "processed"
            processed.mkdir(parents=True)
            map_path = processed / "structure-map.parquet"
            pq.write_table(
                pa.Table.from_pylist(
                    [
                        {
                            "normalized_smiles": "CCO",
                            "identity": identity,
                            "canonical_tautomer_smiles": "CCO",
                            "normalization_error": None,
                        }
                    ],
                    schema=pa.schema(
                        [
                            pa.field("normalized_smiles", pa.string()),
                            pa.field("identity", pa.string()),
                            pa.field("canonical_tautomer_smiles", pa.string()),
                            pa.field("normalization_error", pa.string()),
                        ]
                    ),
                ),
                map_path,
            )
            row_metadata = processed / "row_metadata.parquet"
            pq.write_table(
                pa.Table.from_pylist(
                    [{"identity": identity, "usable": True}],
                    schema=pa.schema([pa.field("identity", pa.string()), pa.field("usable", pa.bool_())]),
                ),
                row_metadata,
            )
            label_quarantine = processed / "label_quarantine.parquet"
            pq.write_table(
                pa.Table.from_pylist([], schema=pa.schema([pa.field("reason", pa.string())])),
                label_quarantine,
            )
            identity_index = processed / "identity_index.parquet"
            p0_snapshot = processed / "p0_source_snapshot.parquet"
            identity_index.write_text("fixture identity index\n", encoding="utf-8")
            p0_snapshot.write_text("fixture P0 snapshot\n", encoding="utf-8")
            artifact_paths = {
                "structure_identity_map": map_path,
                "row_metadata": row_metadata,
                "identity_index": identity_index,
                "p0_source_snapshot": p0_snapshot,
                "label_quarantine": label_quarantine,
            }
            audit_key = "fixture-audit-key"
            relative = {name: str(path.relative_to(root)) for name, path in artifact_paths.items()}
            audit = {
                "audit_key": audit_key,
                "training_sha256": "fixture-training-sha",
                "rows_scanned": 1,
                "valid_labeled_rows": 1,
                "invalid_labeled_rows": 0,
                "unique_input_structure_strings": 1,
                "unique_scored_identities": 1,
                "columns": columns.as_dict(),
                "paths": relative,
                **{name: value for name, value in relative.items() if name != "structure_identity_map"},
                "artifact_sha256": {name: sha256_file(path) for name, path in artifact_paths.items()},
            }
            manifests = root / "manifests"
            immutable = manifests / "audits" / f"audit-{audit_key}.json"
            immutable.parent.mkdir(parents=True)
            encoded = json.dumps(audit, sort_keys=True)
            immutable.write_text(encoded, encoding="utf-8")
            (manifests / "audit_manifest.json").write_text(encoded, encoding="utf-8")
            (manifests / "data_manifest.json").write_text(
                json.dumps(
                    {
                        "records": [
                            {
                                "role": "official_labeled_training",
                                "path": str(data_path.relative_to(root)),
                                "sha256": "fixture-training-sha",
                                "bytes": data_path.stat().st_size,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            with patch(
                "casmi_exp001.audit._verify_normalizer_readiness",
                return_value={"status": "fixture-ready"},
            ):
                outcome = validate_audit_output(
                    root=root,
                    config={"data": {"arrow_batch_rows": 8}},
                    config_path=root / "configs" / "exp001.yaml",
                    run=SimpleNamespace(run_id="fixture-run"),
                    cohort="all",
                    regime="not-applicable",
                )
            validation = json.loads(Path(outcome["artifacts"][0]).read_text(encoding="utf-8"))
            self.assertEqual(validation["validation_status"], "passed")
            self.assertEqual(validation["release_provenance"]["provided_identity_field"], "inchikey14")
            self.assertEqual(
                validation["identity_alignment_compatibility"]["status"],
                "compatible_all_valid_auxiliary_identities_match",
            )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
