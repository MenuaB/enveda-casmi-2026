"""Synthetic integrity tests for the sparse CASMI EXP001 baseline layer.

These fixtures exercise pool/exclusion semantics only.  They do not read the
competition release and cannot establish baseline accuracy.
"""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from casmi_exp001.adducts import precursor_mz_from_neutral_mass
from casmi_exp001.baselines import (
    BaselineInputError,
    Candidate,
    CandidateCatalog,
    QuerySpec,
    QueryView,
    SpectrumRecord,
    _assert_r2_exclusions,
    _b1_rank,
    _audit_index_provenance,
    _fuse_candidate_scores,
    _index_key,
    _load_candidate_catalog,
    _query_positions,
    _r2_reference_mask,
    _reference_mask,
    build_sparse_index_from_records,
    entropy_retrieve,
)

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
    def test_snapshot_preferred_normalized_smiles_and_missing_source_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            snapshot = root / "p0-source.parquet"
            pq.write_table(
                pa.Table.from_pylist(
                    [
                        {"identity": ID_A, "source": SOURCE_QUERY, "normalized_smiles": "CCO", "neutral_mass": 46.0419, "formula": "C2H6O", "source_rows": 3},
                        {"identity": ID_A, "source": SOURCE_REFERENCE, "normalized_smiles": "CCO", "neutral_mass": 46.0419, "formula": "C2H6O", "source_rows": 4},
                        {"identity": ID_B, "source": "__missing_source__", "normalized_smiles": "CC", "neutral_mass": 30.0469, "formula": "C2H6", "source_rows": 1},
                        {"identity": ID_C, "source": SOURCE_REFERENCE, "normalized_smiles": "CCC", "neutral_mass": 44.0626, "formula": "C3H8", "source_rows": 2},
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
            selected = catalog.select(
                query_identity=ID_A,
                query_source=SOURCE_QUERY,
                precursor_mz=None,
                adduct=None,
                cap=10,
                regime="R1",
            )
            self.assertEqual(selected.full_pool_ids, frozenset({ID_A, ID_C}))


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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
