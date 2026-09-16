"""Sparse CPU-only retrieval baselines for CASMI experiment 001.

The implementation deliberately separates three things that are often
conflated in molecular-identification baselines: source-aware structural pool
membership, spectral-reference eligibility, and ranked prediction.  It is a
diagnostic baseline, not a reproduction of the public analogue-propagation
notebook and not a learned model.

``B1`` uses a sparse inverted-bin screen followed by exact Jensen-Shannon
reranking only within that screen.  It is therefore explicitly an indexed
approximation, never a dense all-pairs entropy search.  ``B2`` transfers the
spectral evidence of those neighbours through Morgan-fingerprint similarity;
its output is named ``nearest_neighbor_fingerprint_propagation_fallback``.
"""

from __future__ import annotations

import csv
import json
import math
import shutil
import uuid
from bisect import bisect_left
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .adducts import AdductError, neutral_mass_from_precursor_mz
from .audit import AuditIntegrityError, require_validated_audit
from .data import extract_peaks, resolve_columns, training_path
from .evaluation import (
    QueryScore,
    aggregate_molecule_scores,
    assert_r3_candidate_absence,
    decompose_mrr_by_candidate_survival,
    paired_bootstrap_mrr_difference,
    score_ranked_identities,
)
from .util import (
    atomic_json,
    canonical_json,
    read_json,
    safe_relpath,
    sha256_bytes,
    sha256_file,
    sha256_text,
    utc_now,
)


INDEX_VERSION = "sparse-binned-jsd-v2"
SPECTRUM_BIN_WIDTH_DA = 0.1
SPECTRUM_MAX_MZ = 2_000.0
SPECTRUM_FEATURE_COUNT = int(SPECTRUM_MAX_MZ / SPECTRUM_BIN_WIDTH_DA) + 1
INDEX_PEAK_CAP = 256
MAX_POSTINGS_PER_QUERY = 250_000
MAX_POSTING_FRACTION = 0.05
B1_SCREEN_LIMIT = 2_000
B2_NEIGHBOR_LIMIT = 20
FINGERPRINT_BITS = 2_048
PRIMARY_CANDIDATE_CAP = 200
DEVELOPMENT_SENSITIVITY_CAP = 1_000
P1_STATUS = "not_run_no_pinned_coconut_asset"
SCORE_CALIBRATION_VERSION = "b2-positive-raw-ecdf-v2"
SCORE_CALIBRATION_KIND = "development_positive_raw_b2_empirical_cdf"
VIEW_FILTER_VERSION = "primary-exact-polarity-adduct-v1"
MULTIVIEW_SELECTION_VERSION = "exp001-deployable-fusion-selection-v1"


class BaselineInputError(RuntimeError):
    """Required audit/split inputs are absent or internally inconsistent."""


@dataclass(frozen=True)
class SpectrumRecord:
    """One audited spectrum before sparse vectorization."""

    row_index: int
    identity: str
    source: str
    content_hash: str | None
    precursor_mz: float | None
    adduct: str | None
    is_merged_energy: bool
    mzs: Sequence[float] | None
    intensities: Sequence[float] | None


@dataclass(frozen=True)
class Candidate:
    """A scored structure from the source-aware P0 universe."""

    identity: str
    neutral_mass: float | None
    canonical_smiles: str | None
    sources: tuple[str, ...]


@dataclass(frozen=True)
class CandidateSelection:
    """Per-query P0 accounting, before any spectral or fingerprint score."""

    query_identity: str
    query_source: str
    regime: str
    cap: int
    candidates: tuple[Candidate, ...]
    full_pool_ids: frozenset[str]
    mass_eligible_ids: frozenset[str]
    full_answer_present: bool
    mass_answer_present: bool
    shortlist_answer_present: bool
    full_pool_size: int
    mass_eligible_size: int
    inferred_neutral_mass: float | None
    mass_supported: bool
    mass_status: str

    @property
    def shortlist_ids(self) -> frozenset[str]:
        return frozenset(candidate.identity for candidate in self.candidates)


@dataclass(frozen=True)
class QueryView:
    row_index: int
    view_rank: int
    quality: float | None
    is_merged_energy: bool
    energy_class: str = "singleton"
    polarity: str | None = None
    adduct: str | None = None
    content_hash: str | None = None


@dataclass(frozen=True)
class QuerySpec:
    identity: str
    query_source: str
    cohort: str
    views: tuple[QueryView, ...]


@dataclass(frozen=True)
class RetrievalHit:
    identity: str
    score: float
    row_position: int


@dataclass
class SparseSpectralIndex:
    """Sparse spectral vectors plus compact factorized reference metadata."""

    csr: Any
    csc: Any
    row_indices: np.ndarray
    identity_codes: np.ndarray
    source_codes: np.ndarray
    content_codes: np.ndarray
    precursor_mz: np.ndarray
    adduct_codes: np.ndarray
    merged_flags: np.ndarray
    identity_values: tuple[str, ...]
    source_values: tuple[str, ...]
    content_values: tuple[str, ...]
    adduct_values: tuple[str, ...]

    def __post_init__(self) -> None:
        n_rows = int(self.csr.shape[0])
        arrays = (
            self.row_indices,
            self.identity_codes,
            self.source_codes,
            self.content_codes,
            self.precursor_mz,
            self.adduct_codes,
            self.merged_flags,
        )
        if any(len(value) != n_rows for value in arrays):
            raise BaselineInputError("Sparse index metadata length does not match its matrix rows.")
        if tuple(self.csr.shape) != tuple(self.csc.shape):
            raise BaselineInputError("Sparse CSR and CSC shapes differ.")
        if len(self.row_indices) > 1 and np.any(self.row_indices[1:] <= self.row_indices[:-1]):
            raise BaselineInputError("Sparse index row_index values must be strictly increasing.")
        self.identity_to_code = {value: index for index, value in enumerate(self.identity_values)}
        self.source_to_code = {value: index for index, value in enumerate(self.source_values)}
        self.adduct_to_code = {value: index for index, value in enumerate(self.adduct_values)}
        self._source_masks: dict[int, np.ndarray] = {}
        self._content_order: np.ndarray | None = None
        self._sorted_content_codes: np.ndarray | None = None

    def position_for_row(self, row_index: int) -> int | None:
        position = int(np.searchsorted(self.row_indices, row_index))
        if position < len(self.row_indices) and int(self.row_indices[position]) == int(row_index):
            return position
        return None

    def identity_for_position(self, position: int) -> str:
        return self.identity_values[int(self.identity_codes[position])]

    def source_for_position(self, position: int) -> str:
        return self.source_values[int(self.source_codes[position])]

    def adduct_for_position(self, position: int) -> str | None:
        code = int(self.adduct_codes[position])
        return self.adduct_values[code] if code >= 0 else None

    def allowed_outside_source(self, query_source: str) -> np.ndarray:
        code = self.source_to_code.get(query_source)
        if code is None:
            return np.ones(len(self.row_indices), dtype=bool)
        cached = self._source_masks.get(code)
        if cached is None:
            cached = self.source_codes != code
            self._source_masks[code] = cached
        return cached.copy()

    def remove_content_codes(self, mask: np.ndarray, content_codes: Iterable[int]) -> None:
        selected = sorted({int(code) for code in content_codes if int(code) >= 0})
        if not selected:
            return
        if self._content_order is None or self._sorted_content_codes is None:
            self._content_order = np.argsort(self.content_codes, kind="stable")
            self._sorted_content_codes = self.content_codes[self._content_order]
        for code in selected:
            left = int(np.searchsorted(self._sorted_content_codes, code, side="left"))
            right = int(np.searchsorted(self._sorted_content_codes, code, side="right"))
            if left != right:
                mask[self._content_order[left:right]] = False


@dataclass(frozen=True)
class _SourcePool:
    candidates: tuple[Candidate, ...]
    identities: frozenset[str]
    stable_candidates: tuple[Candidate, ...]
    mass_candidates: tuple[Candidate, ...]
    mass_identities: frozenset[str]
    masses: tuple[float, ...]


def _sparse_module() -> Any:
    try:
        import scipy.sparse as sparse
    except ImportError as exc:  # pragma: no cover - dependency guard
        raise BaselineInputError("scipy is required for sparse retrieval baselines.") from exc
    return sparse


def _finite_float(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    return numeric if math.isfinite(numeric) else None


def _spectrum_vector(
    mzs: Sequence[float] | None, intensities: Sequence[float] | None
) -> tuple[np.ndarray, np.ndarray] | None:
    """Convert one raw peak list to a normalized, binned sparse probability vector."""

    if mzs is None or intensities is None or len(mzs) != len(intensities) or not mzs:
        return None
    mz = np.asarray(mzs, dtype=np.float64)
    intensity = np.asarray(intensities, dtype=np.float64)
    valid = (
        np.isfinite(mz)
        & np.isfinite(intensity)
        & (mz > 0)
        & (mz <= SPECTRUM_MAX_MZ)
        & (intensity > 0)
    )
    if not np.any(valid):
        return None
    mz = mz[valid]
    intensity = intensity[valid]
    if len(mz) > INDEX_PEAK_CAP:
        keep = np.argsort(-intensity, kind="stable")[:INDEX_PEAK_CAP]
        mz, intensity = mz[keep], intensity[keep]
    bins = np.floor(mz / SPECTRUM_BIN_WIDTH_DA).astype(np.int32)
    bins = np.clip(bins, 0, SPECTRUM_FEATURE_COUNT - 1)
    unique, inverse = np.unique(bins, return_inverse=True)
    values = np.zeros(len(unique), dtype=np.float64)
    np.add.at(values, inverse, intensity)
    total = float(values.sum())
    if total <= 0 or not math.isfinite(total):
        return None
    return unique.astype(np.int32, copy=False), (values / total).astype(np.float32, copy=False)


def _matrix_from_vectors(vectors: Sequence[tuple[np.ndarray, np.ndarray]]) -> Any:
    sparse = _sparse_module()
    if not vectors:
        return sparse.csr_matrix((0, SPECTRUM_FEATURE_COUNT), dtype=np.float32)
    rows = np.concatenate(
        [np.full(len(indices), row, dtype=np.int32) for row, (indices, _) in enumerate(vectors)]
    )
    columns = np.concatenate([indices for indices, _ in vectors]).astype(np.int32, copy=False)
    values = np.concatenate([values for _, values in vectors]).astype(np.float32, copy=False)
    return sparse.csr_matrix(
        (values, (rows, columns)), shape=(len(vectors), SPECTRUM_FEATURE_COUNT), dtype=np.float32
    )


def _encode(value: str | None, mapping: dict[str, int], values: list[str]) -> int:
    if value is None:
        return -1
    code = mapping.get(value)
    if code is None:
        code = len(values)
        mapping[value] = code
        values.append(value)
    return code


def build_sparse_index_from_records(records: Iterable[SpectrumRecord]) -> SparseSpectralIndex:
    """Build a small in-memory index for fixtures and local component tests.

    Production runs use :func:`load_or_build_sparse_index`, which streams
    batches into disk-backed sparse blocks instead of materializing all peaks.
    """

    identity_map: dict[str, int] = {}
    source_map: dict[str, int] = {}
    content_map: dict[str, int] = {}
    adduct_map: dict[str, int] = {}
    identity_values: list[str] = []
    source_values: list[str] = []
    content_values: list[str] = []
    adduct_values: list[str] = []
    vectors: list[tuple[np.ndarray, np.ndarray]] = []
    row_indices: list[int] = []
    identity_codes: list[int] = []
    source_codes: list[int] = []
    content_codes: list[int] = []
    precursor_mz: list[float] = []
    adduct_codes: list[int] = []
    merged_flags: list[bool] = []
    for record in sorted(records, key=lambda value: value.row_index):
        vector = _spectrum_vector(record.mzs, record.intensities)
        if vector is None:
            continue
        vectors.append(vector)
        row_indices.append(int(record.row_index))
        identity_codes.append(_encode(record.identity, identity_map, identity_values))
        source_codes.append(_encode(record.source, source_map, source_values))
        content_codes.append(_encode(record.content_hash, content_map, content_values))
        precursor_mz.append(
            _finite_float(record.precursor_mz) if _finite_float(record.precursor_mz) is not None else np.nan
        )
        adduct_codes.append(_encode(record.adduct, adduct_map, adduct_values))
        merged_flags.append(bool(record.is_merged_energy))
    matrix = _matrix_from_vectors(vectors)
    return SparseSpectralIndex(
        csr=matrix,
        csc=matrix.tocsc(),
        row_indices=np.asarray(row_indices, dtype=np.uint64),
        identity_codes=np.asarray(identity_codes, dtype=np.int32),
        source_codes=np.asarray(source_codes, dtype=np.int32),
        content_codes=np.asarray(content_codes, dtype=np.int32),
        precursor_mz=np.asarray(precursor_mz, dtype=np.float64),
        adduct_codes=np.asarray(adduct_codes, dtype=np.int32),
        merged_flags=np.asarray(merged_flags, dtype=bool),
        identity_values=tuple(identity_values),
        source_values=tuple(source_values),
        content_values=tuple(content_values),
        adduct_values=tuple(adduct_values),
    )

@dataclass(frozen=True)
class _IndexPaths:
    matrix: Path
    csc: Path
    metadata: Path
    vocabulary: Path
    manifest: Path


def _audit_index_provenance(root: Path, audit: Mapping[str, Any]) -> tuple[str, str, str]:
    """Return the immutable audit inputs that define a spectral-index cache."""

    training_sha256 = str(audit.get("training_sha256") or "")
    audit_key = str(audit.get("audit_key") or "")
    metadata_path_value = audit.get("row_metadata")
    artifacts = audit.get("artifact_sha256")
    metadata_sha256 = (
        audit.get("row_metadata_sha256")
        if isinstance(audit.get("row_metadata_sha256"), str)
        else artifacts.get("row_metadata") if isinstance(artifacts, Mapping) else None
    )
    if not training_sha256 or not audit_key:
        raise BaselineInputError("Audit manifest lacks training_sha256 or audit_key.")
    if not isinstance(metadata_path_value, str) or not metadata_path_value:
        raise BaselineInputError("Audit manifest has no row_metadata path.")
    if not isinstance(metadata_sha256, str) or len(metadata_sha256) != 64:
        raise BaselineInputError("Audit manifest has no valid row_metadata SHA-256.")
    metadata_path = root / metadata_path_value
    if not metadata_path.is_file():
        raise BaselineInputError(f"Audited row metadata is missing: {metadata_path}")
    actual_metadata_sha256 = sha256_file(metadata_path)
    if actual_metadata_sha256 != metadata_sha256:
        raise BaselineInputError(
            "Audited row metadata hash differs from the immutable audit manifest; rerun audit before baselines."
        )
    return training_sha256, audit_key, metadata_sha256


def _index_key(training_sha256: str, audit_key: str, row_metadata_sha256: str) -> str:
    payload = {
        "training_sha256": training_sha256,
        "audit_key": audit_key,
        "row_metadata_sha256": row_metadata_sha256,
        "index_version": INDEX_VERSION,
        "bin_width_da": SPECTRUM_BIN_WIDTH_DA,
        "max_mz": SPECTRUM_MAX_MZ,
        "peak_cap": INDEX_PEAK_CAP,
    }
    return sha256_text(json.dumps(payload, sort_keys=True))[:16]


def _index_paths(
    root: Path, training_sha256: str, audit_key: str, row_metadata_sha256: str
) -> _IndexPaths:
    key = _index_key(training_sha256, audit_key, row_metadata_sha256)
    directory = root / "data" / "processed"
    return _IndexPaths(
        matrix=directory / f"spectral_index_csr-{key}.npz",
        csc=directory / f"spectral_index_csc-{key}.npz",
        metadata=directory / f"spectral_index_metadata-{key}.npz",
        vocabulary=directory / f"spectral_index_vocabulary-{key}.json",
        manifest=directory / f"spectral_index_manifest-{key}.json",
    )


def _save_sparse_atomic(path: Path, matrix: Any) -> None:
    sparse = _sparse_module()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.stem}-{uuid.uuid4().hex}.npz")
    sparse.save_npz(temporary, matrix, compressed=True)
    temporary.replace(path)


def _save_arrays_atomic(path: Path, **arrays: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.stem}-{uuid.uuid4().hex}.npz")
    np.savez_compressed(temporary, **arrays)
    temporary.replace(path)


def _metadata_rows(path: Path) -> Iterable[dict[str, Any]]:
    import pyarrow.parquet as pq

    required = {"row_index", "identity", "source", "content_hash", "precursor_mz", "adduct"}
    parquet = pq.ParquetFile(path)
    available = set(parquet.schema_arrow.names)
    missing = sorted(required - available)
    if missing:
        raise BaselineInputError(f"Audited row metadata lacks required fields: {missing}")
    fields = sorted(required)
    if "usable" in available:
        fields.append("usable")
    elif "quality" in available:
        fields.append("quality")
    else:
        raise BaselineInputError("Audited row metadata lacks usable or legacy quality eligibility.")
    if "energy_class" in available:
        fields.append("energy_class")
    elif "is_merged_energy" in available:
        fields.append("is_merged_energy")
    for batch in parquet.iter_batches(batch_size=65_536, columns=fields):
        yield from batch.to_pylist()


def _stream_audited_spectra(root: Path, audit: Mapping[str, Any]) -> Iterable[SpectrumRecord]:
    """Align raw peak arrays with audited metadata in monotone row-index order."""

    import pyarrow.parquet as pq

    metadata_value = audit.get("row_metadata")
    if not isinstance(metadata_value, str):
        raise BaselineInputError("Audit manifest has no row_metadata path.")
    metadata_path = root / metadata_value
    if not metadata_path.is_file():
        raise BaselineInputError(f"Audited row metadata is missing: {metadata_path}")
    raw_path = training_path(root)
    raw = pq.ParquetFile(raw_path)
    columns = resolve_columns(raw.schema_arrow)
    raw_fields = sorted(
        {field for field in (columns.mz, columns.intensity, columns.peaks) if field is not None}
    )
    metadata_iterator = iter(_metadata_rows(metadata_path))
    current = next(metadata_iterator, None)
    absolute_index = 0
    for batch in raw.iter_batches(batch_size=8_192, columns=raw_fields):
        for local_index in range(batch.num_rows):
            while current is not None and int(current["row_index"]) < absolute_index:
                current = next(metadata_iterator, None)
            if current is None or int(current["row_index"]) != absolute_index:
                absolute_index += 1
                continue
            metadata = current
            current = next(metadata_iterator, None)
            absolute_index += 1
            if "usable" in metadata:
                if not bool(metadata.get("usable")):
                    continue
            else:
                quality = _finite_float(metadata.get("quality"))
                if quality is None or quality <= 0:
                    continue
            energy_class = str(metadata.get("energy_class") or "").strip().lower()
            is_merged_energy = (
                energy_class == "merged"
                if energy_class
                else bool(metadata.get("is_merged_energy"))
            )
            mzs, intensities = extract_peaks(batch, columns, local_index)
            yield SpectrumRecord(
                row_index=int(metadata["row_index"]),
                identity=str(metadata["identity"]),
                source=_source_value(metadata.get("source")),
                content_hash=(str(metadata["content_hash"]) if metadata.get("content_hash") else None),
                precursor_mz=_finite_float(metadata.get("precursor_mz")),
                adduct=(str(metadata["adduct"]) if metadata.get("adduct") else None),
                is_merged_energy=is_merged_energy,
                mzs=mzs,
                intensities=intensities,
            )


def _build_sparse_index_cache(
    root: Path,
    audit: Mapping[str, Any],
    paths: _IndexPaths,
    *,
    training_sha256: str,
    audit_key: str,
    row_metadata_sha256: str,
) -> SparseSpectralIndex:
    """Stream raw spectra into disk-backed sparse blocks, never an all-pairs matrix."""

    sparse = _sparse_module()
    paths.matrix.parent.mkdir(parents=True, exist_ok=True)
    build_directory = paths.matrix.parent / f".spectral-index-{uuid.uuid4().hex}"
    build_directory.mkdir(parents=True, exist_ok=False)
    block_paths: list[Path] = []
    identity_map: dict[str, int] = {}
    source_map: dict[str, int] = {}
    content_map: dict[str, int] = {}
    adduct_map: dict[str, int] = {}
    identity_values: list[str] = []
    source_values: list[str] = []
    content_values: list[str] = []
    adduct_values: list[str] = []
    metadata_parts: dict[str, list[np.ndarray]] = defaultdict(list)
    vectors: list[tuple[np.ndarray, np.ndarray]] = []
    records: list[SpectrumRecord] = []

    def flush_block() -> None:
        if not vectors:
            return
        block_path = build_directory / f"block-{len(block_paths):06d}.npz"
        sparse.save_npz(block_path, _matrix_from_vectors(vectors), compressed=True)
        block_paths.append(block_path)
        metadata_parts["row_indices"].append(
            np.asarray([record.row_index for record in records], dtype=np.uint64)
        )
        metadata_parts["identity_codes"].append(
            np.asarray(
                [_encode(record.identity, identity_map, identity_values) for record in records],
                dtype=np.int32,
            )
        )
        metadata_parts["source_codes"].append(
            np.asarray(
                [_encode(record.source, source_map, source_values) for record in records], dtype=np.int32
            )
        )
        metadata_parts["content_codes"].append(
            np.asarray(
                [_encode(record.content_hash, content_map, content_values) for record in records],
                dtype=np.int32,
            )
        )
        metadata_parts["precursor_mz"].append(
            np.asarray(
                [
                    record.precursor_mz
                    if record.precursor_mz is not None
                    else np.nan
                    for record in records
                ],
                dtype=np.float64,
            )
        )
        metadata_parts["adduct_codes"].append(
            np.asarray(
                [_encode(record.adduct, adduct_map, adduct_values) for record in records], dtype=np.int32
            )
        )
        metadata_parts["merged_flags"].append(
            np.asarray([record.is_merged_energy for record in records], dtype=bool)
        )
        vectors.clear()
        records.clear()

    try:
        for record in _stream_audited_spectra(root, audit):
            vector = _spectrum_vector(record.mzs, record.intensities)
            if vector is None:
                continue
            vectors.append(vector)
            records.append(record)
            if len(vectors) >= 8_192:
                flush_block()
        flush_block()
        if not block_paths:
            raise BaselineInputError("No valid audited spectra could be vectorized for retrieval.")
        matrix = sparse.vstack([sparse.load_npz(path) for path in block_paths], format="csr")
        csc = matrix.tocsc()
        metadata = {
            name: np.concatenate(parts) if parts else np.asarray([], dtype=np.float64)
            for name, parts in metadata_parts.items()
        }
        _save_sparse_atomic(paths.matrix, matrix)
        _save_sparse_atomic(paths.csc, csc)
        _save_arrays_atomic(paths.metadata, **metadata)
        atomic_json(
            paths.vocabulary,
            {
                "identity_values": identity_values,
                "source_values": source_values,
                "content_values": content_values,
                "adduct_values": adduct_values,
            },
        )
        atomic_json(
            paths.manifest,
            {
                "created_utc": utc_now(),
                "index_version": INDEX_VERSION,
                "training_sha256": training_sha256,
                "audit_key": audit_key,
                "row_metadata_sha256": row_metadata_sha256,
                "bin_width_da": SPECTRUM_BIN_WIDTH_DA,
                "max_fragment_mz": SPECTRUM_MAX_MZ,
                "peak_cap": INDEX_PEAK_CAP,
                "feature_count": SPECTRUM_FEATURE_COUNT,
                "n_spectra": int(matrix.shape[0]),
                "row_metadata": str(audit.get("row_metadata") or ""),
                "usable_row_policy": "metadata.usable when present; legacy quality > 0 otherwise",
                "energy_class_policy": "metadata.energy_class == merged when present; legacy is_merged_energy otherwise",
                "cpu_workers_used": 1,
                "construction": "sequential raw/metadata stream -> sparse CSR/CSC cache; no dense pairwise matrix",
                "paths": {
                    "matrix": safe_relpath(paths.matrix, root),
                    "csc": safe_relpath(paths.csc, root),
                    "metadata": safe_relpath(paths.metadata, root),
                    "vocabulary": safe_relpath(paths.vocabulary, root),
                },
            },
        )
    finally:
        if build_directory.exists():
            shutil.rmtree(build_directory)
    return _load_sparse_index(paths)


def _load_sparse_index(paths: _IndexPaths) -> SparseSpectralIndex:
    sparse = _sparse_module()
    vocabulary = read_json(paths.vocabulary)
    if not isinstance(vocabulary, dict):
        raise BaselineInputError(f"Sparse-index vocabulary is unreadable: {paths.vocabulary}")
    with np.load(paths.metadata, allow_pickle=False) as values:
        metadata = {name: values[name].copy() for name in values.files}
    required = {
        "row_indices",
        "identity_codes",
        "source_codes",
        "content_codes",
        "precursor_mz",
        "adduct_codes",
        "merged_flags",
    }
    if required - set(metadata):
        raise BaselineInputError("Sparse-index metadata is incomplete.")
    return SparseSpectralIndex(
        csr=sparse.load_npz(paths.matrix).tocsr(),
        csc=sparse.load_npz(paths.csc).tocsc(),
        row_indices=metadata["row_indices"],
        identity_codes=metadata["identity_codes"],
        source_codes=metadata["source_codes"],
        content_codes=metadata["content_codes"],
        precursor_mz=metadata["precursor_mz"],
        adduct_codes=metadata["adduct_codes"],
        merged_flags=metadata["merged_flags"],
        identity_values=tuple(vocabulary.get("identity_values", [])),
        source_values=tuple(vocabulary.get("source_values", [])),
        content_values=tuple(vocabulary.get("content_values", [])),
        adduct_values=tuple(vocabulary.get("adduct_values", [])),
    )


def load_or_build_sparse_index(
    root: Path, audit: Mapping[str, Any]
) -> tuple[SparseSpectralIndex, list[Path], str]:
    """Reuse a release-keyed sparse cache or build it from audited raw data."""

    training_sha256, audit_key, row_metadata_sha256 = _audit_index_provenance(root, audit)
    paths = _index_paths(root, training_sha256, audit_key, row_metadata_sha256)
    manifest = read_json(paths.manifest)
    cache_files = (paths.matrix, paths.csc, paths.metadata, paths.vocabulary)
    if (
        isinstance(manifest, dict)
        and manifest.get("training_sha256") == training_sha256
        and manifest.get("audit_key") == audit_key
        and manifest.get("row_metadata_sha256") == row_metadata_sha256
        and manifest.get("index_version") == INDEX_VERSION
        and all(path.is_file() for path in cache_files)
    ):
        return _load_sparse_index(paths), [*cache_files, paths.manifest], "reused"
    index = _build_sparse_index_cache(
        root,
        audit,
        paths,
        training_sha256=training_sha256,
        audit_key=audit_key,
        row_metadata_sha256=row_metadata_sha256,
    )
    return index, [*cache_files, paths.manifest], "built"


class CandidateCatalog:
    """P0 structure pools indexed by the held-out query source."""

    def __init__(
        self,
        candidates: Iterable[Candidate],
        *,
        provenance: Mapping[str, Any] | None = None,
    ) -> None:
        self.by_identity: dict[str, Candidate] = {}
        for candidate in candidates:
            if candidate.identity in self.by_identity:
                raise BaselineInputError(f"Duplicate candidate identity {candidate.identity!r}.")
            self.by_identity[candidate.identity] = candidate
        if not self.by_identity:
            raise BaselineInputError("Identity index contains no candidate structures.")
        self._pools: dict[str, _SourcePool] = {}
        self.provenance = dict(provenance or {})

    def _pool(self, query_source: str) -> _SourcePool:
        cached = self._pools.get(query_source)
        if cached is not None:
            return cached
        # Retain identities independently present in any other source, even if
        # they also occur in the held-out query source.
        candidates = tuple(
            candidate
            for candidate in self.by_identity.values()
            if any(
                source not in {query_source, "__missing_source__"}
                for source in candidate.sources
            )
        )
        stable = tuple(sorted(candidates, key=lambda candidate: candidate.identity))
        mass_candidates = tuple(
            sorted(
                (
                    candidate
                    for candidate in candidates
                    if candidate.neutral_mass is not None and candidate.neutral_mass > 0
                ),
                key=lambda candidate: (float(candidate.neutral_mass), candidate.identity),
            )
        )
        cached = _SourcePool(
            candidates=candidates,
            identities=frozenset(candidate.identity for candidate in candidates),
            stable_candidates=stable,
            mass_candidates=mass_candidates,
            mass_identities=frozenset(candidate.identity for candidate in mass_candidates),
            masses=tuple(float(candidate.neutral_mass) for candidate in mass_candidates),
        )
        self._pools[query_source] = cached
        return cached

    def select(
        self,
        *,
        query_identity: str,
        query_source: str,
        precursor_mz: float | None,
        adduct: str | None,
        cap: int,
        regime: str,
    ) -> CandidateSelection:
        if cap <= 0:
            raise BaselineInputError("Candidate cap must be positive.")
        pool = self._pool(query_source)
        excluded = query_identity if regime == "R3" else None
        full_pool_ids = pool.identities - {query_identity} if excluded is not None else pool.identities
        mass_candidates = (
            pool.mass_candidates if excluded is None
            else tuple(candidate for candidate in pool.mass_candidates if candidate.identity != excluded)
        )
        mass_eligible_ids = (
            pool.mass_identities
            if excluded is None
            else frozenset(candidate.identity for candidate in mass_candidates)
        )
        mass_values = (
            pool.masses
            if excluded is None
            else tuple(float(candidate.neutral_mass) for candidate in mass_candidates)
        )
        inferred_mass: float | None = None
        mass_status = "unsupported_missing_precursor_or_adduct"
        if precursor_mz is not None and adduct:
            try:
                inferred_mass = neutral_mass_from_precursor_mz(precursor_mz, adduct)
                mass_status = "supported"
            except (AdductError, ValueError, TypeError):
                mass_status = "unsupported_adduct_or_precursor"
        effective_mass_ids = mass_eligible_ids if inferred_mass is not None else full_pool_ids
        if inferred_mass is not None:
            candidates = _nearest_mass_candidates(
                mass_candidates, inferred_mass, cap, masses=mass_values
            )
        else:
            candidates = tuple(
                candidate
                for candidate in pool.stable_candidates
                if excluded is None or candidate.identity != excluded
            )[:cap]
        selection = CandidateSelection(
            query_identity=query_identity,
            query_source=query_source,
            regime=regime,
            cap=cap,
            candidates=candidates,
            full_pool_ids=frozenset(full_pool_ids),
            mass_eligible_ids=frozenset(effective_mass_ids),
            full_answer_present=query_identity in full_pool_ids,
            mass_answer_present=query_identity in effective_mass_ids,
            shortlist_answer_present=query_identity in {candidate.identity for candidate in candidates},
            full_pool_size=len(full_pool_ids),
            mass_eligible_size=len(effective_mass_ids),
            inferred_neutral_mass=inferred_mass,
            mass_supported=inferred_mass is not None,
            mass_status=mass_status,
        )
        if regime == "R3":
            # Membership is derived from the actual P0 set before ranking. The
            # witness avoids copying a potentially very large pool solely to
            # repeat the core invariant check.
            assert_r3_candidate_absence(
                [query_identity], [query_identity] if query_identity in full_pool_ids else []
            )
        return selection


def _nearest_mass_candidates(
    candidates: Sequence[Candidate],
    query_mass: float,
    cap: int,
    *,
    masses: Sequence[float] | None = None,
) -> tuple[Candidate, ...]:
    if not candidates:
        return ()
    mass_values = masses if masses is not None else tuple(float(candidate.neutral_mass) for candidate in candidates)
    right = bisect_left(mass_values, query_mass)
    left = right - 1
    selected: list[Candidate] = []
    while len(selected) < cap and (left >= 0 or right < len(candidates)):
        left_candidate = candidates[left] if left >= 0 else None
        right_candidate = candidates[right] if right < len(candidates) else None
        if left_candidate is None:
            chosen = right_candidate
            right += 1
        elif right_candidate is None:
            chosen = left_candidate
            left -= 1
        else:
            left_key = (abs(float(left_candidate.neutral_mass) - query_mass), left_candidate.identity)
            right_key = (abs(float(right_candidate.neutral_mass) - query_mass), right_candidate.identity)
            if left_key <= right_key:
                chosen = left_candidate
                left -= 1
            else:
                chosen = right_candidate
                right += 1
        if chosen is not None:
            selected.append(chosen)
    return tuple(selected)


def _candidate_asset(root: Path, audit: Mapping[str, Any]) -> tuple[Path, str]:
    """Choose immutable source membership over the legacy identity-only index."""

    snapshot = audit.get("p0_source_snapshot")
    if isinstance(snapshot, str):
        path = root / snapshot
        if not path.is_file():
            raise BaselineInputError(f"P0 source snapshot is missing: {path}")
        return path, "p0_source_snapshot"
    legacy = audit.get("identity_index")
    if not isinstance(legacy, str):
        raise BaselineInputError(
            "Audit manifest has neither p0_source_snapshot nor legacy identity_index."
        )
    path = root / legacy
    if not path.is_file():
        raise BaselineInputError(f"Legacy identity index is missing: {path}")
    return path, "legacy_identity_index_compatibility"


def _source_value(value: object) -> str:
    if value is None:
        return "__missing_source__"
    source = str(value).strip()
    return source or "__missing_source__"


def _snapshot_candidate_catalog(root: Path, path: Path) -> CandidateCatalog:
    """Aggregate immutable `(identity, source)` P0 rows without applying R2."""

    import pyarrow.parquet as pq

    required = {
        "identity",
        "source",
        "normalized_smiles",
        "canonical_tautomer_smiles",
        "neutral_mass",
        "source_rows",
    }
    parquet = pq.ParquetFile(path)
    missing = sorted(required - set(parquet.schema_arrow.names))
    if missing:
        raise BaselineInputError(f"P0 source snapshot lacks required fields: {missing}")
    states: dict[str, dict[str, Any]] = {}
    missing_source_memberships = 0
    source_memberships = 0
    declared_rows = 0
    for batch in parquet.iter_batches(batch_size=65_536, columns=sorted(required)):
        for row in batch.to_pylist():
            identity = str(row.get("identity") or "").strip()
            if not identity:
                raise BaselineInputError("P0 source snapshot contains an empty identity.")
            source = _source_value(row.get("source"))
            if source == "__missing_source__":
                missing_source_memberships += 1
            source_memberships += 1
            declared = _finite_float(row.get("source_rows"))
            if declared is not None and declared > 0:
                declared_rows += int(declared)
            state = states.setdefault(
                identity,
                {
                    "sources": set(),
                    "masses": set(),
                    "normalized_smiles": set(),
                    "canonical_tautomer_smiles": set(),
                },
            )
            state["sources"].add(source)
            mass = _finite_float(row.get("neutral_mass"))
            if mass is not None and mass > 0:
                state["masses"].add(mass)
            normalized_smiles = row.get("normalized_smiles")
            if normalized_smiles:
                state["normalized_smiles"].add(str(normalized_smiles))
            canonical_tautomer_smiles = row.get("canonical_tautomer_smiles")
            if canonical_tautomer_smiles:
                state["canonical_tautomer_smiles"].add(str(canonical_tautomer_smiles))
    candidates: list[Candidate] = []
    mass_conflicts = 0
    normalized_smiles_conflicts = 0
    canonical_tautomer_smiles_conflicts = 0
    for identity, state in sorted(states.items()):
        masses = sorted(state["masses"])
        normalized_smiles = sorted(state["normalized_smiles"])
        canonical_tautomer_smiles = sorted(state["canonical_tautomer_smiles"])
        if len(masses) > 1:
            mass_conflicts += 1
        if len(normalized_smiles) > 1:
            normalized_smiles_conflicts += 1
        if len(canonical_tautomer_smiles) > 1:
            canonical_tautomer_smiles_conflicts += 1
        candidates.append(
            Candidate(
                identity=identity,
                # Do not arbitrarily choose a source-specific structure or
                # mass if the purportedly immutable identity snapshot conflicts.
                neutral_mass=masses[0] if len(masses) == 1 else None,
                # Source-normalized SMILES can legitimately vary within a
                # documented score identity. B2 needs the audited canonical
                # tautomer representation, while retaining source membership
                # for P0/R1 leakage control. Do not choose arbitrarily if
                # the canonical representation itself conflicts.
                canonical_smiles=(
                    canonical_tautomer_smiles[0]
                    if len(canonical_tautomer_smiles) == 1
                    else None
                ),
                sources=tuple(sorted(state["sources"])),
            )
        )
    return CandidateCatalog(
        candidates,
        provenance={
            "candidate_asset": safe_relpath(path, root),
            "candidate_asset_kind": "p0_source_snapshot",
            "candidate_snapshot_pre_r2": True,
            "candidate_source_memberships": source_memberships,
            "candidate_source_rows_declared": declared_rows,
            "candidate_missing_source_memberships": missing_source_memberships,
            "candidate_mass_conflict_identities": mass_conflicts,
            "candidate_normalized_smiles_conflict_identities": normalized_smiles_conflicts,
            "candidate_canonical_tautomer_smiles_conflict_identities": (
                canonical_tautomer_smiles_conflicts
            ),
            "p0_source_policy": "retain membership only when source differs from query_source and is not __missing_source__",
        },
    )


def _legacy_candidate_catalog(root: Path, path: Path) -> CandidateCatalog:
    """Compatibility fallback only; it cannot reconstruct source-row provenance."""

    import pyarrow.parquet as pq

    required = {"identity", "neutral_mass", "canonical_tautomer_smiles", "sources_json"}
    table = pq.read_table(path, columns=sorted(required))
    candidates: list[Candidate] = []
    for row in table.to_pylist():
        try:
            sources_raw = json.loads(row["sources_json"])
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            raise BaselineInputError("Legacy identity index has invalid sources_json.") from exc
        sources = tuple(sorted(_source_value(source) for source in sources_raw if source is not None))
        if not sources:
            continue
        candidates.append(
            Candidate(
                identity=str(row["identity"]),
                neutral_mass=_finite_float(row.get("neutral_mass")),
                canonical_smiles=(
                    str(row["canonical_tautomer_smiles"])
                    if row.get("canonical_tautomer_smiles")
                    else None
                ),
                sources=sources,
            )
        )
    return CandidateCatalog(
        candidates,
        provenance={
            "candidate_asset": safe_relpath(path, root),
            "candidate_asset_kind": "legacy_identity_index_compatibility",
            "candidate_snapshot_pre_r2": False,
            "p0_source_policy": "compatibility fallback; sources_json membership excluding query_source and __missing_source__",
        },
    )


def _load_candidate_catalog(root: Path, audit: Mapping[str, Any]) -> CandidateCatalog:
    path, kind = _candidate_asset(root, audit)
    if kind == "p0_source_snapshot":
        return _snapshot_candidate_catalog(root, path)
    return _legacy_candidate_catalog(root, path)


def _read_r2_exclusions(root: Path, splits: Mapping[str, Any]) -> frozenset[str]:
    import pyarrow.parquet as pq

    value = splits.get("r2_exclusions_path")
    if not isinstance(value, str):
        raise BaselineInputError("Split manifest has no r2_exclusions_path.")
    path = root / value
    if not path.is_file():
        raise BaselineInputError(f"R2 exclusion file is missing: {path}")
    values = pq.read_table(path, columns=["identity"])["identity"].to_pylist()
    return frozenset(str(identity) for identity in values)


def _cohort_matches(row: Mapping[str, Any], cohort: str) -> bool:
    if cohort == "smoke":
        return bool(row.get("is_smoke"))
    if cohort == "bridge":
        return str(row.get("cohort", "")).startswith("bridge_")
    return str(row.get("cohort")) == cohort


def _load_queries(root: Path, splits: Mapping[str, Any], cohort: str) -> tuple[QuerySpec, ...]:
    import pyarrow.parquet as pq

    assignment_value = splits.get("row_assignment_path")
    spectra_value = splits.get("query_spectra_path")
    if not isinstance(assignment_value, str) or not isinstance(spectra_value, str):
        raise BaselineInputError("Split manifest lacks query assignment paths.")
    assignments = pq.read_table(root / assignment_value).to_pylist()
    spectra = pq.read_table(root / spectra_value).to_pylist()
    selected = {
        str(row["identity"]): row for row in assignments if _cohort_matches(row, cohort)
    }
    if not selected:
        raise BaselineInputError(f"No frozen query identities found for cohort {cohort!r}.")
    views_by_identity: dict[str, list[QueryView]] = defaultdict(list)
    for row in spectra:
        identity = str(row["identity"])
        if identity not in selected:
            continue
        energy_class = str(row.get("energy_class") or "").strip().lower()
        if not energy_class:
            energy_class = "merged" if bool(row.get("is_merged_energy")) else "singleton"
        views_by_identity[identity].append(
            QueryView(
                row_index=int(row["row_index"]),
                view_rank=int(row.get("view_rank") or 0),
                quality=_finite_float(row.get("quality")),
                is_merged_energy=energy_class == "merged",
                energy_class=energy_class,
                content_hash=(
                    str(row["content_hash"]).strip() if row.get("content_hash") else None
                ),
            )
        )
    queries = []
    for identity, row in sorted(selected.items()):
        views = tuple(sorted(views_by_identity.get(identity, []), key=lambda value: value.view_rank))
        if not views:
            raise BaselineInputError(f"Frozen query {identity} has no selected spectra.")
        query_source = _source_value(row.get("query_source"))
        if query_source == "__missing_source__":
            raise BaselineInputError(f"Frozen query {identity} has no usable query_source.")
        queries.append(
            QuerySpec(
                identity=identity,
                query_source=query_source,
                cohort=str(row["cohort"]),
                views=views,
            )
        )
    return tuple(queries)


def _r2_reference_mask(index: SparseSpectralIndex, excluded_identities: frozenset[str]) -> np.ndarray:
    codes = [index.identity_to_code[value] for value in excluded_identities if value in index.identity_to_code]
    if not codes:
        return np.ones(len(index.row_indices), dtype=bool)
    return ~np.isin(index.identity_codes, np.asarray(codes, dtype=np.int32))


def _assert_r2_exclusions(
    index: SparseSpectralIndex,
    excluded_identities: frozenset[str],
    queries: Sequence[QuerySpec],
    regimes: Sequence[str],
) -> None:
    """Fail closed if a requested R2/R3 query can still have exact references."""

    codes = [
        index.identity_to_code[value]
        for value in excluded_identities
        if value in index.identity_to_code
    ]
    if codes and np.any(
        _r2_reference_mask(index, excluded_identities)
        & np.isin(index.identity_codes, np.asarray(codes, dtype=np.int32))
    ):
        raise BaselineInputError("R2 spectral exclusion mask failed its identity-level invariant.")
    if any(regime in {"R2", "R3"} for regime in regimes):
        missing = sorted(query.identity for query in queries if query.identity not in excluded_identities)
        if missing:
            preview = ", ".join(missing[:5])
            raise BaselineInputError(
                "Requested R2/R3 queries are not present in the frozen R2 exclusion set: " + preview
            )


def _query_positions(index: SparseSpectralIndex, query: QuerySpec) -> tuple[int | None, ...]:
    return tuple(index.position_for_row(view.row_index) for view in query.views)


def _query_content_codes(index: SparseSpectralIndex, positions: Iterable[int | None]) -> tuple[int, ...]:
    return tuple(
        int(index.content_codes[position])
        for position in positions
        if position is not None and int(index.content_codes[position]) >= 0
    )


def _reference_mask(
    index: SparseSpectralIndex,
    query: QuerySpec,
    positions: Iterable[int | None],
    regime: str,
    r2_mask: np.ndarray,
) -> np.ndarray:
    """Mask held-out source rows and exact query-content copies before retrieval."""

    mask = index.allowed_outside_source(query.query_source)
    index.remove_content_codes(mask, _query_content_codes(index, positions))
    if regime in {"R2", "R3"}:
        mask &= r2_mask
    return mask


def _sparse_jsd_similarity(
    left_indices: np.ndarray,
    left_values: np.ndarray,
    right_indices: np.ndarray,
    right_values: np.ndarray,
) -> float:
    """Exact Jensen-Shannon similarity on two normalized sparse vectors."""

    left = right = 0
    divergence = 0.0
    while left < len(left_indices) or right < len(right_indices):
        if right >= len(right_indices) or (
            left < len(left_indices) and left_indices[left] < right_indices[right]
        ):
            p, q = float(left_values[left]), 0.0
            left += 1
        elif left >= len(left_indices) or right_indices[right] < left_indices[left]:
            p, q = 0.0, float(right_values[right])
            right += 1
        else:
            p, q = float(left_values[left]), float(right_values[right])
            left += 1
            right += 1
        midpoint = 0.5 * (p + q)
        if p > 0:
            divergence += 0.5 * p * math.log(p / midpoint)
        if q > 0:
            divergence += 0.5 * q * math.log(q / midpoint)
    return max(0.0, 1.0 - divergence / math.log(2.0))


def _screen_reference_rows(
    index: SparseSpectralIndex,
    query_position: int,
    allowed_mask: np.ndarray,
    *,
    candidate_identity_codes: frozenset[int] | None = None,
    screen_limit: int = B1_SCREEN_LIMIT,
) -> tuple[tuple[int, ...], int]:
    """Use sparse postings as a bounded screen before exact JSD reranking."""

    query_vector = index.csr.getrow(query_position)
    if query_vector.nnz == 0:
        return (), 0
    feature_order = sorted(
        zip(query_vector.indices.tolist(), query_vector.data.tolist()), key=lambda item: (-item[1], item[0])
    )
    posting_budget = MAX_POSTINGS_PER_QUERY
    used_postings = 0
    maximum_posting = max(64, int(index.csr.shape[0] * MAX_POSTING_FRACTION))
    accumulators: dict[int, float] = {}
    for feature, query_value in feature_order:
        start, stop = int(index.csc.indptr[feature]), int(index.csc.indptr[feature + 1])
        posting_count = stop - start
        if posting_count == 0 or posting_count > maximum_posting:
            continue
        if used_postings + posting_count > posting_budget:
            continue
        rows = index.csc.indices[start:stop]
        values = index.csc.data[start:stop]
        used_postings += posting_count
        for row_position, value in zip(rows.tolist(), values.tolist(), strict=True):
            if not allowed_mask[row_position]:
                continue
            if (
                candidate_identity_codes is not None
                and int(index.identity_codes[row_position]) not in candidate_identity_codes
            ):
                continue
            accumulators[row_position] = accumulators.get(row_position, 0.0) + float(query_value) * float(value)
    screened = sorted(
        accumulators,
        key=lambda position: (-accumulators[position], int(index.row_indices[position])),
    )[:screen_limit]
    return tuple(screened), used_postings


def entropy_retrieve(
    index: SparseSpectralIndex,
    query_position: int | None,
    allowed_mask: np.ndarray,
    *,
    candidate_identities: frozenset[str] | None = None,
    screen_limit: int = B1_SCREEN_LIMIT,
) -> tuple[tuple[RetrievalHit, ...], int]:
    """Indexed sparse-screen/exact-JSD-rerank retrieval, grouped by identity."""

    if query_position is None:
        return (), 0
    candidate_codes = (
        frozenset(
            index.identity_to_code[value]
            for value in candidate_identities
            if value in index.identity_to_code
        )
        if candidate_identities is not None
        else None
    )
    screened, postings_used = _screen_reference_rows(
        index,
        query_position,
        allowed_mask,
        candidate_identity_codes=candidate_codes,
        screen_limit=screen_limit,
    )
    query_vector = index.csr.getrow(query_position)
    best: dict[str, RetrievalHit] = {}
    for row_position in screened:
        reference = index.csr.getrow(row_position)
        similarity = _sparse_jsd_similarity(
            query_vector.indices,
            query_vector.data,
            reference.indices,
            reference.data,
        )
        identity = index.identity_for_position(row_position)
        candidate = RetrievalHit(identity=identity, score=similarity, row_position=row_position)
        prior = best.get(identity)
        if prior is None or (candidate.score, -int(index.row_indices[row_position])) > (
            prior.score,
            -int(index.row_indices[prior.row_position]),
        ):
            best[identity] = candidate
    ranked = tuple(sorted(best.values(), key=lambda hit: (-hit.score, hit.identity, hit.row_position)))
    return ranked, postings_used


class _FingerprintCache:
    """Lazy RDKit fingerprints; invalid candidate structures remain unscored."""

    def __init__(self) -> None:
        self._values: dict[str, Any | None] = {}
        self._generator: Any | None = None

    def fingerprint(self, candidate: Candidate | None) -> Any | None:
        if candidate is None or not candidate.canonical_smiles:
            return None
        if candidate.identity in self._values:
            return self._values[candidate.identity]
        try:
            from rdkit import Chem
            from rdkit.Chem import rdFingerprintGenerator

            if self._generator is None:
                self._generator = rdFingerprintGenerator.GetMorganGenerator(
                    radius=2, fpSize=FINGERPRINT_BITS
                )
            molecule = Chem.MolFromSmiles(candidate.canonical_smiles)
            value = self._generator.GetFingerprint(molecule) if molecule is not None else None
        except Exception:
            value = None
        self._values[candidate.identity] = value
        return value


def nearest_neighbor_fingerprint_scores(
    index: SparseSpectralIndex,
    query_position: int | None,
    allowed_mask: np.ndarray,
    selection: CandidateSelection,
    catalog: CandidateCatalog,
    fingerprints: _FingerprintCache,
) -> tuple[dict[str, float], int]:
    """Transfer sparse entropy-neighbour evidence to P0 candidates by fingerprints."""

    hits, postings_used = entropy_retrieve(index, query_position, allowed_mask)
    neighbours = tuple(hit for hit in hits if hit.score > 0)[:B2_NEIGHBOR_LIMIT]
    if not neighbours:
        return {}, postings_used
    try:
        from rdkit import DataStructs
    except ImportError:
        return {}, postings_used
    neighbor_fingerprints = []
    for hit in neighbours:
        fingerprint = fingerprints.fingerprint(catalog.by_identity.get(hit.identity))
        if fingerprint is not None:
            neighbor_fingerprints.append((hit, fingerprint))
    if not neighbor_fingerprints:
        return {}, postings_used
    normalizer = sum(hit.score for hit, _ in neighbor_fingerprints)
    if normalizer <= 0:
        return {}, postings_used
    scores: dict[str, float] = {}
    for candidate in selection.candidates:
        fingerprint = fingerprints.fingerprint(candidate)
        if fingerprint is None:
            continue
        score = sum(
            hit.score * float(DataStructs.TanimotoSimilarity(fingerprint, neighbour_fingerprint))
            for hit, neighbour_fingerprint in neighbor_fingerprints
        ) / normalizer
        if score > 0:
            scores[candidate.identity] = score
    return scores, postings_used


def _rank_score_map(scores: Mapping[str, float]) -> tuple[str, ...]:
    return tuple(
        identity
        for identity, score in sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        if score > 0
    )


def _primary_position(index: SparseSpectralIndex, query: QuerySpec) -> int | None:
    positions = _query_positions(index, query)
    return positions[0] if positions else None


def _candidate_selection_for_query(
    catalog: CandidateCatalog,
    index: SparseSpectralIndex,
    query: QuerySpec,
    regime: str,
    cap: int,
) -> tuple[CandidateSelection, int | None]:
    position = _primary_position(index, query)
    precursor = _finite_float(index.precursor_mz[position]) if position is not None else None
    adduct = index.adduct_for_position(position) if position is not None else None
    return (
        catalog.select(
            query_identity=query.identity,
            query_source=query.query_source,
            precursor_mz=precursor,
            adduct=adduct,
            cap=cap,
            regime=regime,
        ),
        position,
    )


def _b0_rank(selection: CandidateSelection) -> tuple[str, ...]:
    """Mass-only B0 has no score when the query ion cannot be converted."""

    if not selection.mass_supported or selection.inferred_neutral_mass is None:
        return ()
    ordered = sorted(
        selection.candidates,
        key=lambda candidate: (
            abs(float(candidate.neutral_mass) - selection.inferred_neutral_mass)
            if candidate.neutral_mass is not None
            else math.inf,
            candidate.identity,
        ),
    )
    return tuple(candidate.identity for candidate in ordered)


def _b1_rank(
    index: SparseSpectralIndex,
    query_position: int | None,
    allowed_mask: np.ndarray,
    selection: CandidateSelection,
    regime: str,
) -> tuple[tuple[str, ...], int, str]:
    if query_position is None:
        return (), 0, "missing_or_invalid_query_spectrum"
    if regime in {"R2", "R3"}:
        # Query identities are in the R2 spectral exclusion set.  An exact
        # library hit is therefore zero by construction, not a retrieval test.
        return (), 0, "r2_exact_library_zero_by_construction"
    hits, postings = entropy_retrieve(
        index,
        query_position,
        allowed_mask,
        candidate_identities=selection.shortlist_ids,
    )
    return tuple(hit.identity for hit in hits), postings, "indexed_jsd_screen_rerank"


def _selection_failure(selection: CandidateSelection, score: QueryScore, method_status: str) -> str:
    if method_status.startswith("unsupported_") or method_status == "missing_or_invalid_query_spectrum":
        return method_status
    if method_status == "r2_exact_library_zero_by_construction":
        return method_status
    if not selection.full_answer_present:
        return "answer_absent_full_P0"
    if selection.mass_supported and not selection.mass_answer_present:
        return "answer_lost_before_mass_shortlist"
    if not selection.shortlist_answer_present:
        return "answer_lost_at_candidate_cap"
    if score.answer_rank is None:
        return "answer_present_but_not_ranked_top25"
    return "answer_ranked_top25"


def _candidate_accounting_row(
    *,
    run_id: str,
    query: QuerySpec,
    selection: CandidateSelection,
) -> dict[str, Any]:
    return {
        "producing_run_id": run_id,
        "query_id": query.identity,
        "query_source": query.query_source,
        "cohort": query.cohort,
        "regime": selection.regime,
        "candidate_pool": "P0_reference_source_structures",
        "candidate_cap": selection.cap,
        "full_pool_candidates": selection.full_pool_size,
        "mass_eligible_candidates": selection.mass_eligible_size,
        "shortlist_candidates": len(selection.candidates),
        "answer_in_full_pool": selection.full_answer_present,
        "answer_after_mass_filter": selection.mass_answer_present,
        "answer_after_shortlist": selection.shortlist_answer_present,
        "mass_supported": selection.mass_supported,
        "mass_status": selection.mass_status,
        "p1_coconut_status": P1_STATUS,
    }


def _aggregate_baseline_row(
    *,
    run_id: str,
    cohort: str,
    regime: str,
    cap: int,
    baseline_id: str,
    method: str,
    scores: Sequence[QueryScore],
    selections: Mapping[str, CandidateSelection],
    notes: str,
) -> dict[str, Any]:
    metrics = aggregate_molecule_scores(scores)
    survived = {query_id: selection.shortlist_answer_present for query_id, selection in selections.items()}
    decomposition = decompose_mrr_by_candidate_survival(scores, survived)
    surviving_scores = [score for score in scores if survived[score.query_id]]
    conditional_hits = {
        rank: (
            sum(score.hit_at(rank) for score in surviving_scores) / len(surviving_scores)
            if surviving_scores
            else None
        )
        for rank in (1, 5, 10, 25)
    }
    return {
        "producing_run_id": run_id,
        "cohort": cohort,
        "regime": regime,
        "candidate_cap": cap,
        "baseline_id": baseline_id,
        "method": method,
        "candidate_pool": "P0_reference_source_structures",
        "p1_coconut_status": P1_STATUS,
        "n_molecules": metrics.n_molecules,
        "mrr_at_25": metrics.mrr_at_25,
        "hit_at_1": metrics.hit_at[1],
        "hit_at_5": metrics.hit_at[5],
        "hit_at_10": metrics.hit_at[10],
        "hit_at_25": metrics.hit_at[25],
        "n_missing_predictions": metrics.n_missing_predictions,
        "n_invalid_prediction_slots": metrics.n_invalid_prediction_slots,
        "full_pool_coverage": sum(value.full_answer_present for value in selections.values())
        / len(selections),
        "mass_eligible_coverage": sum(value.mass_answer_present for value in selections.values())
        / len(selections),
        "shortlist_coverage": decomposition.coverage,
        "conditional_mrr_at_25": decomposition.conditional_mrr_at_25,
        "shortlist_survivor_count": decomposition.n_survived,
        "conditional_hit_at_1": conditional_hits[1],
        "conditional_hit_at_5": conditional_hits[5],
        "conditional_hit_at_10": conditional_hits[10],
        "conditional_hit_at_25": conditional_hits[25],
        "coverage_times_conditional_mrr": (
            decomposition.coverage * decomposition.conditional_mrr_at_25
            if decomposition.conditional_mrr_at_25 is not None
            else None
        ),
        "notes": notes,
    }


def _write_csv(path: Path, rows: Sequence[Mapping[str, Any]], default_fields: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(default_fields)
    for row in rows:
        for field in row:
            if field not in fields:
                fields.append(field)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=fields,
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def _append_csv(path: Path, rows: Sequence[Mapping[str, Any]], default_fields: Sequence[str]) -> None:
    """Retain independently produced cohort/run rows in a shared evidence table."""

    existing: list[dict[str, str]] = []
    if path.is_file():
        with path.open("r", encoding="utf-8", newline="") as stream:
            existing = [dict(row) for row in csv.DictReader(stream)]
    _write_csv(path, [*existing, *rows], default_fields)


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, sort_keys=True, default=str) + "\n")
    temporary.replace(path)


def _requested_regimes(regime: str) -> tuple[str, ...]:
    if regime == "not-applicable":
        return ("R1", "R2")
    if regime not in {"R1", "R2", "R3"}:
        raise BaselineInputError(f"Unsupported regime {regime!r}.")
    return (regime,)


def _candidate_caps(cohort: str) -> tuple[int, ...]:
    return (
        (PRIMARY_CANDIDATE_CAP, DEVELOPMENT_SENSITIVITY_CAP)
        if cohort == "development"
        else (PRIMARY_CANDIDATE_CAP,)
    )


def _stage_inputs(root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        audit = require_validated_audit(root)
    except AuditIntegrityError as exc:
        raise BaselineInputError(str(exc)) from exc
    splits = read_json(root / "manifests" / "splits_manifest.json")
    if not isinstance(splits, dict):
        raise BaselineInputError("Missing splits manifest; run the split stage first.")
    return audit, splits


def run_baselines(
    *,
    root: Path,
    config: dict[str, Any],
    config_path: Path,
    run: Any,
    cohort: str,
    regime: str,
) -> dict[str, Any]:
    """Run B0/B1/B2 on a frozen molecule cohort without dense all-pairs search."""

    del config_path  # The stage runner has already recorded this provenance.
    audit, splits = _stage_inputs(root)
    index, cache_artifacts, cache_status = load_or_build_sparse_index(root, audit)
    catalog = _load_candidate_catalog(root, audit)
    queries = _load_queries(root, splits, cohort)
    r2_exclusions = _read_r2_exclusions(root, splits)
    r2_mask = _r2_reference_mask(index, r2_exclusions)
    requested_regimes = _requested_regimes(regime)
    _assert_r2_exclusions(index, r2_exclusions, queries, requested_regimes)

    table_rows: list[dict[str, Any]] = []
    failure_rows: list[dict[str, Any]] = []
    comparison_rows: list[dict[str, Any]] = []
    b2_artifact_rows: list[dict[str, Any]] = []
    fingerprints = _FingerprintCache()
    bootstrap_resamples = int(config.get("evaluation", {}).get("bootstrap_resamples", 2_000))
    bootstrap_seed = int(config.get("seed", 20_260_916))

    for selected_regime in requested_regimes:
        for cap in _candidate_caps(cohort):
            selections: dict[str, CandidateSelection] = {}
            score_sets: dict[str, list[QueryScore]] = {"B0": [], "B1": [], "B2": []}
            score_maps: dict[str, dict[str, float]] = {"B0": {}, "B1": {}, "B2": {}}
            for query in queries:
                selection, primary_position = _candidate_selection_for_query(
                    catalog, index, query, selected_regime, cap
                )
                selections[query.identity] = selection
                all_positions = _query_positions(index, query)
                allowed_mask = _reference_mask(
                    index, query, all_positions, selected_regime, r2_mask
                )

                b0 = score_ranked_identities(query.identity, query.identity, _b0_rank(selection))
                b1_rank, b1_postings, b1_status = _b1_rank(
                    index, primary_position, allowed_mask, selection, selected_regime
                )
                b1 = score_ranked_identities(query.identity, query.identity, b1_rank)
                if primary_position is None:
                    b2_scores, b2_postings, b2_status = {}, 0, "missing_or_invalid_query_spectrum"
                else:
                    b2_scores, b2_postings = nearest_neighbor_fingerprint_scores(
                        index,
                        primary_position,
                        allowed_mask,
                        selection,
                        catalog,
                        fingerprints,
                    )
                    b2_status = "nearest_neighbor_fingerprint_propagation_fallback"
                    if not b2_scores:
                        b2_status += "_no_positive_candidate_score"
                b2_rank = _rank_score_map(b2_scores)
                b2 = score_ranked_identities(query.identity, query.identity, b2_rank)
                for baseline, score in (("B0", b0), ("B1", b1), ("B2", b2)):
                    score_sets[baseline].append(score)
                    score_maps[baseline][query.identity] = score.reciprocal_rank

                failure = _candidate_accounting_row(run_id=run.run_id, query=query, selection=selection)
                failure.update(
                    {
                        "primary_query_row_index": query.views[0].row_index,
                        "primary_spectrum_in_sparse_index": primary_position is not None,
                        "B0_answer_rank": b0.answer_rank,
                        "B0_failure_stage": _selection_failure(selection, b0, selection.mass_status),
                        "B1_answer_rank": b1.answer_rank,
                        "B1_failure_stage": _selection_failure(selection, b1, b1_status),
                        "B1_postings_screened": b1_postings,
                        "B1_status": b1_status,
                        "B2_answer_rank": b2.answer_rank,
                        "B2_failure_stage": _selection_failure(selection, b2, b2_status),
                        "B2_postings_screened": b2_postings,
                        "B2_status": b2_status,
                    }
                )
                failure_rows.append(failure)
                b2_artifact_rows.append(
                    {
                        "producing_run_id": run.run_id,
                        "query_id": query.identity,
                        "query_source": query.query_source,
                        "cohort": cohort,
                        "regime": selected_regime,
                        "candidate_cap": cap,
                        "method": "nearest_neighbor_fingerprint_propagation_fallback",
                        "source_blind_scoring": True,
                        "primary_query_row_index": query.views[0].row_index,
                        "postings_screened": b2_postings,
                        "candidate_scores_top25": [
                            {"identity": identity, "score": score}
                            for identity, score in sorted(
                                b2_scores.items(), key=lambda item: (-item[1], item[0])
                            )[:25]
                        ],
                    }
                )

            table_rows.extend(
                [
                    _aggregate_baseline_row(
                        run_id=run.run_id,
                        cohort=cohort,
                        regime=selected_regime,
                        cap=cap,
                        baseline_id="B0",
                        method="neutral_mass_absolute_distance_deterministic",
                        scores=score_sets["B0"],
                        selections=selections,
                        notes="Uses only precursor m/z and listed ion arithmetic; no formula feature.",
                    ),
                    _aggregate_baseline_row(
                        run_id=run.run_id,
                        cohort=cohort,
                        regime=selected_regime,
                        cap=cap,
                        baseline_id="B1",
                        method="indexed_entropy_jsd_retrieval_approximation",
                        scores=score_sets["B1"],
                        selections=selections,
                        notes=(
                            "Sparse posting-list screen followed by exact JSD rerank; R2 exact-library "
                            "scores are zero by construction."
                        ),
                    ),
                    _aggregate_baseline_row(
                        run_id=run.run_id,
                        cohort=cohort,
                        regime=selected_regime,
                        cap=cap,
                        baseline_id="B2",
                        method="nearest_neighbor_fingerprint_propagation_fallback",
                        scores=score_sets["B2"],
                        selections=selections,
                        notes=(
                            "Fallback only; not a reproduction or a claim about the public analogue-propagation ranker."
                        ),
                    ),
                ]
            )
            for baseline_name, comparison_name in (("B0", "B1"), ("B0", "B2"), ("B1", "B2")):
                bootstrap = paired_bootstrap_mrr_difference(
                    score_maps[baseline_name],
                    score_maps[comparison_name],
                    n_resamples=bootstrap_resamples,
                    seed=bootstrap_seed,
                )
                comparison_rows.append(
                    {
                        "producing_run_id": run.run_id,
                        "cohort": cohort,
                        "regime": selected_regime,
                        "candidate_cap": cap,
                        "comparison": f"{comparison_name}-{baseline_name}",
                        "n_molecules": bootstrap.n_molecules,
                        "mrr_delta": bootstrap.observed_delta,
                        "ci95_low": bootstrap.ci_low,
                        "ci95_high": bootstrap.ci_high,
                        "n_improved": bootstrap.n_improved,
                        "n_worsened": bootstrap.n_worsened,
                        "n_tied": bootstrap.n_tied,
                        "bootstrap_resamples": bootstrap.n_resamples,
                        "bootstrap_seed": bootstrap.seed,
                    }
                )

    baseline_path = root / "tables" / "baselines.csv"
    failure_path = root / "tables" / "candidate_failure_accounting.csv"
    comparison_path = root / "tables" / "paired_comparisons.csv"
    b2_path = run.directory / f"b2_scores-{cohort}-{regime}.jsonl"
    _append_csv(
        baseline_path,
        table_rows,
        ["producing_run_id", "cohort", "regime", "candidate_cap", "baseline_id", "mrr_at_25"],
    )
    _append_csv(
        failure_path,
        failure_rows,
        ["producing_run_id", "query_id", "cohort", "regime", "candidate_cap"],
    )
    _append_csv(
        comparison_path,
        comparison_rows,
        ["producing_run_id", "cohort", "regime", "candidate_cap", "comparison", "mrr_delta"],
    )
    _write_jsonl(b2_path, b2_artifact_rows)
    index_manifest = next((path for path in cache_artifacts if "manifest" in path.name), None)
    return {
        "artifacts": [
            str(path)
            for path in (baseline_path, failure_path, comparison_path, b2_path, index_manifest)
            if path is not None
        ],
        "metrics_path": str(baseline_path),
        "n_identities_attempted": len(queries),
        "n_identities_scored": len(queries),
        "summary": {
            "cohort": cohort,
            "regimes": list(requested_regimes),
            "candidate_caps": list(_candidate_caps(cohort)),
            "queries": len(queries),
            "sparse_index_cache": cache_status,
            "candidate_catalog": catalog.provenance,
            "p1_coconut": P1_STATUS,
            "cpu_workers_used": 1,
        },
    }


@dataclass(frozen=True)
class _ViewScore:
    view: QueryView
    position: int | None
    scores: dict[str, float]
    postings_screened: int


@dataclass(frozen=True)
class _ScoreCalibration:
    """A frozen, label-free empirical CDF of positive raw B2 scores."""

    context: dict[str, Any]
    manifest_path: Path
    knots_path: Path
    knot_values: np.ndarray
    cumulative_counts: np.ndarray
    raw_score_count: int
    raw_score_digest: str

    def transform(self, scores: Mapping[str, float]) -> dict[str, float]:
        """Map present positive scores into the frozen development score scale."""

        identities: list[str] = []
        raw_values: list[float] = []
        for identity, raw_score in scores.items():
            score = _finite_float(raw_score)
            if score is not None and score > 0:
                identities.append(str(identity))
                raw_values.append(score)
        if not raw_values:
            return {}
        if self.raw_score_count == 0:
            raise BaselineInputError(
                "Frozen development calibration contains no positive raw B2 scores and cannot "
                "calibrate nonempty confirmation scores."
            )
        locations = np.searchsorted(
            self.knot_values, np.asarray(raw_values, dtype=np.float64), side="right"
        )
        ranks = np.ones(len(locations), dtype=np.int64)
        observed = locations > 0
        ranks[observed] = self.cumulative_counts[locations[observed] - 1]
        calibrated = ranks.astype(np.float64) / float(self.raw_score_count)
        return {identity: float(value) for identity, value in zip(identities, calibrated, strict=True)}


def _calibration_context(
    root: Path, *, regime: str, cap: int, development_view_filter_sha256: str
) -> dict[str, Any]:
    audit_manifest = root / "manifests" / "audit_manifest.json"
    split_manifest = root / "manifests" / "splits_manifest.json"
    if not audit_manifest.is_file() or not split_manifest.is_file():
        raise BaselineInputError("Score calibration requires the immutable audit and split manifests.")
    return {
        "version": SCORE_CALIBRATION_VERSION,
        "score_kind": SCORE_CALIBRATION_KIND,
        "audit_manifest_sha256": sha256_file(audit_manifest),
        "split_manifest_sha256": sha256_file(split_manifest),
        "regime": str(regime),
        "candidate_cap": int(cap),
        "candidate_pool": "P0_reference_source_structures",
        "raw_score_source": "nearest_neighbor_fingerprint_propagation_fallback",
        "view_filter_version": VIEW_FILTER_VERSION,
        "development_view_filter_sha256": development_view_filter_sha256,
        "raw_score_parameters": {
            "index_version": INDEX_VERSION,
            "fingerprint_bits": FINGERPRINT_BITS,
            "neighbor_limit": B2_NEIGHBOR_LIMIT,
        },
        "missing_score_policy": "Absent or nonpositive candidate scores remain absent; calibration never adds candidates.",
    }


def _calibration_paths(root: Path, context: Mapping[str, Any]) -> tuple[Path, Path]:
    key = sha256_text(canonical_json(context))[:20]
    stem = f"{SCORE_CALIBRATION_VERSION}-{key}"
    return (
        root / "manifests" / "multiview_calibrators" / f"{stem}.json",
        root / "data" / "processed" / "multiview_calibrators" / f"{stem}.npz",
    )


def _positive_raw_score_values(scores_by_view: Iterable[Mapping[str, float]]) -> np.ndarray:
    """Collect score values only; neither answers nor outcome labels enter this fit."""

    values: list[float] = []
    for scores in scores_by_view:
        for raw_score in scores.values():
            score = _finite_float(raw_score)
            if score is not None and score > 0:
                values.append(score)
    return np.asarray(sorted(values), dtype=np.float64)


def _raw_score_digest(values: np.ndarray) -> str:
    canonical = np.asarray(values, dtype="<f8")
    return sha256_bytes(canonical.tobytes(order="C"))


def _write_calibration_knots(
    path: Path, knot_values: np.ndarray, cumulative_counts: np.ndarray
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("wb") as stream:
            np.savez_compressed(
                stream,
                knot_values=np.asarray(knot_values, dtype=np.float64),
                cumulative_counts=np.asarray(cumulative_counts, dtype=np.int64),
            )
        temporary.replace(path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def _artifact_path(root: Path, value: object) -> Path:
    if not isinstance(value, str) or not value:
        raise BaselineInputError("Frozen score calibration has no valid knot asset path.")
    path = Path(value)
    return path if path.is_absolute() else root / path


def _load_frozen_score_calibration(root: Path, context: Mapping[str, Any]) -> _ScoreCalibration:
    manifest_path, expected_knots_path = _calibration_paths(root, context)
    payload = read_json(manifest_path)
    if not isinstance(payload, dict):
        raise BaselineInputError(f"Missing frozen development score calibration: {manifest_path}")
    if payload.get("context") != dict(context):
        raise BaselineInputError("Frozen score calibration context does not match the audit/split/regime/cap.")
    if payload.get("version") != SCORE_CALIBRATION_VERSION:
        raise BaselineInputError("Frozen score calibration version is incompatible with this code.")
    if payload.get("fit_cohort") != "development" or payload.get("fit_is_label_free") is not True:
        raise BaselineInputError("Frozen score calibration was not recorded as a label-free development fit.")
    knots_path = _artifact_path(root, payload.get("knot_asset"))
    if knots_path.resolve() != expected_knots_path.resolve():
        raise BaselineInputError("Frozen score calibration knot path does not match its immutable key.")
    if not knots_path.is_file():
        raise BaselineInputError(f"Frozen score calibration knot asset is missing: {knots_path}")
    expected_hash = payload.get("knot_asset_sha256")
    if not isinstance(expected_hash, str) or sha256_file(knots_path) != expected_hash:
        raise BaselineInputError("Frozen score calibration knot asset hash does not match its manifest.")
    try:
        with np.load(knots_path, allow_pickle=False) as archive:
            knot_values = np.asarray(archive["knot_values"], dtype=np.float64)
            cumulative_counts = np.asarray(archive["cumulative_counts"], dtype=np.int64)
    except (OSError, KeyError, ValueError) as exc:
        raise BaselineInputError("Frozen score calibration knot asset is unreadable.") from exc
    raw_score_count = payload.get("raw_score_count")
    if not isinstance(raw_score_count, int) or raw_score_count < 0:
        raise BaselineInputError("Frozen score calibration has an invalid raw_score_count.")
    if knot_values.ndim != 1 or cumulative_counts.ndim != 1 or len(knot_values) != len(cumulative_counts):
        raise BaselineInputError("Frozen score calibration knot arrays have incompatible shapes.")
    if len(knot_values):
        if (
            not np.isfinite(knot_values).all()
            or not (knot_values > 0).all()
            or not np.all(knot_values[1:] > knot_values[:-1])
            or not np.all(cumulative_counts[1:] > cumulative_counts[:-1])
            or int(cumulative_counts[-1]) != raw_score_count
        ):
            raise BaselineInputError("Frozen score calibration knot arrays fail integrity checks.")
    elif raw_score_count != 0:
        raise BaselineInputError("Frozen score calibration has scores but no empirical-CDF knots.")
    digest = payload.get("raw_score_digest")
    if not isinstance(digest, str):
        raise BaselineInputError("Frozen score calibration has no raw-score digest.")
    return _ScoreCalibration(
        context=dict(context),
        manifest_path=manifest_path,
        knots_path=knots_path,
        knot_values=knot_values,
        cumulative_counts=cumulative_counts,
        raw_score_count=raw_score_count,
        raw_score_digest=digest,
    )


def _freeze_development_score_calibration(
    root: Path,
    *,
    regime: str,
    cap: int,
    scores_by_view: Iterable[Mapping[str, float]],
    development_view_filter_sha256: str,
) -> _ScoreCalibration:
    """Fit once on raw development scores, then verify rather than overwrite it."""

    context = _calibration_context(
        root,
        regime=regime,
        cap=cap,
        development_view_filter_sha256=development_view_filter_sha256,
    )
    manifest_path, knots_path = _calibration_paths(root, context)
    raw_values = _positive_raw_score_values(scores_by_view)
    raw_digest = _raw_score_digest(raw_values)
    if manifest_path.is_file():
        calibration = _load_frozen_score_calibration(root, context)
        if (
            calibration.raw_score_count != int(raw_values.size)
            or calibration.raw_score_digest != raw_digest
        ):
            raise BaselineInputError(
                "Existing frozen development score calibration does not match the current raw B2 "
                "score distribution; do not overwrite it. Use a new immutable input/version instead."
            )
        return calibration
    knot_values, counts = np.unique(raw_values, return_counts=True)
    cumulative_counts = np.cumsum(counts, dtype=np.int64)
    _write_calibration_knots(knots_path, knot_values, cumulative_counts)
    atomic_json(
        manifest_path,
        {
            "version": SCORE_CALIBRATION_VERSION,
            "created_utc": utc_now(),
            "fit_cohort": "development",
            "fit_is_label_free": True,
            "context": context,
            "raw_score_count": int(raw_values.size),
            "raw_score_digest": raw_digest,
            "raw_score_min": float(raw_values[0]) if len(raw_values) else None,
            "raw_score_max": float(raw_values[-1]) if len(raw_values) else None,
            "knot_asset": safe_relpath(knots_path, root),
            "knot_asset_sha256": sha256_file(knots_path),
            "positive_score_policy": (
                "Positive raw scores use the frozen empirical-CDF rank; scores below the observed "
                "minimum retain one-count support. Absent/nonpositive scores remain absent."
            ),
        },
    )
    return _load_frozen_score_calibration(root, context)


def _resolve_score_calibration(
    root: Path,
    *,
    cohort: str,
    regime: str,
    cap: int,
    scores_by_view: Iterable[Mapping[str, float]],
    development_view_filter_sha256: str = "legacy-unfiltered",
) -> tuple[_ScoreCalibration, str]:
    if cohort == "development":
        return (
            _freeze_development_score_calibration(
                root,
                regime=regime,
                cap=cap,
                scores_by_view=scores_by_view,
                development_view_filter_sha256=development_view_filter_sha256,
            ),
            "development_exploratory_self_fit_label_free",
        )
    if cohort == "confirmation":
        context = _calibration_context(
            root,
            regime=regime,
            cap=cap,
            development_view_filter_sha256=development_view_filter_sha256,
        )
        manifest_path, _ = _calibration_paths(root, context)
        if not manifest_path.is_file():
            raise BaselineInputError(
                "Confirmation requires a matching frozen development score calibration; "
                f"none exists at {manifest_path}."
            )
        return (
            _load_frozen_score_calibration(root, context),
            "confirmation_frozen_development_calibration",
        )
    raise BaselineInputError(
        "Multiview score calibration is defined only for the development fit and confirmation evaluation; "
        f"got cohort {cohort!r}."
    )


def _calibration_columns(
    root: Path,
    calibration: _ScoreCalibration,
    *,
    evaluation_status: str,
    method: str,
) -> dict[str, Any]:
    return {
        "score_calibration": SCORE_CALIBRATION_KIND if method in {"V1", "V2", "V3", "V4", "V5"} else "raw_b2_untransformed",
        "calibration_applied": method in {"V1", "V2", "V3", "V4", "V5"},
        "calibration_fit_cohort": "development",
        "calibration_evaluation_status": evaluation_status,
        "calibration_manifest": safe_relpath(calibration.manifest_path, root),
        "calibration_knot_asset": safe_relpath(calibration.knots_path, root),
        "calibration_raw_score_count": calibration.raw_score_count,
        "calibration_raw_score_digest": calibration.raw_score_digest,
    }


def _fuse_candidate_scores(
    scores_by_view: Sequence[Mapping[str, float]], *, mode: str
) -> dict[str, float]:
    if not scores_by_view:
        return {}
    identities = set().union(*(scores.keys() for scores in scores_by_view))
    if mode == "mean":
        divisor = len(scores_by_view)
        return {
            identity: sum(scores.get(identity, 0.0) for scores in scores_by_view) / divisor
            for identity in identities
            if sum(scores.get(identity, 0.0) for scores in scores_by_view) > 0
        }
    if mode == "max":
        return {
            identity: max(scores.get(identity, 0.0) for scores in scores_by_view)
            for identity in identities
            if max(scores.get(identity, 0.0) for scores in scores_by_view) > 0
        }
    raise BaselineInputError(f"Unsupported fusion mode {mode!r}.")


def _score_from_candidate_scores(query: QuerySpec, scores: Mapping[str, float]) -> QueryScore:
    return score_ranked_identities(query.identity, query.identity, _rank_score_map(scores))


def _view_budget_label(value: int | None) -> str:
    return "all" if value is None else str(value)


def _paired_multiview_row(
    *,
    run_id: str,
    cohort: str,
    regime: str,
    cap: int,
    view_budget: str,
    method: str,
    v0_scores: Mapping[str, float],
    method_scores: Mapping[str, float],
    eligible: Mapping[str, bool],
    n_resamples: int,
    seed: int,
) -> dict[str, Any]:
    common = sorted(query_id for query_id, value in eligible.items() if value)
    base = {
        "producing_run_id": run_id,
        "cohort": cohort,
        "regime": regime,
        "candidate_cap": cap,
        "view_budget": view_budget,
        "comparison": f"{method}-V0",
        "n_full_cohort": len(v0_scores),
        "n_common_eligible": len(common),
        "bootstrap_resamples": n_resamples,
        "bootstrap_seed": seed,
    }
    if not common:
        return {**base, "status": "no_common_eligible_queries"}
    bootstrap = paired_bootstrap_mrr_difference(
        {query_id: v0_scores[query_id] for query_id in common},
        {query_id: method_scores[query_id] for query_id in common},
        n_resamples=n_resamples,
        seed=seed,
    )
    return {
        **base,
        "status": "paired_bootstrap_complete",
        "mrr_delta": bootstrap.observed_delta,
        "ci95_low": bootstrap.ci_low,
        "ci95_high": bootstrap.ci_high,
        "n_improved": bootstrap.n_improved,
        "n_worsened": bootstrap.n_worsened,
        "n_tied": bootstrap.n_tied,
    }


def _multiview_row(
    *,
    run_id: str,
    cohort: str,
    regime: str,
    cap: int,
    view_budget: str,
    method: str,
    scores: Sequence[QueryScore],
    selections: Mapping[str, CandidateSelection],
    eligible: Mapping[str, bool],
    fallbacks: Mapping[str, bool],
    notes: str,
) -> dict[str, Any]:
    row = _aggregate_baseline_row(
        run_id=run_id,
        cohort=cohort,
        regime=regime,
        cap=cap,
        baseline_id=method,
        method="nearest_neighbor_fingerprint_propagation_fallback",
        scores=scores,
        selections=selections,
        notes=notes,
    )
    row.update(
        {
            "view_budget": view_budget,
            "n_common_eligible": sum(eligible.values()),
            "n_fallback_to_V0": sum(fallbacks.values()),
            "candidate_universe_fixed": True,
            "source_blind_scoring": True,
        }
    )
    return row


def _ion_metadata_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _read_audited_view_ion_metadata(
    root: Path, audit: Mapping[str, Any], row_indices: set[int]
) -> tuple[dict[int, dict[str, str | None]], str]:
    """Read only immutable metadata needed to prove a view is ion-compatible."""

    import pyarrow.parquet as pq

    value = audit.get("row_metadata")
    if not isinstance(value, str):
        raise BaselineInputError("Audit manifest has no row_metadata path for multiview filtering.")
    path = root / value
    if not path.is_file():
        raise BaselineInputError(f"Audited row metadata is missing: {path}")
    required = {"row_index", "identity", "source", "polarity", "adduct", "content_hash"}
    parquet = pq.ParquetFile(path)
    missing = sorted(required - set(parquet.schema_arrow.names))
    if missing:
        raise BaselineInputError(
            "Audited row metadata lacks multiview ion-compatibility fields: " + ", ".join(missing)
        )
    found: dict[int, dict[str, str | None]] = {}
    for batch in parquet.iter_batches(batch_size=65_536, columns=sorted(required)):
        for row in batch.to_pylist():
            row_index = int(row["row_index"])
            if row_index not in row_indices:
                continue
            if row_index in found:
                raise BaselineInputError(
                    f"Audited row metadata contains duplicate selected row_index {row_index}."
                )
            found[row_index] = {
                "identity": _ion_metadata_text(row.get("identity")),
                "source": _ion_metadata_text(row.get("source")),
                "polarity": _ion_metadata_text(row.get("polarity")),
                "adduct": _ion_metadata_text(row.get("adduct")),
                "content_hash": _ion_metadata_text(row.get("content_hash")),
            }
    absent = sorted(row_indices - set(found))
    if absent:
        preview = ", ".join(str(value) for value in absent[:5])
        raise BaselineInputError(
            "Audited row metadata is missing frozen multiview rows: " + preview
        )
    return found, sha256_file(path)


def _filter_ion_compatible_multiview_queries(
    root: Path, audit: Mapping[str, Any], queries: Sequence[QuerySpec], cohort: str
) -> tuple[tuple[QuerySpec, ...], list[dict[str, Any]], str]:
    """Keep exact primary-polarity/adduct views only; do not fuse cross-ion data."""

    row_indices = {view.row_index for query in queries for view in query.views}
    metadata, metadata_sha256 = _read_audited_view_ion_metadata(root, audit, row_indices)
    filtered: list[QuerySpec] = []
    records: list[dict[str, Any]] = []
    for query in queries:
        hydrated: list[QueryView] = []
        for view in query.views:
            observed = metadata[view.row_index]
            if observed["identity"] != query.identity or observed["source"] != query.query_source:
                raise BaselineInputError(
                    "Frozen query view metadata does not match its identity/source assignment."
                )
            if view.content_hash is None or observed["content_hash"] != view.content_hash:
                raise BaselineInputError(
                    "Frozen query view content hash does not match immutable audited metadata."
                )
            hydrated.append(
                QueryView(
                    row_index=view.row_index,
                    view_rank=view.view_rank,
                    quality=view.quality,
                    is_merged_energy=view.is_merged_energy,
                    energy_class=view.energy_class,
                    polarity=observed["polarity"],
                    adduct=observed["adduct"],
                    content_hash=view.content_hash,
                )
            )
        hydrated = sorted(hydrated, key=lambda value: value.view_rank)
        if not hydrated or hydrated[0].view_rank != 0:
            raise BaselineInputError("Frozen multiview query has no deterministic view_rank=0 anchor.")
        anchor = hydrated[0]
        reasons: dict[int, str] = {}
        if anchor.polarity is None or anchor.adduct is None:
            retained = (anchor,)
            status = "anchor_missing_polarity_or_adduct_v0_only"
            for view in hydrated[1:]:
                reasons[view.row_index] = "anchor_missing_ion_metadata"
        else:
            retained = tuple(
                view
                for view in hydrated
                if view.polarity == anchor.polarity and view.adduct == anchor.adduct
            )
            if not retained or retained[0].row_index != anchor.row_index:
                raise BaselineInputError("Ion-compatible view filtering removed the frozen primary view.")
            for view in hydrated:
                if view.row_index not in {item.row_index for item in retained}:
                    if view.polarity is None or view.adduct is None:
                        reasons[view.row_index] = "missing_polarity_or_adduct"
                    elif view.polarity != anchor.polarity:
                        reasons[view.row_index] = "polarity_differs_from_primary"
                    else:
                        reasons[view.row_index] = "adduct_differs_from_primary"
            status = "ion_compatible_fusion" if len(retained) >= 2 else "only_primary_ion_compatible"
        filtered.append(
            QuerySpec(
                identity=query.identity,
                query_source=query.query_source,
                cohort=query.cohort,
                views=retained,
            )
        )
        records.append(
            {
                "filter_version": VIEW_FILTER_VERSION,
                "evaluation_cohort": cohort,
                "identity": query.identity,
                "query_source": query.query_source,
                "anchor_row_index": anchor.row_index,
                "anchor_polarity": anchor.polarity,
                "anchor_adduct": anchor.adduct,
                "status": status,
                "input_row_indices": [view.row_index for view in hydrated],
                "retained_row_indices": [view.row_index for view in retained],
                "excluded_row_reasons": {
                    str(row_index): reason for row_index, reason in sorted(reasons.items())
                },
            }
        )
    return tuple(filtered), records, metadata_sha256


def _assert_r1_filter_is_within_frozen_exclusions(
    root: Path, splits: Mapping[str, Any], queries: Sequence[QuerySpec]
) -> None:
    """The runtime filter may narrow, but never broaden, frozen R1 content scope."""

    import pyarrow.parquet as pq

    value = splits.get("r1_content_exclusions_path")
    if not isinstance(value, str):
        raise BaselineInputError("Split manifest has no R1 content exclusion path.")
    path = root / value
    if not path.is_file():
        raise BaselineInputError(f"Frozen R1 content exclusions are missing: {path}")
    needed = {"identity", "query_source", "content_hash"}
    table = pq.read_table(path, columns=sorted(needed))
    permitted = {
        (str(row["identity"]), str(row["query_source"]), str(row["content_hash"]))
        for row in table.to_pylist()
    }
    retained = {
        (query.identity, query.query_source, str(view.content_hash))
        for query in queries
        for view in query.views
        if view.content_hash is not None
    }
    missing = sorted(retained - permitted)
    if missing:
        raise BaselineInputError(
            "Ion-compatible query views are not covered by the frozen R1 content exclusions."
        )
    if any(view.content_hash is None for query in queries for view in query.views):
        raise BaselineInputError("Ion-compatible query views require immutable content hashes.")


def _write_view_filter_artifacts(
    root: Path,
    run: Any,
    cohort: str,
    records: Sequence[Mapping[str, Any]],
    metadata_sha256: str,
) -> dict[str, Any]:
    records_path = run.directory / f"multiview_view_filter-{cohort}.jsonl"
    manifest_path = run.directory / f"multiview_view_filter-{cohort}.json"
    _write_jsonl(records_path, records)
    records_sha256 = sha256_file(records_path)
    n_input_views = sum(len(row["input_row_indices"]) for row in records)
    n_retained_views = sum(len(row["retained_row_indices"]) for row in records)
    n_fusion_eligible = sum(row["status"] == "ion_compatible_fusion" for row in records)
    atomic_json(
        manifest_path,
        {
            "version": VIEW_FILTER_VERSION,
            "cohort": cohort,
            "audit_row_metadata_sha256": metadata_sha256,
            "split_manifest_sha256": sha256_file(root / "manifests" / "splits_manifest.json"),
            "records": safe_relpath(records_path, root),
            "records_sha256": records_sha256,
            "n_queries": len(records),
            "n_input_views": n_input_views,
            "n_retained_views": n_retained_views,
            "n_fusion_eligible": n_fusion_eligible,
            "policy": "retain only views matching frozen view_rank=0 exact audited polarity and adduct; missing anchor metadata is V0-only",
        },
    )
    return {
        "version": VIEW_FILTER_VERSION,
        "records_path": records_path,
        "records_sha256": records_sha256,
        "manifest_path": manifest_path,
        "manifest_sha256": sha256_file(manifest_path),
        "n_queries": len(records),
        "n_input_views": n_input_views,
        "n_retained_views": n_retained_views,
        "n_fusion_eligible": n_fusion_eligible,
    }


def _view_filter_columns(root: Path, filter_info: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "view_filter_version": filter_info["version"],
        "view_filter_manifest": safe_relpath(Path(filter_info["manifest_path"]), root),
        "view_filter_manifest_sha256": filter_info["manifest_sha256"],
        "view_filter_records": safe_relpath(Path(filter_info["records_path"]), root),
        "view_filter_records_sha256": filter_info["records_sha256"],
        "view_filter_queries": filter_info["n_queries"],
        "view_filter_input_views": filter_info["n_input_views"],
        "view_filter_retained_views": filter_info["n_retained_views"],
        "view_filter_fusion_eligible": filter_info["n_fusion_eligible"],
    }


def _frozen_selection_columns(
    root: Path, selection: Mapping[str, Any] | None
) -> dict[str, Any]:
    """Attach immutable confirmation-selection provenance to emitted metrics."""

    if selection is None:
        return {}
    selected = selection.get("selected")
    if not isinstance(selected, Mapping) or not isinstance(selected.get("comparison"), str):
        raise BaselineInputError("Frozen multiview selection has no selected comparison.")
    path = _selection_manifest_path(root)
    if not path.is_file():
        raise BaselineInputError("Frozen multiview selection manifest is unavailable.")
    return {
        "frozen_selection_manifest": safe_relpath(path, root),
        "frozen_selection_manifest_sha256": sha256_file(path),
        "frozen_selection_comparison": selected["comparison"],
    }


def _configured_multiview_methods(config: Mapping[str, Any]) -> tuple[str, ...]:
    aliases = {
        "quality_single": "V0",
        "mean_score": "V1",
        "max_score": "V2",
        "singleton_energy": "V3",
        "merged_energy": "V4",
        "union": "V5",
    }
    raw = config.get("multiview", {}).get("methods", list(aliases))
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)):
        raise BaselineInputError("multiview.methods must be a sequence.")
    methods: list[str] = ["V0"]
    for value in raw:
        key = str(value).strip()
        method = aliases.get(key, key.upper())
        if method not in {"V0", "V1", "V2", "V3", "V4", "V5"}:
            raise BaselineInputError(f"Unsupported configured multiview method {value!r}.")
        if method not in methods:
            methods.append(method)
    if bool(config.get("multiview", {}).get("oracle_best_view_diagnostic", False)):
        methods.append("O1")
    return tuple(methods)


def _configured_view_budgets(config: Mapping[str, Any]) -> tuple[int | None, ...]:
    raw = config.get("multiview", {}).get("view_counts", [1, 2, 4, "all"])
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)):
        raise BaselineInputError("multiview.view_counts must be a sequence.")
    result: list[int | None] = []
    for value in raw:
        if isinstance(value, str) and value.strip().lower() == "all":
            budget: int | None = None
        elif isinstance(value, int) and not isinstance(value, bool) and value > 0:
            budget = value
        else:
            raise BaselineInputError(f"Invalid multiview view budget {value!r}.")
        if budget not in result:
            result.append(budget)
    if not result:
        raise BaselineInputError("multiview.view_counts must not be empty.")
    return tuple(result)


def _multiview_selection_spec(config: Mapping[str, Any]) -> dict[str, Any]:
    section = config.get("multiview", {})
    if not isinstance(section, Mapping):
        raise BaselineInputError("multiview configuration must be a mapping.")
    selection = section.get("selection", {})
    if not isinstance(selection, Mapping):
        raise BaselineInputError("multiview.selection must be a mapping.")
    methods_raw = selection.get("deployable_methods", ["V1", "V2"])
    if not isinstance(methods_raw, Sequence) or isinstance(methods_raw, (str, bytes)):
        raise BaselineInputError("multiview.selection.deployable_methods must be a sequence.")
    methods = [str(value).strip().upper() for value in methods_raw]
    if not methods or any(value not in {"V1", "V2"} for value in methods):
        raise BaselineInputError("Only deployable V1/V2 methods may enter frozen multiview selection.")
    if len(set(methods)) != len(methods):
        raise BaselineInputError("multiview.selection.deployable_methods contains duplicates.")
    candidate_cap = selection.get("candidate_cap", PRIMARY_CANDIDATE_CAP)
    minimum = selection.get("min_common_eligible", 100)
    if not isinstance(candidate_cap, int) or isinstance(candidate_cap, bool) or candidate_cap <= 0:
        raise BaselineInputError("multiview.selection.candidate_cap must be a positive integer.")
    if not isinstance(minimum, int) or isinstance(minimum, bool) or minimum <= 0:
        raise BaselineInputError("multiview.selection.min_common_eligible must be a positive integer.")
    budget = str(selection.get("view_budget", "all")).strip().lower()
    if budget != "all":
        raise BaselineInputError("The frozen confirmation selection domain requires view_budget: all.")
    regime = str(selection.get("regime", "R2")).strip().upper()
    if regime != "R2":
        raise BaselineInputError("The frozen confirmation selection domain requires regime: R2.")
    return {
        "regime": regime,
        "candidate_cap": candidate_cap,
        "view_budget": budget,
        "deployable_methods": methods,
        "min_common_eligible": minimum,
        "tie_break": "larger development paired MRR@25 delta, then configured method order",
    }


def _selection_manifest_path(root: Path) -> Path:
    return root / "manifests" / "multiview_selection.json"


def _manifest_artifact_path(root: Path, value: object, label: str) -> Path:
    if not isinstance(value, str) or not value:
        raise BaselineInputError(f"Multiview selection has no valid {label} path.")
    candidate = (root / value).resolve()
    resolved_root = root.resolve()
    if candidate != resolved_root and resolved_root not in candidate.parents:
        raise BaselineInputError(f"Multiview selection {label} path escapes the project root.")
    return candidate


def _freeze_multiview_selection(
    root: Path,
    config: Mapping[str, Any],
    config_path: Path,
    run: Any,
    comparison_rows: Sequence[Mapping[str, Any]],
    calibrations: Mapping[tuple[str, int], _ScoreCalibration],
    filter_info: Mapping[str, Any],
) -> Path:
    """Freeze exactly one development-selected, deployable confirmation comparison."""

    path = _selection_manifest_path(root)
    if path.exists():
        raise BaselineInputError(
            f"Frozen multiview selection already exists: {path}; do not overwrite development selection."
        )
    domain = _multiview_selection_spec(config)
    candidates = [
        row
        for row in comparison_rows
        if row.get("regime") == domain["regime"]
        and int(row.get("candidate_cap", -1)) == domain["candidate_cap"]
        and row.get("view_budget") == domain["view_budget"]
        and row.get("comparison") in {f"{method}-V0" for method in domain["deployable_methods"]}
        and row.get("status") == "paired_bootstrap_complete"
        and int(row.get("n_common_eligible", 0)) >= domain["min_common_eligible"]
        and bool(row.get("candidate_universe_fixed"))
    ]
    if not candidates:
        raise BaselineInputError(
            "No development multiview comparison satisfies the prespecified deployable selection domain."
        )
    method_order = {method: index for index, method in enumerate(domain["deployable_methods"])}
    selected = sorted(
        candidates,
        key=lambda row: (
            -float(row["mrr_delta"]),
            method_order[str(row["comparison"]).split("-", 1)[0]],
        ),
    )[0]
    calibration = calibrations.get((domain["regime"], domain["candidate_cap"]))
    if calibration is None:
        raise BaselineInputError("Selected multiview domain has no matching frozen development calibration.")
    payload = {
        "version": MULTIVIEW_SELECTION_VERSION,
        "status": "frozen_development_selection_not_confirmation_evidence",
        "created_utc": utc_now(),
        "development_run_id": run.run_id,
        "config_sha256": sha256_file(config_path),
        "audit_manifest_sha256": sha256_file(root / "manifests" / "audit_manifest.json"),
        "split_manifest_sha256": sha256_file(root / "manifests" / "splits_manifest.json"),
        "selection_domain": domain,
        "view_filter_version": filter_info["version"],
        "development_view_filter_manifest": safe_relpath(Path(filter_info["manifest_path"]), root),
        "development_view_filter_manifest_sha256": filter_info["manifest_sha256"],
        "development_view_filter_records": safe_relpath(Path(filter_info["records_path"]), root),
        "development_view_filter_records_sha256": filter_info["records_sha256"],
        "calibration_manifest": safe_relpath(calibration.manifest_path, root),
        "calibration_manifest_sha256": sha256_file(calibration.manifest_path),
        "calibration_context_sha256": sha256_text(canonical_json(calibration.context)),
        "selected": {
            "baseline": "V0",
            "method": str(selected["comparison"]).split("-", 1)[0],
            "comparison": selected["comparison"],
            "regime": selected["regime"],
            "candidate_cap": int(selected["candidate_cap"]),
            "view_budget": selected["view_budget"],
            "n_common_eligible": int(selected["n_common_eligible"]),
            "mrr_delta": float(selected["mrr_delta"]),
            "ci95_low": float(selected["ci95_low"]),
            "ci95_high": float(selected["ci95_high"]),
        },
        "selection_rule": "Development-only outcome selection within the prespecified V1/V2 R2/cap-200/all-view domain; confirmation may evaluate only this selected pair.",
    }
    atomic_json(path, payload)
    return path


def _load_frozen_multiview_selection(
    root: Path, config: Mapping[str, Any], config_path: Path
) -> dict[str, Any]:
    path = _selection_manifest_path(root)
    payload = read_json(path)
    if not isinstance(payload, dict):
        raise BaselineInputError(
            "Confirmation requires an immutable development multiview selection manifest."
        )
    if payload.get("version") != MULTIVIEW_SELECTION_VERSION:
        raise BaselineInputError("Frozen multiview selection version is incompatible with this code.")
    if payload.get("selection_domain") != _multiview_selection_spec(config):
        raise BaselineInputError("Frozen multiview selection domain does not match the current configuration.")
    if payload.get("config_sha256") != sha256_file(config_path):
        raise BaselineInputError("Frozen multiview selection configuration hash does not match.")
    for name in ("audit", "split"):
        expected = payload.get(f"{name}_manifest_sha256")
        actual = sha256_file(root / "manifests" / f"{name}_manifest.json") if name == "audit" else sha256_file(root / "manifests" / "splits_manifest.json")
        if not isinstance(expected, str) or expected != actual:
            raise BaselineInputError(f"Frozen multiview selection {name} manifest hash does not match.")
    if payload.get("view_filter_version") != VIEW_FILTER_VERSION:
        raise BaselineInputError("Frozen multiview selection view-filter version is incompatible.")
    filter_path = _manifest_artifact_path(root, payload.get("development_view_filter_records"), "filter records")
    filter_hash = payload.get("development_view_filter_records_sha256")
    if not filter_path.is_file() or not isinstance(filter_hash, str) or sha256_file(filter_path) != filter_hash:
        raise BaselineInputError("Frozen multiview selection development filter artifact hash does not match.")
    calibration_path = _manifest_artifact_path(root, payload.get("calibration_manifest"), "calibration manifest")
    calibration_hash = payload.get("calibration_manifest_sha256")
    if not calibration_path.is_file() or not isinstance(calibration_hash, str) or sha256_file(calibration_path) != calibration_hash:
        raise BaselineInputError("Frozen multiview selection calibration manifest hash does not match.")
    selected = payload.get("selected")
    if not isinstance(selected, dict):
        raise BaselineInputError("Frozen multiview selection has no selected comparison.")
    domain = payload["selection_domain"]
    if (
        selected.get("baseline") != "V0"
        or selected.get("method") not in domain["deployable_methods"]
        or selected.get("comparison") != f"{selected.get('method')}-V0"
        or selected.get("regime") != domain["regime"]
        or selected.get("candidate_cap") != domain["candidate_cap"]
        or selected.get("view_budget") != domain["view_budget"]
    ):
        raise BaselineInputError("Frozen multiview selected comparison is outside its declared domain.")
    return payload


def run_multiview(
    *,
    root: Path,
    config: dict[str, Any],
    config_path: Path,
    run: Any,
    cohort: str,
    regime: str,
) -> dict[str, Any]:
    """Compare ion-compatible fixed-universe B2 fusion and freeze one development choice."""

    if cohort not in {"development", "confirmation"}:
        raise BaselineInputError("Multiview is defined only for development selection and confirmation.")
    audit, splits = _stage_inputs(root)
    raw_queries = _load_queries(root, splits, cohort)
    queries, filter_records, metadata_sha256 = _filter_ion_compatible_multiview_queries(
        root, audit, raw_queries, cohort
    )
    _assert_r1_filter_is_within_frozen_exclusions(root, splits, queries)
    filter_info = _write_view_filter_artifacts(
        root, run, cohort, filter_records, metadata_sha256
    )
    index, cache_artifacts, cache_status = load_or_build_sparse_index(root, audit)
    catalog = _load_candidate_catalog(root, audit)
    r2_exclusions = _read_r2_exclusions(root, splits)
    r2_mask = _r2_reference_mask(index, r2_exclusions)
    requested_regimes = _requested_regimes(regime)
    _assert_r2_exclusions(index, r2_exclusions, queries, requested_regimes)
    configured_methods = _configured_multiview_methods(config)
    configured_budgets = _configured_view_budgets(config)
    selection: dict[str, Any] | None = None
    if cohort == "confirmation":
        selection = _load_frozen_multiview_selection(root, config, config_path)
        selected = selection["selected"]
        if requested_regimes != (selected["regime"],):
            raise BaselineInputError(
                "Confirmation must request exactly the frozen multiview selection regime."
            )
        caps = (int(selected["candidate_cap"]),)
        view_budgets = (None,)
        methods = ("V0", str(selected["method"]))
        development_filter_sha256 = str(selection["development_view_filter_records_sha256"])
    else:
        caps = _candidate_caps(cohort)
        view_budgets = configured_budgets
        methods = configured_methods
        development_filter_sha256 = str(filter_info["records_sha256"])
        domain = _multiview_selection_spec(config)
        if domain["regime"] not in requested_regimes:
            raise BaselineInputError(
                "Development multiview must include the prespecified selection regime before confirmation."
            )
        if domain["candidate_cap"] not in caps or None not in view_budgets:
            raise BaselineInputError(
                "Development multiview configuration does not include the prespecified cap/all-view selection domain."
            )
        if any(method not in methods for method in domain["deployable_methods"]):
            raise BaselineInputError(
                "Development multiview configuration omits a prespecified deployable selection method."
            )
    fingerprints = _FingerprintCache()
    n_resamples = int(config.get("evaluation", {}).get("bootstrap_resamples", 2_000))
    seed = int(config.get("seed", 20_260_916))
    table_rows: list[dict[str, Any]] = []
    comparison_rows: list[dict[str, Any]] = []
    b2_artifact_rows: list[dict[str, Any]] = []
    calibration_artifacts: list[Path] = []
    calibration_statuses: list[str] = []
    calibrations: dict[tuple[str, int], _ScoreCalibration] = {}
    filter_columns = _view_filter_columns(root, filter_info)
    selection_columns = _frozen_selection_columns(root, selection)
    filter_record_by_identity = {str(row["identity"]): row for row in filter_records}

    for selected_regime in requested_regimes:
        for cap in caps:
            cached_views: dict[str, tuple[CandidateSelection, tuple[_ViewScore, ...]]] = {}
            for query in queries:
                selection_for_query, _ = _candidate_selection_for_query(
                    catalog, index, query, selected_regime, cap
                )
                positions = _query_positions(index, query)
                allowed_mask = _reference_mask(index, query, positions, selected_regime, r2_mask)
                view_scores: list[_ViewScore] = []
                for view, position in zip(query.views, positions, strict=True):
                    if position is None:
                        scores, postings = {}, 0
                    else:
                        scores, postings = nearest_neighbor_fingerprint_scores(
                            index,
                            position,
                            allowed_mask,
                            selection_for_query,
                            catalog,
                            fingerprints,
                        )
                    view_scores.append(
                        _ViewScore(
                            view=view,
                            position=position,
                            scores=scores,
                            postings_screened=postings,
                        )
                    )
                cached_views[query.identity] = (selection_for_query, tuple(view_scores))
                filter_record = filter_record_by_identity[query.identity]
                b2_artifact_rows.append(
                    {
                        "producing_run_id": run.run_id,
                        "query_id": query.identity,
                        "query_source": query.query_source,
                        "cohort": cohort,
                        "regime": selected_regime,
                        "candidate_cap": cap,
                        "method": "nearest_neighbor_fingerprint_propagation_fallback",
                        "source_blind_scoring": True,
                        "ion_filter_status": filter_record["status"],
                        "ion_filter_anchor_row_index": filter_record["anchor_row_index"],
                        "ion_filter_anchor_polarity": filter_record["anchor_polarity"],
                        "ion_filter_anchor_adduct": filter_record["anchor_adduct"],
                        "views": [
                            {
                                "row_index": result.view.row_index,
                                "view_rank": result.view.view_rank,
                                "polarity": result.view.polarity,
                                "adduct": result.view.adduct,
                                "content_hash": result.view.content_hash,
                                "is_merged_energy": result.view.is_merged_energy,
                                "energy_class": result.view.energy_class,
                                "spectrum_supported": result.position is not None,
                                "postings_screened": result.postings_screened,
                                "candidate_scores_top25": [
                                    {"identity": identity, "score": score}
                                    for identity, score in sorted(
                                        result.scores.items(), key=lambda item: (-item[1], item[0])
                                    )[:25]
                                ],
                            }
                            for result in view_scores
                        ],
                    }
                )

            calibration, calibration_status = _resolve_score_calibration(
                root,
                cohort=cohort,
                regime=selected_regime,
                cap=cap,
                scores_by_view=(
                    result.scores
                    for _, view_results in cached_views.values()
                    for result in view_results
                ),
                development_view_filter_sha256=development_filter_sha256,
            )
            calibrations[(selected_regime, cap)] = calibration
            calibration_artifacts.extend((calibration.manifest_path, calibration.knots_path))
            calibration_statuses.append(calibration_status)
            raw_view_columns = _calibration_columns(
                root, calibration, evaluation_status=calibration_status, method="V0"
            )
            for artifact_row in b2_artifact_rows[-len(queries):]:
                artifact_row.update(raw_view_columns)
                artifact_row.update(filter_columns)
                artifact_row["raw_view_scores"] = True

            for budget in view_budgets:
                view_budget = _view_budget_label(budget)
                method_scores: dict[str, list[QueryScore]] = {method: [] for method in methods}
                reciprocal_ranks: dict[str, dict[str, float]] = {
                    method: {} for method in methods
                }
                eligibility: dict[str, dict[str, bool]] = {method: {} for method in methods}
                fallbacks: dict[str, dict[str, bool]] = {method: {} for method in methods}
                selections: dict[str, CandidateSelection] = {}
                for query in queries:
                    selection_for_query, all_views = cached_views[query.identity]
                    selections[query.identity] = selection_for_query
                    considered = all_views if budget is None else all_views[:budget]
                    primary = all_views[0] if all_views else None
                    v0_map = primary.scores if primary is not None and primary.position is not None else {}
                    available = [result for result in considered if result.position is not None]
                    singleton = [
                        result for result in available if result.view.energy_class == "singleton"
                    ]
                    merged = [
                        result for result in available if result.view.energy_class == "merged"
                    ]
                    calibrated_by_result = {
                        id(result): calibration.transform(result.scores) for result in available
                    }
                    if any(
                        set(scores).difference(selection_for_query.shortlist_ids)
                        for scores in calibrated_by_result.values()
                    ):
                        raise BaselineInputError(
                            "Score calibration altered the fixed candidate universe."
                        )
                    calibrated_all = list(calibrated_by_result.values())
                    calibrated_singleton = [
                        calibrated_by_result[id(result)] for result in singleton
                    ]
                    calibrated_merged = [calibrated_by_result[id(result)] for result in merged]
                    calibrated_energy_union = [
                        calibrated_by_result[id(result)] for result in (*singleton, *merged)
                    ]
                    method_maps: dict[str, Mapping[str, float]] = {"V0": v0_map}
                    method_eligible = {
                        "V0": primary is not None and primary.position is not None,
                        "V1": len(available) >= 2,
                        "V2": len(available) >= 2,
                        "V3": bool(singleton),
                        "V4": bool(merged),
                        "V5": bool(singleton) and bool(merged),
                    }
                    method_maps["V1"] = (
                        _fuse_candidate_scores(calibrated_all, mode="mean")
                        if method_eligible["V1"]
                        else v0_map
                    )
                    method_maps["V2"] = (
                        _fuse_candidate_scores(calibrated_all, mode="max")
                        if method_eligible["V2"]
                        else v0_map
                    )
                    method_maps["V3"] = (
                        _fuse_candidate_scores(calibrated_singleton, mode="mean")
                        if method_eligible["V3"]
                        else v0_map
                    )
                    method_maps["V4"] = (
                        _fuse_candidate_scores(calibrated_merged, mode="mean")
                        if method_eligible["V4"]
                        else v0_map
                    )
                    method_maps["V5"] = (
                        _fuse_candidate_scores(calibrated_energy_union, mode="mean")
                        if method_eligible["V5"]
                        else v0_map
                    )
                    for method in methods:
                        if method == "O1":
                            continue
                        score = _score_from_candidate_scores(query, method_maps[method])
                        method_scores[method].append(score)
                        reciprocal_ranks[method][query.identity] = score.reciprocal_rank
                        eligibility[method][query.identity] = method_eligible[method]
                        fallbacks[method][query.identity] = (
                            method != "V0" and not method_eligible[method]
                        )
                    if "O1" in methods:
                        view_query_scores = [
                            _score_from_candidate_scores(query, result.scores) for result in available
                        ]
                        oracle = (
                            max(
                                view_query_scores,
                                key=lambda score: (
                                    score.reciprocal_rank,
                                    -score.answer_rank if score.answer_rank else 0,
                                ),
                            )
                            if view_query_scores
                            else method_scores["V0"][-1]
                        )
                        method_scores["O1"].append(oracle)
                        reciprocal_ranks["O1"][query.identity] = oracle.reciprocal_rank
                        eligibility["O1"][query.identity] = len(available) >= 2
                        fallbacks["O1"][query.identity] = len(available) < 2

                calibration_note = (
                    "Development exploratory/self-fit: this label-free empirical-CDF scale was fit "
                    "on compatible development raw B2 scores and is not confirmation evidence."
                    if cohort == "development"
                    else "Confirmation uses the matching frozen label-free empirical-CDF scale fit on compatible development scores only."
                )
                ion_note = (
                    "Fusion considers only exact audited polarity/adduct matches to frozen view_rank=0; "
                    "unsupported or cross-ion rows fall back to V0. "
                )
                notes = {
                    "V0": f"Fixed quality-selected primary view; raw B2 ranking unchanged. {ion_note}{calibration_note}",
                    "V1": f"Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. {ion_note}{calibration_note}",
                    "V2": f"Maximum of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. {ion_note}{calibration_note}",
                    "V3": f"Compatible singleton-energy rows with calibrated mean fusion; V0 fallback when absent. {ion_note}{calibration_note}",
                    "V4": f"Compatible merged-energy rows with calibrated mean fusion; V0 fallback when absent. {ion_note}{calibration_note}",
                    "V5": f"Compatible singleton/merged union with calibrated mean fusion; V0 fallback unless both are present. {ion_note}{calibration_note}",
                    "O1": f"Oracle best individual compatible-view reciprocal rank after seeing the answer; diagnostic only, never deployable. {ion_note}{calibration_note}",
                }
                for method, scores in method_scores.items():
                    row = _multiview_row(
                        run_id=run.run_id,
                        cohort=cohort,
                        regime=selected_regime,
                        cap=cap,
                        view_budget=view_budget,
                        method=method,
                        scores=scores,
                        selections=selections,
                        eligible=eligibility[method],
                        fallbacks=fallbacks[method],
                        notes=notes[method],
                    )
                    row.update(
                        _calibration_columns(
                            root,
                            calibration,
                            evaluation_status=calibration_status,
                            method=method,
                        )
                    )
                    row.update(filter_columns)
                    row.update(selection_columns)
                    table_rows.append(row)
                for method in (value for value in methods if value != "V0"):
                    row = _paired_multiview_row(
                        run_id=run.run_id,
                        cohort=cohort,
                        regime=selected_regime,
                        cap=cap,
                        view_budget=view_budget,
                        method=method,
                        v0_scores=reciprocal_ranks["V0"],
                        method_scores=reciprocal_ranks[method],
                        eligible=eligibility[method],
                        n_resamples=n_resamples,
                        seed=seed,
                    )
                    row.update(
                        _calibration_columns(
                            root,
                            calibration,
                            evaluation_status=calibration_status,
                            method=method,
                        )
                    )
                    row.update(filter_columns)
                    row.update(selection_columns)
                    row["candidate_universe_fixed"] = True
                    row["source_blind_scoring"] = True
                    comparison_rows.append(row)

    multiview_path = root / "tables" / "multiview.csv"
    comparison_path = root / "tables" / "paired_comparisons.csv"
    b2_path = run.directory / f"b2_multiview_scores-{cohort}-{regime}.jsonl"
    _append_csv(
        multiview_path,
        table_rows,
        ["producing_run_id", "cohort", "regime", "candidate_cap", "view_budget", "baseline_id"],
    )
    _append_csv(
        comparison_path,
        comparison_rows,
        ["producing_run_id", "cohort", "regime", "candidate_cap", "view_budget", "comparison"],
    )
    _write_jsonl(b2_path, b2_artifact_rows)
    selection_path: Path | None = None
    if cohort == "development":
        selection_path = _freeze_multiview_selection(
            root,
            config,
            config_path,
            run,
            comparison_rows,
            calibrations,
            filter_info,
        )
    index_manifest = next((path for path in cache_artifacts if "manifest" in path.name), None)
    artifact_paths = [
        path
        for path in (
            multiview_path,
            comparison_path,
            b2_path,
            Path(filter_info["records_path"]),
            Path(filter_info["manifest_path"]),
            selection_path,
            index_manifest,
            *calibration_artifacts,
        )
        if path is not None
    ]
    return {
        "artifacts": [str(path) for path in dict.fromkeys(artifact_paths)],
        "metrics_path": str(multiview_path),
        "n_identities_attempted": len(queries),
        "n_identities_scored": len(queries),
        "summary": {
            "cohort": cohort,
            "regimes": list(requested_regimes),
            "candidate_caps": list(caps),
            "queries": len(queries),
            "sparse_index_cache": cache_status,
            "candidate_catalog": catalog.provenance,
            "methods": list(methods),
            "view_budgets": [_view_budget_label(value) for value in view_budgets],
            "bootstrap_resamples": n_resamples,
            "view_filter": {
                **{
                    key: value
                    for key, value in filter_info.items()
                    if key not in {"records_path", "manifest_path"}
                },
                "records": safe_relpath(Path(filter_info["records_path"]), root),
                "manifest": safe_relpath(Path(filter_info["manifest_path"]), root),
            },
            "frozen_selection": (
                safe_relpath(selection_path, root)
                if selection_path is not None
                else safe_relpath(_selection_manifest_path(root), root)
                if selection is not None
                else None
            ),
            "score_calibration": {
                "kind": SCORE_CALIBRATION_KIND,
                "fit_cohort": "development",
                "evaluation_statuses": sorted(set(calibration_statuses)),
                "artifacts": [
                    safe_relpath(path, root) for path in dict.fromkeys(calibration_artifacts)
                ],
            },
            "cpu_workers_used": 1,
        },
    }
