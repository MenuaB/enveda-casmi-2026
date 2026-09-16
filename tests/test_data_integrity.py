"""Focused regression tests for the concrete CASMI release schema helpers.

These fixtures intentionally use tiny in-memory Arrow batches. They never
read the competition release, so a successful test is not evidence about
experiment accuracy or data quality.
"""

from __future__ import annotations

import unittest

from casmi_exp001.data import (
    extract_peaks,
    peak_quality,
    resolve_columns,
    validate_train_schema_contract,
)

try:
    import pyarrow as pa
except ImportError:  # pragma: no cover - bootstrap environments may omit Arrow.
    pa = None


class _NamesOnlySchema:
    """The resolver needs only the top-level field-name contract."""

    def __init__(self, names: list[str]) -> None:
        self.names = names


# Exact names pinned in manifests/schema_train.json for the refreshed official
# release acquired on 2026-09-16. This is a schema compatibility fixture, not
# a sample of its rows.
OBSERVED_TRAIN_TOP_LEVEL_FIELDS = [
    "ingest_lib",
    "normalized_smiles",
    "inchikey",
    "inchikey14",
    "molecular_formula",
    "ionization_mode",
    "instrument_type",
    "adduct",
    "adduct_orig",
    "precursor_mz",
    "precursor_error_ppm",
    "ms2_mzs",
    "ms2_normalized_intensities",
    "num_peaks",
    "base_peak_intensity",
    "collision_energy_ev",
    "collision_energy_orig",
    "collision_energy_orig_units",
]


class ColumnResolutionTest(unittest.TestCase):
    def test_current_release_schema_resolves_expected_semantics(self) -> None:
        columns = resolve_columns(_NamesOnlySchema(OBSERVED_TRAIN_TOP_LEVEL_FIELDS))
        self.assertEqual(columns.smiles, "normalized_smiles")
        self.assertEqual(columns.source, "ingest_lib")
        self.assertEqual(columns.adduct, "adduct")
        self.assertEqual(columns.precursor_mz, "precursor_mz")
        self.assertEqual(columns.mz, "ms2_mzs")
        self.assertEqual(columns.intensity, "ms2_normalized_intensities")
        self.assertEqual(columns.collision_energy, "collision_energy_ev")
        self.assertEqual(columns.polarity, "ionization_mode")
        self.assertEqual(columns.formula, "molecular_formula")
        self.assertEqual(columns.provided_identity, "inchikey14")
        self.assertEqual(columns.as_dict()["provided_identity"], "inchikey14")
        self.assertIn("provided_identity", columns.as_dict())
        self.assertEqual(columns.instrument, "instrument_type")

    def test_canonical_adduct_wins_over_raw_original_value(self) -> None:
        columns = resolve_columns(
            _NamesOnlySchema(
                [
                    "normalized_smiles",
                    "adduct_orig",
                    "adduct",
                    "ms2_mzs",
                    "ms2_normalized_intensities",
                ]
            )
        )
        self.assertEqual(columns.adduct, "adduct")
        self.assertEqual(columns.adduct_original, "adduct_orig")

    def test_raw_adduct_remains_a_backward_compatible_fallback(self) -> None:
        columns = resolve_columns(
            _NamesOnlySchema(
                ["normalized_smiles", "adduct_orig", "ms2_mzs", "ms2_normalized_intensities"]
            )
        )
        self.assertEqual(columns.adduct, "adduct_orig")


@unittest.skipIf(pa is None, "pyarrow not installed")
class SchemaContractTest(unittest.TestCase):
    def test_schema_contract_accepts_current_types_and_rejects_bad_mz_list(self) -> None:
        def schema(mz_type):
            return pa.schema(
                [
                    pa.field("normalized_smiles", pa.string()),
                    pa.field("ingest_lib", pa.string()),
                    pa.field("adduct", pa.string()),
                    pa.field("precursor_mz", pa.float64()),
                    pa.field("ms2_mzs", mz_type),
                    pa.field("ms2_normalized_intensities", pa.list_(pa.float64())),
                    pa.field("ionization_mode", pa.string()),
                    pa.field("collision_energy_ev", pa.list_(pa.float64())),
                    pa.field("inchikey14", pa.string()),
                ]
            )

        compatible = schema(pa.list_(pa.float64()))
        validate_train_schema_contract(compatible, resolve_columns(compatible))
        incompatible = schema(pa.list_(pa.string()))
        with self.assertRaisesRegex(ValueError, "numeric list"):
            validate_train_schema_contract(incompatible, resolve_columns(incompatible))


@unittest.skipIf(pa is None, "pyarrow not installed")
class PeakExtractionTest(unittest.TestCase):
    def test_observed_parallel_ms2_lists_are_returned_as_paired_values(self) -> None:
        batch = pa.record_batch(
            {
                "normalized_smiles": ["CCO"],
                "ms2_mzs": [[50.0, 100.0]],
                "ms2_normalized_intensities": [[0.25, 1.0]],
            }
        )
        columns = resolve_columns(batch.schema)
        self.assertEqual(extract_peaks(batch, columns, 0), ([50.0, 100.0], [0.25, 1.0]))

    def test_mismatched_parallel_lists_are_preserved_for_explicit_rejection(self) -> None:
        batch = pa.record_batch(
            {
                "normalized_smiles": ["CCO"],
                "ms2_mzs": [[50.0, 100.0]],
                "ms2_normalized_intensities": [[1.0]],
            }
        )
        columns = resolve_columns(batch.schema)
        mzs, intensities = extract_peaks(batch, columns, 0)
        self.assertEqual(mzs, [50.0, 100.0])
        self.assertEqual(intensities, [1.0])
        quality, flags = peak_quality(mzs, intensities)
        self.assertEqual(quality, 0.0)
        self.assertTrue(flags["length_mismatch"])

    def test_nested_peak_structs_preserve_pairing(self) -> None:
        peak_type = pa.list_(pa.struct([("mz", pa.float64()), ("intensity", pa.float64())]))
        batch = pa.record_batch(
            [
                pa.array(["CCO"]),
                pa.array(
                    [[{"mz": 20.0, "intensity": 0.2}, {"mz": 40.0, "intensity": 1.0}]],
                    type=peak_type,
                ),
            ],
            names=["normalized_smiles", "peaks"],
        )
        columns = resolve_columns(batch.schema)
        self.assertEqual(extract_peaks(batch, columns, 0), ([20.0, 40.0], [0.2, 1.0]))
