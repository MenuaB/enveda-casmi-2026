"""Synthetic integrity tests for the sparse CASMI EXP001 baseline layer.

These fixtures exercise pool/exclusion semantics only.  They do not read the
competition release and cannot establish baseline accuracy.
"""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from casmi_exp001.adducts import precursor_mz_from_neutral_mass
from casmi_exp001.audit import AuditIntegrityError
from casmi_exp001.baselines import (
    BaselineInputError,
    Candidate,
    CandidateCatalog,
    CandidateSelection,
    QuerySpec,
    QueryView,
    SpectrumRecord,
    _assert_r2_exclusions,
    _b1_rank,
    _audit_index_provenance,
    _calibration_paths,
    _fuse_candidate_scores,
    _aggregate_baseline_row,
    _selection_failure,
    _resolve_score_calibration,
    _index_key,
    _load_candidate_catalog,
    _query_positions,
    _r2_reference_mask,
    _reference_mask,
    _stage_inputs,
    build_sparse_index_from_records,
    entropy_retrieve,
)

from casmi_exp001.evaluation import score_ranked_identities

try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:  # pragma: no cover - bootstrap environments may omit Arrow.
    pa = None
    pq = None


ID_A = "AAAAAAAAAAAAAA"
ID_B = "BBBBBBBBBBBBBB"
ID_C = "CCCCCCCCCCCCCC"
ID_D = "DDDDDDDDDDDDDD"
SOURCE_QUERY = "query_library"
SOURCE_REFERENCE = "reference_library"


class SourceAwareCandidatePoolTest(unittest.TestCase):
    def test_p0_retains_natural_other_source_overlap_and_r3_removes_answer(self) -> None:
        catalog = CandidateCatalog(
            [
                Candidate(ID_A, 100.0, "CC", (SOURCE_QUERY, SOURCE_REFERENCE)),
                Candidate(ID_B, 101.0, "CCC", (SOURCE_QUERY,)),
                Candidate(ID_C, 102.0, "CCCC", (SOURCE_REFERENCE,)),
                Candidate(ID_D, 103.0, "CCCCC", ("__missing_source__",)),
            ]
        )
        precursor = precursor_mz_from_neutral_mass(100.0, "[M+H]+")
        r1 = catalog.select(
            query_identity=ID_A,
            query_source=SOURCE_QUERY,
            precursor_mz=precursor,
            adduct="[M+H]+",
            cap=10,
            regime="R1",
        )
        self.assertEqual(r1.full_pool_ids, frozenset({ID_A, ID_C}))
        self.assertTrue(r1.full_answer_present)
        self.assertTrue(r1.shortlist_answer_present)
        self.assertNotIn(ID_B, r1.full_pool_ids)
        self.assertNotIn(ID_D, r1.full_pool_ids)

        r3 = catalog.select(
            query_identity=ID_A,
            query_source=SOURCE_QUERY,
            precursor_mz=precursor,
            adduct="[M+H]+",
            cap=10,
            regime="R3",
        )
        self.assertEqual(r3.full_pool_ids, frozenset({ID_C}))
        self.assertFalse(r3.full_answer_present)
        self.assertFalse(r3.shortlist_answer_present)


class SparseRetrievalExclusionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.index = build_sparse_index_from_records(
            [
                SpectrumRecord(0, ID_A, SOURCE_QUERY, "query-content", 101.0, "[M+H]+", False, [100.0, 200.0], [1.0, 0.5]),
                SpectrumRecord(1, ID_A, SOURCE_REFERENCE, "reference-a", 101.0, "[M+H]+", False, [100.0, 200.0], [1.0, 0.5]),
                SpectrumRecord(2, ID_B, SOURCE_REFERENCE, "reference-b", 102.0, "[M+H]+", False, [100.0, 300.0], [1.0, 0.5]),
                SpectrumRecord(3, ID_C, SOURCE_REFERENCE, "query-content", 103.0, "[M+H]+", True, [100.0, 200.0], [1.0, 0.5]),
            ]
        )
        self.query = QuerySpec(
            identity=ID_A,
            query_source=SOURCE_QUERY,
            cohort="smoke",
            views=(QueryView(0, 0, 1.0, False),),
        )

    def test_indexed_entropy_screen_rerank_and_content_copy_exclusion(self) -> None:
        positions = _query_positions(self.index, self.query)
        mask = _reference_mask(
            self.index,
            self.query,
            positions,
            "R1",
            _r2_reference_mask(self.index, frozenset()),
        )
        self.assertFalse(mask[self.index.position_for_row(0)])
        self.assertFalse(mask[self.index.position_for_row(3)])
        hits, postings = entropy_retrieve(
            self.index,
            positions[0],
            mask,
            candidate_identities=frozenset({ID_A, ID_B, ID_C}),
        )
        self.assertGreater(postings, 0)
        self.assertEqual(hits[0].identity, ID_A)
        self.assertNotIn(ID_C, [hit.identity for hit in hits])
        self.assertEqual(self.index.csr.shape, self.index.csc.shape)
        self.assertEqual(self.index.csr.shape[0], 4)

    def test_duplicate_sparse_row_indices_are_rejected(self) -> None:
        with self.assertRaisesRegex(BaselineInputError, "strictly increasing"):
            build_sparse_index_from_records(
                [
                    SpectrumRecord(0, ID_A, SOURCE_QUERY, None, None, None, False, [100.0], [1.0]),
                    SpectrumRecord(0, ID_B, SOURCE_REFERENCE, None, None, None, False, [101.0], [1.0]),
                ]
            )

    def test_r2_removes_selected_identity_from_spectral_assets_and_b1_is_zero(self) -> None:
        r2_mask = _r2_reference_mask(self.index, frozenset({ID_A}))
        _assert_r2_exclusions(self.index, frozenset({ID_A}), (self.query,), ("R2",))
        with self.assertRaisesRegex(BaselineInputError, "not present"):
            _assert_r2_exclusions(self.index, frozenset({ID_B}), (self.query,), ("R2",))
        answer_code = self.index.identity_to_code[ID_A]
        self.assertFalse((r2_mask & (self.index.identity_codes == answer_code)).any())
        catalog = CandidateCatalog(
            [
                Candidate(ID_A, 100.0, "CC", (SOURCE_REFERENCE,)),
                Candidate(ID_B, 101.0, "CCC", (SOURCE_REFERENCE,)),
            ]
        )
        selection = catalog.select(
            query_identity=ID_A,
            query_source=SOURCE_QUERY,
            precursor_mz=101.0,
            adduct="[M+H]+",
            cap=10,
            regime="R2",
        )
        rank, postings, status = _b1_rank(
            self.index,
            self.index.position_for_row(0),
            r2_mask,
            selection,
            "R2",
        )
        self.assertEqual(rank, ())
        self.assertEqual(postings, 0)
        self.assertEqual(status, "r2_exact_library_zero_by_construction")
        rank, postings, status = _b1_rank(self.index, None, r2_mask, selection, "R1")
        self.assertEqual(rank, ())
        self.assertEqual(postings, 0)
        self.assertEqual(status, "missing_or_invalid_query_spectrum")


@unittest.skipIf(pa is None or pq is None, "pyarrow not installed")
class P0SnapshotCatalogTest(unittest.TestCase):
    def test_snapshot_uses_canonical_tautomer_smiles_and_tracks_source_variants(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            snapshot = root / "p0-source.parquet"
            pq.write_table(
                pa.Table.from_pylist(
                    [
                        {"identity": ID_A, "source": SOURCE_QUERY, "normalized_smiles": "C(C)O", "canonical_tautomer_smiles": "CCO", "neutral_mass": 46.0419, "formula": "C2H6O", "source_rows": 3},
                        {"identity": ID_A, "source": SOURCE_REFERENCE, "normalized_smiles": "CCO", "canonical_tautomer_smiles": "CCO", "neutral_mass": 46.0419, "formula": "C2H6O", "source_rows": 4},
                        {"identity": ID_B, "source": "__missing_source__", "normalized_smiles": "CC", "canonical_tautomer_smiles": "CC", "neutral_mass": 30.0469, "formula": "C2H6", "source_rows": 1},
                        {"identity": ID_C, "source": SOURCE_REFERENCE, "normalized_smiles": "CCC", "canonical_tautomer_smiles": "CCC", "neutral_mass": 44.0626, "formula": "C3H8", "source_rows": 2},
                    ]
                ),
                snapshot,
                compression="zstd",
            )
            catalog = _load_candidate_catalog(root, {"p0_source_snapshot": snapshot.name})
            self.assertEqual(catalog.by_identity[ID_A].canonical_smiles, "CCO")
            self.assertEqual(catalog.provenance["candidate_asset_kind"], "p0_source_snapshot")
            self.assertTrue(catalog.provenance["candidate_snapshot_pre_r2"])
            self.assertEqual(catalog.provenance["candidate_missing_source_memberships"], 1)
            self.assertEqual(catalog.provenance["candidate_normalized_smiles_conflict_identities"], 1)
            self.assertEqual(
                catalog.provenance[
                    "candidate_canonical_tautomer_smiles_conflict_identities"
                ],
                0,
            )
            selected = catalog.select(
                query_identity=ID_A,
                query_source=SOURCE_QUERY,
                precursor_mz=None,
                adduct=None,
                cap=10,
                regime="R1",
            )
            self.assertEqual(selected.full_pool_ids, frozenset({ID_A, ID_C}))


    def test_snapshot_with_conflicting_canonical_tautomers_has_no_b2_structure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            snapshot = root / "p0-source.parquet"
            pq.write_table(
                pa.Table.from_pylist(
                    [
                        {"identity": ID_A, "source": SOURCE_QUERY, "normalized_smiles": "CCO", "canonical_tautomer_smiles": "CCO", "neutral_mass": 46.0419, "source_rows": 1},
                        {"identity": ID_A, "source": SOURCE_REFERENCE, "normalized_smiles": "CCO", "canonical_tautomer_smiles": "C(C)O", "neutral_mass": 46.0419, "source_rows": 1},
                    ]
                ),
                snapshot,
                compression="zstd",
            )
            catalog = _load_candidate_catalog(root, {"p0_source_snapshot": snapshot.name})
            self.assertIsNone(catalog.by_identity[ID_A].canonical_smiles)
            self.assertEqual(
                catalog.provenance[
                    "candidate_canonical_tautomer_smiles_conflict_identities"
                ],
                1,
            )


class SparseIndexAuditProvenanceTest(unittest.TestCase):
    def test_index_key_and_validation_bind_the_immutable_audit_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            metadata = root / "row_metadata.parquet"
            metadata.write_bytes(b"first audited metadata")
            metadata_sha256 = hashlib.sha256(metadata.read_bytes()).hexdigest()
            audit = {
                "training_sha256": "a" * 64,
                "audit_key": "audit-one",
                "row_metadata": metadata.name,
                "artifact_sha256": {"row_metadata": metadata_sha256},
            }
            provenance = _audit_index_provenance(root, audit)
            self.assertEqual(provenance, ("a" * 64, "audit-one", metadata_sha256))
            self.assertNotEqual(
                _index_key(*provenance),
                _index_key("a" * 64, "audit-two", metadata_sha256),
            )
            self.assertNotEqual(
                _index_key(*provenance),
                _index_key("a" * 64, "audit-one", "b" * 64),
            )
            metadata.write_bytes(b"changed metadata")
            with self.assertRaisesRegex(BaselineInputError, "hash differs"):
                _audit_index_provenance(root, audit)


class BaselineStageInputGateTest(unittest.TestCase):
    def test_baseline_and_multiview_share_the_validated_audit_loader(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifests = root / "manifests"
            manifests.mkdir()
            (manifests / "splits_manifest.json").write_text('{"split": "fixture"}\n', encoding="utf-8")
            expected_audit = {"audit_key": "fixture-audit"}
            with mock.patch(
                "casmi_exp001.baselines.require_validated_audit", return_value=expected_audit
            ) as guarded:
                audit, splits = _stage_inputs(root)
            guarded.assert_called_once_with(root)
            self.assertEqual(audit, expected_audit)
            self.assertEqual(splits, {"split": "fixture"})

    def test_invalid_audit_validation_stops_shared_stage_input_loader(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with mock.patch(
                "casmi_exp001.baselines.require_validated_audit",
                side_effect=AuditIntegrityError("validation fixture failed"),
            ):
                with self.assertRaisesRegex(BaselineInputError, "validation fixture failed"):
                    _stage_inputs(root)


class CandidateCoverageRankingAccountingTest(unittest.TestCase):
    def _selection(self, identity: str, *, survived: bool) -> CandidateSelection:
        candidates = (Candidate(identity, 100.0, "CC", (SOURCE_REFERENCE,)),) if survived else ()
        return CandidateSelection(
            query_identity=identity,
            query_source=SOURCE_QUERY,
            regime="R2",
            cap=200,
            candidates=candidates,
            full_pool_ids=frozenset({identity}) if survived else frozenset(),
            mass_eligible_ids=frozenset({identity}) if survived else frozenset(),
            full_answer_present=survived,
            mass_answer_present=survived,
            shortlist_answer_present=survived,
            full_pool_size=1 if survived else 0,
            mass_eligible_size=1 if survived else 0,
            inferred_neutral_mass=100.0 if survived else None,
            mass_supported=survived,
            mass_status="supported" if survived else "unsupported_adduct_or_precursor",
        )

    def test_conditional_hit_metrics_use_shortlist_survivors_only(self) -> None:
        scores = (
            score_ranked_identities(ID_A, ID_A, (ID_A,)),
            score_ranked_identities(ID_B, ID_B, ()),
        )
        row = _aggregate_baseline_row(
            run_id="fixture",
            cohort="smoke",
            regime="R2",
            cap=200,
            baseline_id="B2",
            method="fixture",
            scores=scores,
            selections={ID_A: self._selection(ID_A, survived=True), ID_B: self._selection(ID_B, survived=False)},
            notes="fixture",
        )
        self.assertEqual(row["n_molecules"], 2)
        self.assertEqual(row["shortlist_survivor_count"], 1)
        self.assertEqual(row["shortlist_coverage"], 0.5)
        self.assertEqual(row["hit_at_1"], 0.5)
        self.assertEqual(row["conditional_hit_at_1"], 1.0)
        self.assertEqual(row["conditional_hit_at_25"], 1.0)
        self.assertEqual(row["conditional_mrr_at_25"], 1.0)
        self.assertEqual(row["coverage_times_conditional_mrr"], row["mrr_at_25"])

    def test_unsupported_input_precedes_candidate_pool_failure_attribution(self) -> None:
        selection = self._selection(ID_A, survived=False)
        score = score_ranked_identities(ID_A, ID_A, ())
        self.assertEqual(
            _selection_failure(selection, score, "unsupported_adduct_or_precursor"),
            "unsupported_adduct_or_precursor",
        )

class FixedUniverseFusionTest(unittest.TestCase):
    def test_zero_for_missing_view_candidate_is_deterministic(self) -> None:
        views = ({ID_A: 0.8, ID_B: 0.2}, {ID_A: 0.4, ID_C: 0.6})
        mean = _fuse_candidate_scores(views, mode="mean")
        self.assertEqual(set(mean), {ID_A, ID_B, ID_C})
        for identity, expected in ((ID_A, 0.6), (ID_B, 0.1), (ID_C, 0.3)):
            self.assertAlmostEqual(mean[identity], expected)
        self.assertEqual(
            _fuse_candidate_scores(views, mode="max"),
            {ID_A: 0.8, ID_B: 0.2, ID_C: 0.6},
        )


class MultiviewScoreCalibrationTest(unittest.TestCase):
    def _root_with_inputs(self, temporary: str) -> Path:
        root = Path(temporary)
        manifests = root / "manifests"
        manifests.mkdir(parents=True)
        (manifests / "audit_manifest.json").write_text('{"audit": "fixture-a"}\n', encoding="utf-8")
        (manifests / "splits_manifest.json").write_text('{"split": "fixture-a"}\n', encoding="utf-8")
        return root

    def test_development_ecdf_keeps_present_candidate_support_and_is_labeled_self_fit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = self._root_with_inputs(temporary)
            calibration, status = _resolve_score_calibration(
                root,
                cohort="development",
                regime="R2",
                cap=200,
                scores_by_view=({ID_A: 0.1, ID_B: 0.2}, {ID_A: 0.2, ID_C: 0.9}),
            )
            self.assertEqual(status, "development_exploratory_self_fit_label_free")
            self.assertEqual(calibration.raw_score_count, 4)
            self.assertTrue(calibration.manifest_path.is_file())
            self.assertTrue(calibration.knots_path.is_file())
            calibrated = calibration.transform({ID_A: 0.1, ID_B: 0.2, ID_C: 0.9})
            self.assertEqual(set(calibrated), {ID_A, ID_B, ID_C})
            self.assertAlmostEqual(calibrated[ID_A], 0.25)
            self.assertAlmostEqual(calibrated[ID_B], 0.75)
            self.assertAlmostEqual(calibrated[ID_C], 1.0)
            fused = _fuse_candidate_scores(
                (calibrated, calibration.transform({ID_A: 0.2, ID_C: 0.9})), mode="mean"
            )
            self.assertEqual(set(fused), {ID_A, ID_B, ID_C})
            manifest_path, knots_path = _calibration_paths(root, calibration.context)
            self.assertEqual(manifest_path, calibration.manifest_path)
            self.assertEqual(knots_path, calibration.knots_path)

    def test_confirmation_loads_matching_development_calibration_without_refitting(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = self._root_with_inputs(temporary)
            development, _ = _resolve_score_calibration(
                root,
                cohort="development",
                regime="R2",
                cap=200,
                scores_by_view=({ID_A: 0.1, ID_B: 0.2},),
            )
            with mock.patch(
                "casmi_exp001.baselines._freeze_development_score_calibration",
                side_effect=AssertionError("confirmation attempted to fit"),
            ):
                confirmation, status = _resolve_score_calibration(
                    root,
                    cohort="confirmation",
                    regime="R2",
                    cap=200,
                    scores_by_view=({ID_C: 0.7},),
                )
            self.assertEqual(status, "confirmation_frozen_development_calibration")
            self.assertEqual(confirmation.raw_score_digest, development.raw_score_digest)
            self.assertEqual(confirmation.transform({ID_C: 0.7}), {ID_C: 1.0})

    def test_confirmation_rejects_missing_or_mismatched_frozen_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = self._root_with_inputs(temporary)
            with self.assertRaisesRegex(BaselineInputError, "requires a matching frozen development"):
                _resolve_score_calibration(
                    root,
                    cohort="confirmation",
                    regime="R2",
                    cap=200,
                    scores_by_view=(),
                )
            _resolve_score_calibration(
                root,
                cohort="development",
                regime="R2",
                cap=200,
                scores_by_view=({ID_A: 0.1},),
            )
            with self.assertRaisesRegex(BaselineInputError, "requires a matching frozen development"):
                _resolve_score_calibration(
                    root,
                    cohort="confirmation",
                    regime="R2",
                    cap=1_000,
                    scores_by_view=(),
                )
            with self.assertRaisesRegex(BaselineInputError, "does not match the current raw B2"):
                _resolve_score_calibration(
                    root,
                    cohort="development",
                    regime="R2",
                    cap=200,
                    scores_by_view=({ID_A: 0.2},),
                )
            (root / "manifests" / "splits_manifest.json").write_text(
                '{"split": "fixture-b"}\n', encoding="utf-8"
            )
            with self.assertRaisesRegex(BaselineInputError, "requires a matching frozen development"):
                _resolve_score_calibration(
                    root,
                    cohort="confirmation",
                    regime="R2",
                    cap=200,
                    scores_by_view=(),
                )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
