"""Immutable full-release audit and split construction for Experiment 001.

This module intentionally computes the score identity from the documented
RDKit rule.  The release's auxiliary ``inchikey14`` column is audited rather
than used as a shortcut: a sampled/full alignment can demonstrate whether it
is interchangeable with the scorer rule, but it cannot silently redefine it.
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import heapq
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from . import data as data_layer
from .adducts import neutral_mass_from_precursor_mz
from .normalization import (
    NormalizationError,
    is_scored_identity,
    normalize_smiles,
    normalizer_status,
    require_official_rdkit_version,
)
from .util import atomic_json, config_hash, read_json, safe_relpath, sha256_file, sha256_text, utc_now


AUDIT_ALGORITHM_VERSION = "official-identity-source-snapshot-v2"
AUDIT_VALIDATION_ALGORITHM_VERSION = "audit-artifact-integrity-and-identity-alignment-v1"
SPLIT_ALGORITHM_VERSION = "usable-content-dedup-energy-diverse-v2"
MISSING_SOURCE = "__missing_source__"
NORMALIZATION_MAP_COMPATIBILITY_VERSION = "raw-smiles-to-official-identity-v1"
REQUIRED_AUDIT_ARTIFACTS = (
    "structure_identity_map",
    "row_metadata",
    "identity_index",
    "p0_source_snapshot",
    "label_quarantine",
)


class AuditIntegrityError(RuntimeError):
    """The release or scored-identity environment is not safe to evaluate."""


def _path(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def _audit_key(data_hash: str, config_path: Path) -> str:
    return sha256_text(
        "|".join((AUDIT_ALGORITHM_VERSION, data_hash, config_hash(config_path), str(normalizer_status())))
    )[:16]


def _split_key(audit: dict[str, Any], config_path: Path) -> str:
    return sha256_text(
        "|".join(
            (
                SPLIT_ALGORITHM_VERSION,
                str(audit["training_sha256"]),
                str(audit["audit_key"]),
                config_hash(config_path),
            )
        )
    )[:16]


def _normalise_unique_smiles_worker(raw_smiles: str) -> dict[str, Any]:
    """Pickle-safe worker; version verification occurs before workers launch."""
    try:
        normalized = normalize_smiles(raw_smiles, require_official_version=False)
    except NormalizationError as exc:
        return {"normalized_smiles": raw_smiles, "normalization_error": str(exc)}
    return {
        "normalized_smiles": raw_smiles,
        "identity": normalized.inchikey14,
        "canonical_tautomer_smiles": normalized.canonical_tautomer_smiles,
        "normalization_error": None,
    }


def _collect_unique_smiles(parquet: Any, field: str, batch_rows: int) -> list[str]:
    unique: set[str] = set()
    for batch in parquet.iter_batches(batch_size=batch_rows, columns=[field]):
        for value in batch.column(0).to_pylist():
            text = data_layer._text(value)
            if text is not None:
                unique.add(text)
    return sorted(unique)


def _normalise_structure_map(unique_smiles: list[str], workers: int) -> dict[str, dict[str, Any]]:
    """Normalize each distinct raw structure once, with bounded process parallelism."""
    if workers <= 1:
        results: Iterable[dict[str, Any]] = map(_normalise_unique_smiles_worker, unique_smiles)
        return {row["normalized_smiles"]: row for row in results}
    chunk = max(16, min(1024, len(unique_smiles) // max(1, workers * 128)))
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as executor:
        results = executor.map(_normalise_unique_smiles_worker, unique_smiles, chunksize=chunk)
        return {row["normalized_smiles"]: row for row in results}


def _verify_normalizer_readiness() -> dict[str, object]:
    """Fail before a release scan if the official InChI path is unavailable.

    Individual malformed release structures are still returned by workers as
    quarantine records. A known-good sentinel distinguishes those rows from a
    broken normalizer or missing InChI backend, which must never be converted
    into an all-row quarantine result.
    """
    require_official_rdkit_version()
    try:
        sentinel = normalize_smiles("CCO", require_official_version=True)
    except NormalizationError as exc:
        raise AuditIntegrityError(
            "Official normalizer/InChI backend failed the known-good CCO sentinel; "
            "refusing to treat a systemic normalization failure as row quarantine."
        ) from exc
    if not is_scored_identity(sentinel.inchikey14) or not sentinel.canonical_tautomer_smiles:
        raise AuditIntegrityError(
            "Official normalizer returned an invalid identity for the known-good CCO sentinel."
        )
    return {
        "status": "known_good_inchi_sentinel_passed",
        "sentinel_identity_format_valid": True,
    }


def _normalization_error_category(error: object) -> str:
    """Return a stable, non-row-specific category for a quarantined structure."""
    message = str(error).lower()
    if "could not parse smiles" in message or "smiles must" in message:
        return "malformed_structure"
    if "could not canonicalize tautomer" in message:
        return "tautomer_canonicalization_failure"
    if "could not generate an inchikey" in message:
        return "inchi_generation_failure"
    return "other_normalization_failure"


def _normalization_map_summary(structure_map: dict[str, dict[str, Any]]) -> dict[str, object]:
    """Summarize map health without retaining per-row exception text in manifests."""
    error_categories: Counter[str] = Counter()
    successful = 0
    for row in structure_map.values():
        error = row.get("normalization_error")
        if error is not None:
            error_categories[_normalization_error_category(error)] += 1
            continue
        if is_scored_identity(row.get("identity")) and isinstance(row.get("canonical_tautomer_smiles"), str):
            if str(row["canonical_tautomer_smiles"]).strip():
                successful += 1
                continue
        error_categories["invalid_normalizer_output"] += 1
    return {
        "compatibility_version": NORMALIZATION_MAP_COMPATIBILITY_VERSION,
        "unique_input_structure_strings": len(structure_map),
        "scored_identity_structure_strings": successful,
        "quarantined_structure_strings": sum(error_categories.values()),
        "error_categories": dict(sorted(error_categories.items())),
    }


def _require_usable_normalization_map(summary: dict[str, object]) -> None:
    """Reject an empty or systematically unusable normalization result."""
    unique = int(summary["unique_input_structure_strings"])
    successful = int(summary["scored_identity_structure_strings"])
    if unique <= 0:
        raise AuditIntegrityError(
            "Release contains no non-empty structure strings; no scored labels can be constructed."
        )
    if successful <= 0:
        raise AuditIntegrityError(
            "No release structure produced a scored identity after official normalization; "
            f"error categories: {summary['error_categories']}."
        )


def _load_normalization_map(path: Path) -> dict[str, dict[str, Any]]:
    """Read a completed map checkpoint and reject malformed checkpoint content."""
    import pyarrow.parquet as pq

    required = {
        "normalized_smiles",
        "identity",
        "canonical_tautomer_smiles",
        "normalization_error",
    }
    table = pq.read_table(path)
    missing = required.difference(table.column_names)
    if missing:
        raise AuditIntegrityError(
            f"Normalization-map checkpoint is missing required fields {sorted(missing)}: {path}"
        )
    result: dict[str, dict[str, Any]] = {}
    for row in table.select(sorted(required)).to_pylist():
        raw_smiles = row["normalized_smiles"]
        if not isinstance(raw_smiles, str) or not raw_smiles:
            raise AuditIntegrityError(f"Normalization-map checkpoint has an invalid raw structure key: {path}")
        if raw_smiles in result:
            raise AuditIntegrityError(f"Normalization-map checkpoint has duplicate raw structure keys: {path}")
        error = row["normalization_error"]
        if error is None:
            if not is_scored_identity(row["identity"]):
                raise AuditIntegrityError(f"Normalization-map checkpoint has an invalid scored identity: {path}")
            canonical = row["canonical_tautomer_smiles"]
            if not isinstance(canonical, str) or not canonical.strip():
                raise AuditIntegrityError(f"Normalization-map checkpoint has an invalid canonical tautomer: {path}")
        elif not isinstance(error, str) or not error.strip():
            raise AuditIntegrityError(f"Normalization-map checkpoint has an invalid error record: {path}")
        result[raw_smiles] = row
    return result


def _identity_alignment_compatibility(
    source_alignment: dict[str, Counter[str]], *, valid_labeled_rows: int
) -> dict[str, object]:
    """State whether the auxiliary release identity agrees with the scorer identity."""
    provided = sum(counts["provided"] for counts in source_alignment.values())
    valid_format = sum(counts["valid_format"] for counts in source_alignment.values())
    matches = sum(counts["match"] for counts in source_alignment.values())
    mismatches = sum(counts["mismatch"] for counts in source_alignment.values())
    missing_or_invalid = sum(counts["missing_or_invalid"] for counts in source_alignment.values())
    if valid_format == 0:
        status = "unassessable_no_valid_auxiliary_identity"
    elif mismatches:
        status = "incompatible_auxiliary_identity_mismatch"
    else:
        status = "compatible_all_valid_auxiliary_identities_match"
    return {
        "status": status,
        "population": "validly normalized labeled rows only; malformed structures are quarantined",
        "valid_labeled_rows": valid_labeled_rows,
        "provided_identity_rows": provided,
        "provided_identity_valid_format_rows": valid_format,
        "official_identity_matches": matches,
        "official_identity_mismatches": mismatches,
        "missing_or_invalid_provided_identity_rows": missing_or_invalid,
        "agreement_fraction_among_valid_provided": matches / valid_format if valid_format else None,
        "interpretation": (
            "Auxiliary release identities agree with the computed official identity for every valid provided value."
            if status == "compatible_all_valid_auxiliary_identities_match"
            else "Auxiliary release identities are audit-only and never redefine the documented scorer identity."
        ),
    }


def _parquet_write(path: Path, rows: list[dict[str, Any]], schema: Any) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    table = pa.Table.from_pylist(rows, schema=schema)
    pq.write_table(table, path, compression="zstd")


def _alignment_offer(
    heaps: dict[str, list[tuple[int, int, str | None, str, str]]],
    *,
    source: str,
    row_index: int,
    provided: str | None,
    computed: str,
    raw_smiles: str,
    seed: int,
    cap: int,
) -> None:
    if cap <= 0:
        return
    rank = int.from_bytes(
        hashlib.sha256(f"{seed}|alignment|{source}|{row_index}".encode("utf-8")).digest()[:8], "big"
    )
    item = (-rank, row_index, provided, computed, raw_smiles)
    heap = heaps[source]
    if len(heap) < cap:
        heapq.heappush(heap, item)
    elif rank < -heap[0][0]:
        heapq.heapreplace(heap, item)


def _energy_class(values: list[float]) -> str:
    if len(values) > 1:
        return "merged"
    if len(values) == 1:
        return "singleton"
    return "missing"


def _peak_bin(count: int) -> str:
    if count <= 0:
        return "0"
    if count <= 10:
        return "1-10"
    if count <= 50:
        return "11-50"
    if count <= 128:
        return "51-128"
    if count <= 256:
        return "129-256"
    return "257+"


def _source_snapshot_rows(source_state: dict[tuple[str, str], dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "identity": value["identity"],
            "source": value["source"],
            "normalized_smiles": value["normalized_smiles"],
            "canonical_tautomer_smiles": value["canonical_tautomer_smiles"],
            "neutral_mass": value["neutral_mass"],
            "formula": value["formula"],
            "source_rows": value["source_rows"],
        }
        for _, value in sorted(source_state.items())
    ]


def _write_audit_tables(
    root: Path,
    *,
    run_id: str,
    audit_key: str,
    source_stats: dict[str, Counter[str]],
    source_identities: dict[str, set[str]],
    source_formulas: dict[str, set[str]],
    source_masses: dict[str, list[float]],
    source_adducts: dict[str, Counter[str]],
    source_instruments: dict[str, Counter[str]],
    source_energy: dict[str, Counter[str]],
    source_alignment: dict[str, Counter[str]],
    peak_flags: Counter[str],
    peak_bins: Counter[str],
    ion_residuals: dict[tuple[str, str], list[float]],
    ion_errors: Counter[str],
    identity_state: dict[str, dict[str, Any]],
    alignment_heaps: dict[str, list[tuple[int, int, str | None, str, str]]],
) -> tuple[list[Path], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Write small aggregate evidence tables outside the large Weka output tree."""
    inventory_rows: list[dict[str, Any]] = []
    for source in sorted(source_stats):
        stats = source_stats[source]
        masses = source_masses[source]
        inventory_rows.append(
            {
                "producing_run_id": run_id,
                "audit_key": audit_key,
                "source": source,
                "rows": stats["rows"],
                "valid_labeled_rows": stats["valid_labeled_rows"],
                "invalid_labeled_rows": stats["invalid_labeled_rows"],
                "usable_rows": stats["usable_rows"],
                "usable_fraction": stats["usable_rows"] / max(1, stats["valid_labeled_rows"]),
                "unique_identities": len(source_identities[source]),
                "unique_formulas": len(source_formulas[source]),
                "spectra_per_identity": stats["valid_labeled_rows"] / max(1, len(source_identities[source])),
                "mass_min": min(masses) if masses else None,
                "mass_median": data_layer._quantile(masses, 0.5),
                "mass_max": max(masses) if masses else None,
                "merged_energy_rows": stats["merged_energy_rows"],
                "singleton_energy_rows": stats["singleton_energy_rows"],
                "missing_energy_rows": stats["missing_energy_rows"],
                "adduct_categories": len(source_adducts[source]),
                "instrument_families": len(source_instruments[source]),
                "pseudo_group_rows": stats["pseudo_group_rows"],
                "provided_identity_matches": source_alignment[source]["match"],
                "provided_identity_mismatches": source_alignment[source]["mismatch"],
            }
        )
    overlap_rows = data_layer._build_overlap_rows(identity_state)
    ion_rows: list[dict[str, Any]] = []
    for (source, adduct), residuals in sorted(ion_residuals.items()):
        absolute = [abs(value) for value in residuals]
        ion_rows.append(
            {
                "producing_run_id": run_id,
                "audit_key": audit_key,
                "source": source,
                "adduct": adduct,
                "n": len(residuals),
                "median_signed_ppm": data_layer._quantile(residuals, 0.5),
                "median_abs_ppm": data_layer._quantile(absolute, 0.5),
                "p95_abs_ppm": data_layer._quantile(absolute, 0.95),
                "p99_abs_ppm": data_layer._quantile(absolute, 0.99),
                "within_10ppm_fraction": sum(value <= 10 for value in absolute) / max(1, len(absolute)),
                "note": "label-derived audit only; never used as a prediction feature",
            }
        )
    adduct_rows = [
        {
            "producing_run_id": run_id,
            "audit_key": audit_key,
            "source": source,
            "adduct": adduct,
            "rows": count,
        }
        for source, values in sorted(source_adducts.items())
        for adduct, count in sorted(values.items())
    ]
    instrument_rows = [
        {
            "producing_run_id": run_id,
            "audit_key": audit_key,
            "source": source,
            "instrument": instrument,
            "rows": count,
        }
        for source, values in sorted(source_instruments.items())
        for instrument, count in sorted(values.items())
    ]
    energy_rows = [
        {
            "producing_run_id": run_id,
            "audit_key": audit_key,
            "source": source,
            "energy_class": energy_class,
            "rows": count,
        }
        for source, values in sorted(source_energy.items())
        for energy_class, count in sorted(values.items())
    ]
    peak_rows = [
        {"producing_run_id": run_id, "audit_key": audit_key, "kind": "flag", "name": flag, "rows": count}
        for flag, count in sorted(peak_flags.items())
    ] + [
        {"producing_run_id": run_id, "audit_key": audit_key, "kind": "peak_count_bin", "name": label, "rows": count}
        for label, count in sorted(peak_bins.items())
    ]
    alignment_rows: list[dict[str, Any]] = []
    alignment_examples: list[dict[str, Any]] = []
    for source in sorted(source_alignment):
        counts = source_alignment[source]
        alignment_rows.append(
            {
                "producing_run_id": run_id,
                "audit_key": audit_key,
                "source": source,
                "provided_identity_rows": counts["provided"],
                "provided_identity_valid_format_rows": counts["valid_format"],
                "official_identity_matches": counts["match"],
                "official_identity_mismatches": counts["mismatch"],
                "missing_or_invalid_provided_identity_rows": counts["missing_or_invalid"],
            }
        )
        for negative_rank, row_index, provided, computed, raw_smiles in sorted(
            alignment_heaps[source], key=lambda item: (-item[0], item[1])
        ):
            alignment_examples.append(
                {
                    "source": source,
                    "row_index": row_index,
                    "provided_identity": provided,
                    "official_computed_identity": computed,
                    "match": provided == computed,
                    "normalized_smiles": raw_smiles,
                }
            )
    table_dir = root / "tables"
    paths = {
        "inventory": table_dir / "data_inventory.csv",
        "overlap": table_dir / "overlap.csv",
        "ion": table_dir / "ion_audit.csv",
        "adduct": table_dir / "adduct_inventory.csv",
        "instrument": table_dir / "instrument_inventory.csv",
        "energy": table_dir / "energy_audit.csv",
        "peak": table_dir / "peak_audit.csv",
        "alignment": table_dir / "identity_alignment.csv",
        "alignment_examples": table_dir / "identity_alignment_examples.csv",
        "ion_errors": table_dir / "ion_parse_errors.csv",
    }
    data_layer._write_csv(paths["inventory"], inventory_rows, list(inventory_rows[0]) if inventory_rows else ["source"])
    data_layer._write_csv(paths["overlap"], overlap_rows, list(overlap_rows[0]) if overlap_rows else ["source_left", "source_right"])
    data_layer._write_csv(paths["ion"], ion_rows, list(ion_rows[0]) if ion_rows else ["source", "adduct", "n"])
    data_layer._write_csv(paths["adduct"], adduct_rows, list(adduct_rows[0]) if adduct_rows else ["source", "adduct", "rows"])
    data_layer._write_csv(paths["instrument"], instrument_rows, list(instrument_rows[0]) if instrument_rows else ["source", "instrument", "rows"])
    data_layer._write_csv(paths["energy"], energy_rows, list(energy_rows[0]) if energy_rows else ["source", "energy_class", "rows"])
    data_layer._write_csv(paths["peak"], peak_rows, ["producing_run_id", "audit_key", "kind", "name", "rows"])
    data_layer._write_csv(paths["alignment"], alignment_rows, list(alignment_rows[0]) if alignment_rows else ["source"])
    data_layer._write_csv(paths["alignment_examples"], alignment_examples, ["source", "row_index", "provided_identity", "official_computed_identity", "match", "normalized_smiles"])
    data_layer._write_csv(
        paths["ion_errors"],
        [{"error": error, "rows": count} for error, count in sorted(ion_errors.items())],
        ["error", "rows"],
    )
    return list(paths.values()), inventory_rows, overlap_rows, ion_rows


def audit_data(
    *,
    root: Path,
    config: dict[str, Any],
    config_path: Path,
    run: Any,
    cohort: str,
    regime: str,
) -> dict[str, Any]:
    """Construct a source-specific, immutable P0 snapshot and row metadata index."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    _verify_normalizer_readiness()
    record = data_layer._train_record(root)
    data_hash = str(record["sha256"])
    path = data_layer.training_path(root)
    parquet = pq.ParquetFile(path)
    columns = data_layer.resolve_columns(parquet.schema_arrow)
    data_layer.validate_train_schema_contract(parquet.schema_arrow, columns)
    audit_key = _audit_key(data_hash, config_path)
    processed = root / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    destination = processed / f"audit-{data_hash[:16]}-{audit_key}"
    if destination.exists():
        raise RuntimeError(
            f"Immutable audit output already exists: {destination}; use a compatible checkpoint or change code/config deliberately."
        )
    work = processed / f".audit-{data_hash[:16]}-{audit_key}-{run.run_id}.inprogress"
    work.mkdir(parents=False)
    batch_rows = int(config["data"]["arrow_batch_rows"])
    workers = int(config["resources"]["max_cpu_workers"])
    structure_schema = pa.schema(
        [
            pa.field("normalized_smiles", pa.string()),
            pa.field("identity", pa.string()),
            pa.field("canonical_tautomer_smiles", pa.string()),
            pa.field("normalization_error", pa.string()),
        ]
    )
    # This immutable map is a coarse, safe checkpoint: an interrupted scan can
    # restart with exactly the same expensive official normalization result.
    # Partial scan directories remain preserved and are never overwritten.
    structure_map_path = processed / f"structure-identity-map-{data_hash[:16]}-{audit_key}.parquet"
    if structure_map_path.is_file():
        structure_map = _load_normalization_map(structure_map_path)
        map_checkpoint_status = "reused_immutable_normalization_map"
    else:
        unique_smiles = _collect_unique_smiles(parquet, columns.smiles, batch_rows)
        structure_map = _normalise_structure_map(unique_smiles, workers)
        map_temporary = processed / f".{structure_map_path.name}.{run.run_id}.inprogress"
        _parquet_write(map_temporary, list(structure_map.values()), structure_schema)
        map_temporary.replace(structure_map_path)
        map_checkpoint_status = "built_immutable_normalization_map"
    unique_structure_count = len(structure_map)
    normalization_map_summary = _normalization_map_summary(structure_map)
    _require_usable_normalization_map(normalization_map_summary)
    atomic_json(
        work / "progress.json",
        {
            "phase": "normalization_map_ready",
            "normalization_map": safe_relpath(structure_map_path, root),
            "normalization_map_status": map_checkpoint_status,
            "rows_completed": 0,
        },
    )

    row_schema = pa.schema(
        [
            pa.field("row_index", pa.uint64()),
            pa.field("row_key", pa.string()),
            pa.field("identity", pa.string()),
            pa.field("source", pa.string()),
            pa.field("adduct", pa.string()),
            pa.field("adduct_original", pa.string()),
            pa.field("precursor_mz", pa.float64()),
            pa.field("polarity", pa.string()),
            pa.field("instrument", pa.string()),
            pa.field("collision_energy_json", pa.string()),
            pa.field("acquisition", pa.string()),
            pa.field("group_key", pa.string()),
            pa.field("grouping_kind", pa.string()),
            pa.field("peak_count", pa.int32()),
            pa.field("quality", pa.float32()),
            pa.field("usable", pa.bool_()),
            pa.field("energy_class", pa.string()),
            pa.field("is_merged_energy", pa.bool_()),
            pa.field("content_hash", pa.string()),
            pa.field("metadata_hash", pa.string()),
        ]
    )
    quarantine_schema = pa.schema(
        [
            pa.field("row_index", pa.uint64()),
            pa.field("row_key", pa.string()),
            pa.field("source", pa.string()),
            pa.field("normalized_smiles", pa.string()),
            pa.field("reason", pa.string()),
        ]
    )
    identity_state: dict[str, dict[str, Any]] = {}
    source_state: dict[tuple[str, str], dict[str, Any]] = {}
    source_stats: dict[str, Counter[str]] = defaultdict(Counter)
    source_identities: dict[str, set[str]] = defaultdict(set)
    source_formulas: dict[str, set[str]] = defaultdict(set)
    source_masses: dict[str, list[float]] = defaultdict(list)
    source_adducts: dict[str, Counter[str]] = defaultdict(Counter)
    source_instruments: dict[str, Counter[str]] = defaultdict(Counter)
    source_energy: dict[str, Counter[str]] = defaultdict(Counter)
    source_alignment: dict[str, Counter[str]] = defaultdict(Counter)
    alignment_heaps: dict[str, list[tuple[int, int, str | None, str, str]]] = defaultdict(list)
    peak_flags: Counter[str] = Counter()
    peak_bins: Counter[str] = Counter()
    content_counts: Counter[str] = Counter()
    metadata_counts: Counter[str] = Counter()
    ion_residuals: dict[tuple[str, str], list[float]] = defaultdict(list)
    ion_errors: Counter[str] = Counter()
    rows_scanned = 0
    valid_rows = 0
    invalid_rows = 0
    sample_cap = int(config["data"].get("normalizer_alignment_per_source", 64))
    columns_to_read = data_layer._row_columns(columns)
    writer = pq.ParquetWriter(work / "row_metadata.parquet", row_schema, compression="zstd")
    quarantine_writer = pq.ParquetWriter(work / "label_quarantine.parquet", quarantine_schema, compression="zstd")
    try:
        for batch in parquet.iter_batches(batch_size=batch_rows, columns=columns_to_read):
            rows: list[dict[str, Any]] = []
            quarantine_rows: list[dict[str, Any]] = []
            for local_index in range(batch.num_rows):
                absolute_index = rows_scanned + local_index
                row_key = f"{data_hash[:16]}:{absolute_index}"
                source = data_layer._normalised_source(data_layer._scalar(batch, columns.source, local_index))
                source_stats[source]["rows"] += 1
                raw_smiles = data_layer._text(data_layer._scalar(batch, columns.smiles, local_index))
                entry = structure_map.get(raw_smiles) if raw_smiles is not None else None
                if entry is None or entry.get("normalization_error"):
                    invalid_rows += 1
                    source_stats[source]["invalid_labeled_rows"] += 1
                    quarantine_rows.append(
                        {
                            "row_index": absolute_index,
                            "row_key": row_key,
                            "source": source,
                            "normalized_smiles": raw_smiles,
                            "reason": "missing_smiles" if raw_smiles is None else str(entry.get("normalization_error")),
                        }
                    )
                    continue
                identity = str(entry["identity"])
                canonical = str(entry["canonical_tautomer_smiles"])
                valid_rows += 1
                source_stats[source]["valid_labeled_rows"] += 1
                formula = data_layer._text(data_layer._scalar(batch, columns.formula, local_index))
                state = identity_state.get(identity)
                if state is None:
                    mass, atoms, bonds, mass_error = data_layer._identity_mass(canonical)
                    state = {
                        "identity": identity,
                        "representative_normalized_smiles": raw_smiles,
                        "canonical_tautomer_smiles": canonical,
                        "formula": formula,
                        "neutral_mass": mass,
                        "atom_count": atoms,
                        "bond_count": bonds,
                        "mass_error": mass_error,
                        "sources": set(),
                        "rows": 0,
                    }
                    identity_state[identity] = state
                elif raw_smiles < state["representative_normalized_smiles"]:
                    state["representative_normalized_smiles"] = raw_smiles
                    state["canonical_tautomer_smiles"] = canonical
                if formula and (state["formula"] is None or formula < state["formula"]):
                    state["formula"] = formula
                if source not in state["sources"]:
                    state["sources"].add(source)
                    source_identities[source].add(identity)
                    if state["neutral_mass"] is not None:
                        source_masses[source].append(float(state["neutral_mass"]))
                state["rows"] += 1
                if formula:
                    source_formulas[source].add(formula)
                source_key = (identity, source)
                source_entry = source_state.get(source_key)
                if source_entry is None:
                    source_entry = {
                        "identity": identity,
                        "source": source,
                        "normalized_smiles": raw_smiles,
                        "canonical_tautomer_smiles": canonical,
                        "neutral_mass": state["neutral_mass"],
                        "formula": formula,
                        "source_rows": 0,
                    }
                    source_state[source_key] = source_entry
                elif raw_smiles < source_entry["normalized_smiles"]:
                    source_entry["normalized_smiles"] = raw_smiles
                    source_entry["canonical_tautomer_smiles"] = canonical
                if formula and (source_entry["formula"] is None or formula < source_entry["formula"]):
                    source_entry["formula"] = formula
                source_entry["source_rows"] += 1

                provided = data_layer._text(data_layer._scalar(batch, columns.provided_identity, local_index))
                if provided is not None:
                    source_alignment[source]["provided"] += 1
                    if is_scored_identity(provided):
                        source_alignment[source]["valid_format"] += 1
                        source_alignment[source]["match" if provided == identity else "mismatch"] += 1
                    else:
                        source_alignment[source]["missing_or_invalid"] += 1
                else:
                    source_alignment[source]["missing_or_invalid"] += 1
                _alignment_offer(
                    alignment_heaps,
                    source=source,
                    row_index=absolute_index,
                    provided=provided,
                    computed=identity,
                    raw_smiles=raw_smiles,
                    seed=int(config["seed"]),
                    cap=sample_cap,
                )

                adduct = data_layer._text(data_layer._scalar(batch, columns.adduct, local_index))
                adduct_original = data_layer._text(data_layer._scalar(batch, columns.adduct_original, local_index))
                precursor_mz = data_layer._as_float(data_layer._scalar(batch, columns.precursor_mz, local_index))
                polarity = data_layer._text(data_layer._scalar(batch, columns.polarity, local_index))
                instrument = data_layer._text(data_layer._scalar(batch, columns.instrument, local_index))
                energy_raw = data_layer._scalar(batch, columns.collision_energy, local_index)
                energy_values = data_layer._energy_values(energy_raw)
                energy_class = _energy_class(energy_values)
                source_energy[source][energy_class] += 1
                source_stats[source][f"{energy_class}_energy_rows"] += 1
                acquisition = data_layer._text(data_layer._scalar(batch, columns.acquisition, local_index))
                grouping_kind = "acquisition" if acquisition else "source_identity_pseudogroup"
                group_key = f"{source}|acquisition:{acquisition}" if acquisition else f"{source}|identity:{identity}"
                if not acquisition:
                    source_stats[source]["pseudo_group_rows"] += 1
                if adduct:
                    source_adducts[source][adduct] += 1
                source_instruments[source][instrument or "__missing__"] += 1
                mzs, intensities = data_layer.extract_peaks(batch, columns, local_index)
                quality, flags = data_layer.peak_quality(mzs, intensities)
                for name, flagged in flags.items():
                    if flagged:
                        peak_flags[name] += 1
                        source_stats[source][f"peak_{name}"] += 1
                peak_count = len(mzs) if mzs is not None else 0
                peak_bins[_peak_bin(peak_count)] += 1
                if mzs and precursor_mz is not None:
                    finite_mzs = [value for value in mzs if math.isfinite(value)]
                    if finite_mzs and max(finite_mzs) > precursor_mz:
                        source_stats[source]["max_fragment_above_precursor_rows"] += 1
                content_hash = data_layer.spectrum_content_hash(
                    mzs,
                    intensities,
                    precursor_mz=precursor_mz,
                    adduct=adduct,
                    polarity=polarity,
                )
                usable = quality > 0.0 and content_hash is not None
                if usable:
                    source_stats[source]["usable_rows"] += 1
                if content_hash:
                    content_counts[content_hash] += 1
                metadata_payload = data_layer._safe_json(
                    {
                        "source": source,
                        "adduct": adduct,
                        "adduct_original": adduct_original,
                        "precursor_mz": precursor_mz,
                        "polarity": polarity,
                        "energy": energy_raw,
                    }
                )
                metadata_hash = hashlib.blake2b((metadata_payload or "").encode("utf-8"), digest_size=16).hexdigest()
                metadata_counts[metadata_hash] += 1
                if precursor_mz is not None and adduct and state["neutral_mass"] is not None:
                    try:
                        inferred = neutral_mass_from_precursor_mz(precursor_mz, adduct)
                        residual = inferred - float(state["neutral_mass"])
                        ion_residuals[(source, adduct)].append(residual / float(state["neutral_mass"]) * 1_000_000)
                    except Exception as exc:  # Unsupported/ad hoc forms are counted, not dropped.
                        ion_errors[f"{type(exc).__name__}:{adduct}"] += 1
                rows.append(
                    {
                        "row_index": absolute_index,
                        "row_key": row_key,
                        "identity": identity,
                        "source": source,
                        "adduct": adduct,
                        "adduct_original": adduct_original,
                        "precursor_mz": precursor_mz,
                        "polarity": polarity,
                        "instrument": instrument,
                        "collision_energy_json": data_layer._safe_json(energy_raw),
                        "acquisition": acquisition,
                        "group_key": group_key,
                        "grouping_kind": grouping_kind,
                        "peak_count": peak_count,
                        "quality": quality,
                        "usable": usable,
                        "energy_class": energy_class,
                        "is_merged_energy": energy_class == "merged",
                        "content_hash": content_hash,
                        "metadata_hash": metadata_hash,
                    }
                )
            if rows:
                writer.write_table(pa.Table.from_pylist(rows, schema=row_schema))
            if quarantine_rows:
                quarantine_writer.write_table(pa.Table.from_pylist(quarantine_rows, schema=quarantine_schema))
            rows_scanned += batch.num_rows
            if rows_scanned % max(batch_rows, batch_rows * 64) == 0:
                atomic_json(
                    work / "progress.json",
                    {
                        "phase": "streaming_metadata",
                        "normalization_map": safe_relpath(structure_map_path, root),
                        "normalization_map_status": map_checkpoint_status,
                        "rows_completed": rows_scanned,
                    },
                )
    finally:
        writer.close()
        quarantine_writer.close()

    usable_rows = sum(stats["usable_rows"] for stats in source_stats.values())
    if valid_rows <= 0 or not identity_state:
        atomic_json(
            work / "progress.json",
            {
                "phase": "integrity_failed_zero_valid_labels",
                "normalization_map": safe_relpath(structure_map_path, root),
                "normalization_map_status": map_checkpoint_status,
                "rows_completed": rows_scanned,
            },
        )
        raise AuditIntegrityError(
            "No valid scored labels were produced from the release; refusing to publish an evaluable audit."
        )
    if usable_rows <= 0:
        atomic_json(
            work / "progress.json",
            {
                "phase": "integrity_failed_zero_usable_labels",
                "normalization_map": safe_relpath(structure_map_path, root),
                "normalization_map_status": map_checkpoint_status,
                "rows_completed": rows_scanned,
            },
        )
        raise AuditIntegrityError(
            "No valid scored label retained a usable spectrum; refusing to publish an evaluable audit."
        )
    atomic_json(
        work / "progress.json",
        {
            "phase": "streaming_metadata_complete",
            "normalization_map": safe_relpath(structure_map_path, root),
            "normalization_map_status": map_checkpoint_status,
            "rows_completed": rows_scanned,
        },
    )
    identity_schema = pa.schema(
        [
            pa.field("identity", pa.string()),
            pa.field("representative_normalized_smiles", pa.string()),
            pa.field("canonical_tautomer_smiles", pa.string()),
            pa.field("formula", pa.string()),
            pa.field("neutral_mass", pa.float64()),
            pa.field("atom_count", pa.int32()),
            pa.field("bond_count", pa.int32()),
            pa.field("mass_error", pa.string()),
            pa.field("sources_json", pa.string()),
            pa.field("source_count", pa.int32()),
            pa.field("rows", pa.int64()),
        ]
    )
    identity_rows = [
        {
            "identity": state["identity"],
            "representative_normalized_smiles": state["representative_normalized_smiles"],
            "canonical_tautomer_smiles": state["canonical_tautomer_smiles"],
            "formula": state["formula"],
            "neutral_mass": state["neutral_mass"],
            "atom_count": state["atom_count"],
            "bond_count": state["bond_count"],
            "mass_error": state["mass_error"],
            "sources_json": json.dumps(sorted(state["sources"])),
            "source_count": len(state["sources"]),
            "rows": state["rows"],
        }
        for _, state in sorted(identity_state.items())
    ]
    snapshot_schema = pa.schema(
        [
            pa.field("identity", pa.string()),
            pa.field("source", pa.string()),
            pa.field("normalized_smiles", pa.string()),
            pa.field("canonical_tautomer_smiles", pa.string()),
            pa.field("neutral_mass", pa.float64()),
            pa.field("formula", pa.string()),
            pa.field("source_rows", pa.int64()),
        ]
    )
    _parquet_write(work / "identity_index.parquet", identity_rows, identity_schema)
    _parquet_write(work / "p0_source_snapshot.parquet", _source_snapshot_rows(source_state), snapshot_schema)
    table_paths, inventory_rows, overlap_rows, ion_rows = _write_audit_tables(
        root,
        run_id=run.run_id,
        audit_key=audit_key,
        source_stats=source_stats,
        source_identities=source_identities,
        source_formulas=source_formulas,
        source_masses=source_masses,
        source_adducts=source_adducts,
        source_instruments=source_instruments,
        source_energy=source_energy,
        source_alignment=source_alignment,
        peak_flags=peak_flags,
        peak_bins=peak_bins,
        ion_residuals=ion_residuals,
        ion_errors=ion_errors,
        identity_state=identity_state,
        alignment_heaps=alignment_heaps,
    )
    figures = data_layer._make_audit_figures(root, inventory_rows, overlap_rows, ion_rows, peak_flags)
    work.replace(destination)
    paths = {
        "processed_output": destination,
        "structure_identity_map": structure_map_path,
        "row_metadata": destination / "row_metadata.parquet",
        "label_quarantine": destination / "label_quarantine.parquet",
        "identity_index": destination / "identity_index.parquet",
        "p0_source_snapshot": destination / "p0_source_snapshot.parquet",
    }
    immutable_manifest = root / "manifests" / "audits" / f"audit-{audit_key}.json"
    if immutable_manifest.exists():
        raise RuntimeError(f"Immutable audit manifest already exists: {immutable_manifest}")
    manifest = {
        "created_utc": utc_now(),
        "producing_run_id": run.run_id,
        "audit_key": audit_key,
        "algorithm_version": AUDIT_ALGORITHM_VERSION,
        "training_sha256": data_hash,
        "rows_scanned": rows_scanned,
        "valid_labeled_rows": valid_rows,
        "invalid_labeled_rows": invalid_rows,
        "unique_input_structure_strings": unique_structure_count,
        "normalization_map_checkpoint": {
            "path": safe_relpath(structure_map_path, root),
            "sha256": sha256_file(structure_map_path),
            "status": map_checkpoint_status,
            "resume_note": "A later audit invocation with the same immutable key reuses this completed normalization map; partial scan directories remain preserved.",
        },
        "unique_scored_identities": len(identity_state),
        "columns": columns.as_dict(),
        "grouping": "within-source acquisition when present; source-by-identity pseudo-groups otherwise",
        "uses_pseudogroups": columns.acquisition is None,
        "identity_rule": "computed RDKit tautomer canonicalization then InChIKey14; release inchikey14 is auxiliary only",
        "normalizer": normalizer_status(),
        "provided_identity_alignment_role": "audit-only release field comparison; mismatch does not redefine the documented scorer identity",
        "paths": {name: safe_relpath(value, root) for name, value in paths.items() if name != "processed_output"},
        "row_metadata": safe_relpath(paths["row_metadata"], root),
        "identity_index": safe_relpath(paths["identity_index"], root),
        "p0_source_snapshot": safe_relpath(paths["p0_source_snapshot"], root),
        "label_quarantine": safe_relpath(paths["label_quarantine"], root),
        "artifact_sha256": {name: sha256_file(value) for name, value in paths.items() if value.is_file()},
        "duplicate_content_hashes": sum(count > 1 for count in content_counts.values()),
        "duplicate_content_rows": sum(count for count in content_counts.values() if count > 1),
        "duplicate_metadata_tuples": sum(count > 1 for count in metadata_counts.values()),
        "ion_parse_errors": dict(ion_errors),
        "p0_rule": "immutable source-specific structure snapshot before R2 spectral exclusions; held-out query source contributions are removed per query at baseline time",
        "notes": [
            "The auxiliary release inchikey14 field is not assumed to be the scorer identity; its agreement is reported separately.",
            "Label-derived formula/mass-residual fields are audit-only and are never baseline inputs.",
            "The stopped pre-repair audit is archived separately and is excluded from all results.",
        ],
    }
    atomic_json(immutable_manifest, manifest)
    pointer = root / "manifests" / "audit_manifest.json"
    atomic_json(pointer, manifest)
    artifacts = [*table_paths, *figures, immutable_manifest, pointer, *[value for value in paths.values() if value.is_file()]]
    return {
        "artifacts": [str(path) for path in artifacts],
        "n_identities_attempted": unique_structure_count,
        "n_identities_scored": len(identity_state),
        "summary": {
            "audit_key": audit_key,
            "rows_scanned": rows_scanned,
            "valid_labeled_rows": valid_rows,
            "invalid_labeled_rows": invalid_rows,
            "unique_scored_identities": len(identity_state),
            "uses_pseudogroups": columns.acquisition is None,
        },
    }



def _audit_artifact_path(root: Path, audit: dict[str, Any], name: str) -> tuple[Path, str]:
    """Resolve and re-hash a scorer-relevant immutable audit artifact."""
    relative = audit.get(name) or audit.get("paths", {}).get(name)
    if not isinstance(relative, str) or not relative:
        raise AuditIntegrityError(f"Audit manifest has no {name!r} artifact path.")
    expected = audit.get("artifact_sha256", {}).get(name)
    if not isinstance(expected, str) or not expected:
        raise AuditIntegrityError(f"Audit manifest has no {name!r} artifact hash.")
    path = _path(root, relative)
    if not path.is_file():
        raise AuditIntegrityError(f"Audit artifact is absent: {path}")
    actual = sha256_file(path)
    if actual != expected:
        raise AuditIntegrityError(
            f"Audit artifact hash mismatch for {name}: manifest {expected}, actual {actual}."
        )
    return path, actual


def _immutable_filename_component(value: object, *, field: str) -> str:
    """Reject path-bearing values before deriving an immutable manifest path."""
    if (
        not isinstance(value, str)
        or not value
        or value in {".", ".."}
        or Path(value).name != value
    ):
        raise AuditIntegrityError(f"Audit validation has an invalid {field!r} value.")
    return value


def require_validated_audit(root: Path) -> dict[str, Any]:
    """Return the immutable audit only when its passing validation is still pinned.

    Split, baseline, and multiview stages use this small gate immediately before
    loading audit artifacts. It rejects a mutable pointer unless it exactly
    matches both the expected immutable audit and an immutable, passing
    validation record whose manifest and scorer-relevant artifact hashes still
    match the on-disk audit assets.
    """
    audit_pointer_path = root / "manifests" / "audit_manifest.json"
    pointer = read_json(audit_pointer_path)
    if not isinstance(pointer, dict):
        raise AuditIntegrityError("Missing audit manifest; run audit and audit_validate first.")
    audit_key = _immutable_filename_component(pointer.get("audit_key"), field="audit_key")
    immutable_audit = root / "manifests" / "audits" / f"audit-{audit_key}.json"
    if not immutable_audit.is_file():
        raise AuditIntegrityError(f"Immutable audit manifest is absent: {immutable_audit}")
    audit = read_json(immutable_audit)
    if not isinstance(audit, dict) or audit != pointer:
        raise AuditIntegrityError("Mutable audit pointer does not exactly match its immutable audit manifest.")
    audit_manifest_sha256 = sha256_file(immutable_audit)

    validation_pointer_path = root / "manifests" / "audit_validation_manifest.json"
    validation_pointer = read_json(validation_pointer_path)
    if not isinstance(validation_pointer, dict):
        raise AuditIntegrityError("Missing audit validation manifest; run audit_validate before downstream stages.")
    validation_key = _immutable_filename_component(
        validation_pointer.get("validation_key"), field="validation_key"
    )
    immutable_validation = (
        root / "manifests" / "audit_validations" / f"audit-validation-{audit_key}-{validation_key}.json"
    )
    if not immutable_validation.is_file():
        raise AuditIntegrityError(f"Immutable audit validation is absent: {immutable_validation}")
    validation = read_json(immutable_validation)
    if not isinstance(validation, dict) or validation != validation_pointer:
        raise AuditIntegrityError(
            "Mutable audit-validation pointer does not exactly match its immutable validation manifest."
        )
    if validation.get("validation_key") != validation_key:
        raise AuditIntegrityError("Immutable audit validation key does not match its pinned filename.")
    if validation.get("validation_status") != "passed":
        raise AuditIntegrityError("Immutable audit validation did not pass.")
    if validation.get("algorithm_version") != AUDIT_VALIDATION_ALGORITHM_VERSION:
        raise AuditIntegrityError("Immutable audit validation uses an unsupported algorithm version.")
    if validation.get("audit_key") != audit_key:
        raise AuditIntegrityError("Audit-validation key does not match the current immutable audit.")
    if validation.get("audit_manifest_sha256") != audit_manifest_sha256:
        raise AuditIntegrityError("Audit-validation manifest hash does not match the current immutable audit.")
    validation_audit_path = validation.get("audit_manifest")
    if (
        not isinstance(validation_audit_path, str)
        or _path(root, validation_audit_path).resolve() != immutable_audit.resolve()
    ):
        raise AuditIntegrityError("Audit-validation manifest path is not pinned to the current immutable audit.")
    if validation.get("training_sha256") != audit.get("training_sha256"):
        raise AuditIntegrityError("Audit-validation training hash does not match the current immutable audit.")

    validation_hashes = validation.get("audit_artifact_sha256")
    if not isinstance(validation_hashes, dict):
        raise AuditIntegrityError("Audit validation has no scorer-relevant artifact hashes.")
    for name in REQUIRED_AUDIT_ARTIFACTS:
        _, actual = _audit_artifact_path(root, audit, name)
        if validation_hashes.get(name) != actual:
            raise AuditIntegrityError(
                "Audit-validation artifact hash mismatch for "
                f"{name}: validation {validation_hashes.get(name)!r}, actual {actual!r}."
            )
    return audit


def _metadata_integrity_summary(row_metadata_path: Path) -> dict[str, int]:
    """Check that emitted labels remain scoreable and at least one spectrum is usable."""
    import pyarrow.parquet as pq

    parquet = pq.ParquetFile(row_metadata_path)
    required = {"identity", "usable"}
    missing = required.difference(parquet.schema_arrow.names)
    if missing:
        raise AuditIntegrityError(f"Row metadata lacks required fields {sorted(missing)}.")
    usable = 0
    invalid_identity = 0
    for batch in parquet.iter_batches(batch_size=65_536, columns=["identity", "usable"]):
        identities = batch.column(0).to_pylist()
        flags = batch.column(1).to_pylist()
        invalid_identity += sum(not is_scored_identity(value) for value in identities)
        usable += sum(bool(value) for value in flags)
    rows = int(parquet.metadata.num_rows) if parquet.metadata is not None else 0
    if rows <= 0:
        raise AuditIntegrityError("Row metadata has zero valid scored-label rows.")
    if invalid_identity:
        raise AuditIntegrityError(f"Row metadata contains {invalid_identity} invalid scored identities.")
    if usable <= 0:
        raise AuditIntegrityError("Row metadata has zero usable labeled spectra.")
    return {"valid_labeled_rows": rows, "usable_labeled_rows": usable}


def _release_alignment_summary(
    parquet: Any,
    *,
    columns: Any,
    structure_map: dict[str, dict[str, Any]],
    batch_rows: int,
) -> tuple[dict[str, Counter[str]], int, int, int]:
    """Recompute auxiliary-identity agreement without recomputing identities or spectra."""
    fields = [columns.smiles]
    if columns.source:
        fields.append(columns.source)
    if columns.provided_identity:
        fields.append(columns.provided_identity)
    fields = list(dict.fromkeys(fields))
    source_alignment: dict[str, Counter[str]] = defaultdict(Counter)
    rows_scanned = 0
    valid_labeled_rows = 0
    invalid_labeled_rows = 0
    for batch in parquet.iter_batches(batch_size=batch_rows, columns=fields):
        for index in range(batch.num_rows):
            rows_scanned += 1
            raw_smiles = data_layer._text(data_layer._scalar(batch, columns.smiles, index))
            source = data_layer._normalised_source(data_layer._scalar(batch, columns.source, index))
            entry = structure_map.get(raw_smiles) if raw_smiles is not None else None
            if entry is None and raw_smiles is not None:
                raise AuditIntegrityError(
                    "Release structure is absent from the immutable normalization-map checkpoint."
                )
            if entry is None or entry.get("normalization_error") is not None:
                invalid_labeled_rows += 1
                continue
            identity = entry.get("identity")
            if not is_scored_identity(identity):
                raise AuditIntegrityError("Normalization-map checkpoint supplied an invalid scored identity.")
            valid_labeled_rows += 1
            provided = data_layer._text(data_layer._scalar(batch, columns.provided_identity, index))
            if provided is not None:
                source_alignment[source]["provided"] += 1
                if is_scored_identity(provided):
                    source_alignment[source]["valid_format"] += 1
                    source_alignment[source]["match" if provided == identity else "mismatch"] += 1
                else:
                    source_alignment[source]["missing_or_invalid"] += 1
            else:
                source_alignment[source]["missing_or_invalid"] += 1
    return source_alignment, rows_scanned, valid_labeled_rows, invalid_labeled_rows


def _audit_validation_key(
    *, audit_manifest_sha256: str, artifact_hashes: dict[str, str], schema_sha256: str
) -> str:
    payload = {
        "algorithm_version": AUDIT_VALIDATION_ALGORITHM_VERSION,
        "audit_manifest_sha256": audit_manifest_sha256,
        "artifacts": dict(sorted(artifact_hashes.items())),
        "normalizer": normalizer_status(),
        "release_schema_sha256": schema_sha256,
    }
    return sha256_text(json.dumps(payload, sort_keys=True, separators=(",", ":")))[:16]


def validate_audit_output(
    *,
    root: Path,
    config: dict[str, Any],
    config_path: Path,
    run: Any,
    cohort: str,
    regime: str,
) -> dict[str, Any]:
    """Publish independent, immutable integrity and auxiliary-identity evidence for an audit.

    This stage deliberately reuses the completed structure-to-identity map and
    streams only release identity columns. It does not rerun normalization or
    spectrum metadata construction, so it can validate a completed v2 audit
    before any scoring stage consumes it.
    """
    import pyarrow.parquet as pq

    _ = (config_path, cohort, regime)
    normalizer_readiness = _verify_normalizer_readiness()
    pointer_path = root / "manifests" / "audit_manifest.json"
    pointer = read_json(pointer_path)
    if not isinstance(pointer, dict):
        raise AuditIntegrityError("Missing audit manifest; run the audit stage first.")
    audit_key = pointer.get("audit_key")
    if not isinstance(audit_key, str) or not audit_key:
        raise AuditIntegrityError("Audit manifest has no immutable audit key.")
    immutable_audit_path = root / "manifests" / "audits" / f"audit-{audit_key}.json"
    if not immutable_audit_path.is_file():
        raise AuditIntegrityError(f"Immutable audit manifest is absent: {immutable_audit_path}")
    audit = read_json(immutable_audit_path)
    if not isinstance(audit, dict) or audit != pointer:
        raise AuditIntegrityError("Mutable audit pointer does not exactly match its immutable audit manifest.")
    audit_manifest_sha256 = sha256_file(immutable_audit_path)

    artifact_hashes: dict[str, str] = {}
    artifact_paths: dict[str, Path] = {}
    for name in REQUIRED_AUDIT_ARTIFACTS:
        artifact_paths[name], artifact_hashes[name] = _audit_artifact_path(root, audit, name)
    structure_map = _load_normalization_map(artifact_paths["structure_identity_map"])
    normalization_map_summary = _normalization_map_summary(structure_map)
    _require_usable_normalization_map(normalization_map_summary)
    metadata_summary = _metadata_integrity_summary(artifact_paths["row_metadata"])
    quarantine_rows = int(pq.ParquetFile(artifact_paths["label_quarantine"]).metadata.num_rows)

    record = data_layer._train_record(root)
    training_path = data_layer.training_path(root)
    if str(record.get("sha256")) != str(audit.get("training_sha256")):
        raise AuditIntegrityError("Current data-manifest training hash differs from the immutable audit input.")
    expected_bytes = record.get("bytes")
    if expected_bytes is not None and int(expected_bytes) != training_path.stat().st_size:
        raise AuditIntegrityError("Current training file size differs from the acquired release record.")
    parquet = pq.ParquetFile(training_path)
    columns = data_layer.resolve_columns(parquet.schema_arrow)
    data_layer.validate_train_schema_contract(parquet.schema_arrow, columns)
    audited_columns = audit.get("columns")
    if not isinstance(audited_columns, dict):
        raise AuditIntegrityError("Audit manifest has no resolved-column provenance.")
    current_columns = columns.as_dict()
    for semantic, audited_field in audited_columns.items():
        if current_columns.get(semantic) != audited_field:
            raise AuditIntegrityError(
                f"Release column resolution changed for {semantic!r}: audit {audited_field!r}, current {current_columns.get(semantic)!r}."
            )
    schema_sha256 = sha256_text(str(parquet.schema_arrow))
    source_alignment, rows_scanned, valid_rows, invalid_rows = _release_alignment_summary(
        parquet,
        columns=columns,
        structure_map=structure_map,
        batch_rows=int(config["data"]["arrow_batch_rows"]),
    )
    if rows_scanned != int(audit.get("rows_scanned", -1)):
        raise AuditIntegrityError(
            f"Release row count changed since audit: audit {audit.get('rows_scanned')}, current {rows_scanned}."
        )
    if valid_rows != int(audit.get("valid_labeled_rows", -1)):
        raise AuditIntegrityError(
            f"Valid scored-label count changed since audit: audit {audit.get('valid_labeled_rows')}, current {valid_rows}."
        )
    if invalid_rows != int(audit.get("invalid_labeled_rows", -1)):
        raise AuditIntegrityError(
            f"Quarantined-label count changed since audit: audit {audit.get('invalid_labeled_rows')}, current {invalid_rows}."
        )
    if metadata_summary["valid_labeled_rows"] != valid_rows:
        raise AuditIntegrityError("Row-metadata count does not match recomputed valid scored-label count.")
    if quarantine_rows != invalid_rows:
        raise AuditIntegrityError("Label-quarantine count does not match recomputed invalid-label count.")
    identity_alignment_compatibility = _identity_alignment_compatibility(
        source_alignment, valid_labeled_rows=valid_rows
    )

    validation_key = _audit_validation_key(
        audit_manifest_sha256=audit_manifest_sha256,
        artifact_hashes=artifact_hashes,
        schema_sha256=schema_sha256,
    )
    validation_directory = root / "manifests" / "audit_validations"
    validation_directory.mkdir(parents=True, exist_ok=True)
    immutable_validation = validation_directory / f"audit-validation-{audit_key}-{validation_key}.json"
    if immutable_validation.exists():
        existing = read_json(immutable_validation)
        if not isinstance(existing, dict) or existing.get("validation_key") != validation_key:
            raise AuditIntegrityError(f"Immutable audit-validation collision: {immutable_validation}")
        validation = existing
    else:
        schema_manifest = root / "manifests" / "schema_train.json"
        validation = {
            "created_utc": utc_now(),
            "producing_run_id": run.run_id,
            "validation_key": validation_key,
            "algorithm_version": AUDIT_VALIDATION_ALGORITHM_VERSION,
            "validation_status": "passed",
            "audit_key": audit_key,
            "audit_manifest": safe_relpath(immutable_audit_path, root),
            "audit_manifest_sha256": audit_manifest_sha256,
            "audit_artifact_sha256": artifact_hashes,
            "training_sha256": str(record["sha256"]),
            "release_provenance": {
                "data_manifest": safe_relpath(root / "manifests" / "data_manifest.json", root),
                "data_manifest_sha256": sha256_file(root / "manifests" / "data_manifest.json"),
                "training_path": safe_relpath(training_path, root),
                "training_bytes": training_path.stat().st_size,
                "schema_arrow_sha256": schema_sha256,
                "schema_manifest_sha256": sha256_file(schema_manifest) if schema_manifest.is_file() else None,
                "resolved_columns": current_columns,
                "provided_identity_field": columns.provided_identity,
            },
            "normalizer_readiness": normalizer_readiness,
            "normalization_map_summary": normalization_map_summary,
            "row_metadata_integrity": metadata_summary,
            "label_quarantine_rows": quarantine_rows,
            "identity_alignment_compatibility": identity_alignment_compatibility,
            "notes": [
                "This validator reused the immutable structure-to-identity map and did not recompute molecular identities.",
                "It streamed only release identity/source columns; no spectra were reprocessed.",
                "The release auxiliary identity is audit evidence only and never changes the documented scorer identity.",
            ],
        }
        atomic_json(immutable_validation, validation)
    pointer_validation = root / "manifests" / "audit_validation_manifest.json"
    atomic_json(pointer_validation, validation)
    return {
        "artifacts": [str(immutable_validation), str(pointer_validation)],
        "n_identities_attempted": int(audit.get("unique_input_structure_strings", 0)),
        "n_identities_scored": int(audit.get("unique_scored_identities", 0)),
        "summary": {
            "audit_key": audit_key,
            "validation_key": validation_key,
            "identity_alignment_compatibility_status": identity_alignment_compatibility["status"],
            "valid_labeled_rows": valid_rows,
            "usable_labeled_rows": metadata_summary["usable_labeled_rows"],
            "provided_identity_field": columns.provided_identity,
        },
    }

def _metadata_pair_summary(row_metadata_path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    import pyarrow.parquet as pq

    summary: dict[tuple[str, str], dict[str, Any]] = {}
    parquet = pq.ParquetFile(row_metadata_path)
    needed = ["identity", "source", "polarity", "group_key", "usable", "content_hash", "energy_class"]
    for batch in parquet.iter_batches(batch_size=65536, columns=needed):
        for row in batch.to_pylist():
            if not row["usable"] or not row["content_hash"]:
                continue
            key = (str(row["identity"]), str(row["source"]))
            state = summary.setdefault(key, {"usable_rows": 0, "polarities": Counter(), "groups": Counter(), "energies": Counter()})
            state["usable_rows"] += 1
            state["polarities"][str(row["polarity"] or "__missing__")] += 1
            state["groups"][str(row["group_key"])] += 1
            state["energies"][str(row["energy_class"] or "missing")] += 1
    return summary


def _read_selected_metadata(
    row_metadata_path: Path, pairs: set[tuple[str, str]]
) -> dict[tuple[str, str], list[dict[str, Any]]]:
    import pyarrow.parquet as pq

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    parquet = pq.ParquetFile(row_metadata_path)
    fields = [
        "row_index", "identity", "source", "polarity", "group_key", "quality", "usable", "content_hash",
        "energy_class", "is_merged_energy", "collision_energy_json",
    ]
    for batch in parquet.iter_batches(batch_size=65536, columns=fields):
        for row in batch.to_pylist():
            pair = (str(row["identity"]), str(row["source"]))
            if pair in pairs:
                grouped[pair].append(row)
    return grouped


def _row_sort_key(row: dict[str, Any]) -> tuple[float, int]:
    return (-float(row.get("quality") or 0.0), int(row["row_index"]))


def _choose_query_group(rows: list[dict[str, Any]], max_views: int) -> tuple[str, list[dict[str, Any]], dict[str, int]]:
    """Use only usable, exact-content-deduplicated rows and preserve energy diversity."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("usable") and row.get("content_hash"):
            groups[str(row["group_key"])].append(row)
    if not groups:
        raise ValueError("No usable content-hashed query rows are available")
    candidates: list[tuple[str, list[dict[str, Any]], int, int]] = []
    for key, values in groups.items():
        deduplicated: dict[str, dict[str, Any]] = {}
        for row in sorted(values, key=_row_sort_key):
            deduplicated.setdefault(str(row["content_hash"]), row)
        retained = list(deduplicated.values())
        conditions = {
            f"{row.get('energy_class') or 'missing'}:{row.get('collision_energy_json') or 'missing'}"
            for row in retained
        }
        candidates.append((key, retained, len(values), len(conditions)))
    chosen_key, deduplicated, usable_before_dedup, condition_count = sorted(
        candidates,
        key=lambda item: (-len(item[1]), -item[3], data_layer._stable_rank(0, "query-group", item[0])),
    )[0]
    representatives: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    condition_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in deduplicated:
        condition_groups[
            f"{row.get('energy_class') or 'missing'}:{row.get('collision_energy_json') or 'missing'}"
        ].append(row)
    for condition in sorted(condition_groups):
        representative = sorted(condition_groups[condition], key=_row_sort_key)[0]
        representatives.append(representative)
        seen_hashes.add(str(representative["content_hash"]))
    chosen = sorted(representatives, key=_row_sort_key)[:max_views]
    chosen_hashes = {str(row["content_hash"]) for row in chosen}
    for row in sorted(deduplicated, key=_row_sort_key):
        if len(chosen) >= max_views:
            break
        content = str(row["content_hash"])
        if content not in chosen_hashes:
            chosen.append(row)
            chosen_hashes.add(content)
    return chosen_key, chosen, {
        "views_usable_before_content_dedup": usable_before_dedup,
        "views_after_content_dedup_before_cap": len(deduplicated),
        "energy_conditions_before_cap": condition_count,
    }


def _read_identity_rows(path: Path) -> list[dict[str, Any]]:
    import pyarrow.parquet as pq

    return pq.read_table(path).to_pylist()


def _select_source_records(
    identities: list[dict[str, Any]], pair_summary: dict[tuple[str, str], dict[str, Any]], seed: int
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for row in identities:
        identity = str(row["identity"])
        sources = [source for source in json.loads(row["sources_json"]) if source != MISSING_SOURCE]
        available = [source for source in sources if (identity, source) in pair_summary]
        if not available:
            continue
        source = sorted(
            available,
            key=lambda value: (
                -int(pair_summary[(identity, value)]["usable_rows"]),
                data_layer._stable_rank(seed, "query-source", identity, value),
            ),
        )[0]
        observed = pair_summary[(identity, source)]
        polarity = sorted(observed["polarities"], key=lambda value: (-observed["polarities"][value], value))[0]
        maximum_views = max(observed["groups"].values()) if observed["groups"] else observed["usable_rows"]
        view_bin = "1" if maximum_views == 1 else "2-4" if maximum_views <= 4 else "5-16" if maximum_views <= 16 else "17+"
        records.append(
            {
                "identity": identity,
                "query_source": source,
                "sources": sources,
                "neutral_mass": row["neutral_mass"],
                "mass_bin": data_layer._mass_bin(row["neutral_mass"]),
                "is_np": any(data_layer._is_np_source(value) for value in sources),
                "polarity": polarity,
                "view_bin": view_bin,
            }
        )
    return records


def build_splits(
    *,
    root: Path,
    config: dict[str, Any],
    config_path: Path,
    run: Any,
    cohort: str,
    regime: str,
) -> dict[str, Any]:
    """Freeze disjoint identity cohorts and R1/R2/R3 exclusion artifacts."""
    import pyarrow as pa

    audit = require_validated_audit(root)
    split_key = _split_key(audit, config_path)
    processed = root / "data" / "processed"
    destination = processed / f"split-{str(audit['training_sha256'])[:16]}-{split_key}"
    if destination.exists():
        raise RuntimeError(f"Immutable split output already exists: {destination}")
    work = processed / f".split-{str(audit['training_sha256'])[:16]}-{split_key}-{run.run_id}.inprogress"
    if work.exists():
        raise RuntimeError(f"Interrupted split work directory already exists and is preserved: {work}")
    work.mkdir(parents=False)
    identity_rows = _read_identity_rows(_path(root, audit["paths"]["identity_index"]))
    row_metadata_path = _path(root, audit["paths"]["row_metadata"])
    pair_summary = _metadata_pair_summary(row_metadata_path)
    seed = int(config["seed"])
    usable = _select_source_records(identity_rows, pair_summary, seed)
    if not usable:
        raise RuntimeError("No usable identity/source query candidates after audit")
    bridge_candidates = [row for row in usable if row["is_np"]]
    bridge_total = min(250, len(bridge_candidates))
    fraction = float(config["cohorts"]["bridge_np_development_fraction"])
    bridge_dev_target = min(bridge_total, int(round(bridge_total * fraction)))
    bridge_development = data_layer._stratified_take(bridge_candidates, bridge_dev_target, seed, "bridge-development")
    bridge_dev_ids = {row["identity"] for row in bridge_development}
    bridge_confirmation = data_layer._stratified_take(
        [row for row in bridge_candidates if row["identity"] not in bridge_dev_ids],
        bridge_total - len(bridge_development),
        seed,
        "bridge-confirmation",
    )
    bridge_ids = bridge_dev_ids | {row["identity"] for row in bridge_confirmation}
    broad_candidates = [
        row for row in usable
        if not config["cohorts"]["bridge_np_exclusive_of_broad_cohorts"] or row["identity"] not in bridge_ids
    ]
    development = data_layer._stratified_take(
        broad_candidates, int(config["cohorts"]["broad_development_target"]), seed, "development"
    )
    development_ids = {row["identity"] for row in development}
    confirmation = data_layer._stratified_take(
        [row for row in broad_candidates if row["identity"] not in development_ids],
        int(config["cohorts"]["broad_confirmation_target"]),
        seed,
        "confirmation",
    )
    confirmation_ids = {row["identity"] for row in confirmation}
    smoke = data_layer._stratified_take(
        development, int(config["cohorts"]["smoke_from_development"]), seed, "smoke"
    )
    smoke_ids = {row["identity"] for row in smoke}
    cohort_sets = {
        "development": development_ids,
        "confirmation": confirmation_ids,
        "bridge_development": bridge_dev_ids,
        "bridge_confirmation": {row["identity"] for row in bridge_confirmation},
    }
    names = list(cohort_sets)
    for left_index, left in enumerate(names):
        for right in names[left_index + 1 :]:
            if cohort_sets[left] & cohort_sets[right]:
                raise AssertionError(f"Cohort identity overlap: {left}/{right}")
    selected_records: list[dict[str, Any]] = []
    for cohort_name, records in (
        ("development", development),
        ("confirmation", confirmation),
        ("bridge_development", bridge_development),
        ("bridge_confirmation", bridge_confirmation),
    ):
        selected_records.extend({**row, "cohort": cohort_name, "is_smoke": row["identity"] in smoke_ids} for row in records)
    pairs = {(row["identity"], row["query_source"]) for row in selected_records}
    rows_by_pair = _read_selected_metadata(row_metadata_path, pairs)
    assignment_rows: list[dict[str, Any]] = []
    spectra_rows: list[dict[str, Any]] = []
    content_exclusion_rows: list[dict[str, Any]] = []
    max_views = int(config["data"]["max_query_views"])
    for row in selected_records:
        pair = (row["identity"], row["query_source"])
        group_key, retained, accounting = _choose_query_group(rows_by_pair[pair], max_views)
        polarities = Counter(str(item.get("polarity") or "__missing__") for item in retained)
        polarity = sorted(polarities, key=lambda value: (-polarities[value], value))[0]
        assignment_rows.append(
            {
                "identity": row["identity"],
                "cohort": row["cohort"],
                "is_smoke": row["is_smoke"],
                "query_source": row["query_source"],
                "source_membership_json": json.dumps(sorted(row["sources"])),
                "neutral_mass": row["neutral_mass"],
                "mass_bin": row["mass_bin"],
                "polarity": polarity,
                "query_group_key": group_key,
                "grouping_kind": "source_identity_pseudogroup" if audit["uses_pseudogroups"] else "acquisition",
                "views_usable_before_content_dedup": accounting["views_usable_before_content_dedup"],
                "views_after_content_dedup_before_cap": accounting["views_after_content_dedup_before_cap"],
                "energy_conditions_before_cap": accounting["energy_conditions_before_cap"],
                "views_retained": len(retained),
                "is_multiview": len(retained) >= 2,
                "has_singleton_energy": any(item["energy_class"] == "singleton" for item in retained),
                "has_merged_energy": any(item["energy_class"] == "merged" for item in retained),
                "has_missing_energy": any(item["energy_class"] == "missing" for item in retained),
                "other_source_structure_membership_pre_R2": len([source for source in row["sources"] if source != row["query_source"]]) > 0,
            }
        )
        for rank, spectrum in enumerate(retained):
            spectra_rows.append(
                {
                    "identity": row["identity"],
                    "cohort": row["cohort"],
                    "query_source": row["query_source"],
                    "query_group_key": group_key,
                    "row_index": spectrum["row_index"],
                    "view_rank": rank,
                    "quality": spectrum["quality"],
                    "energy_class": spectrum["energy_class"],
                    "is_merged_energy": spectrum["is_merged_energy"],
                    "collision_energy_json": spectrum["collision_energy_json"],
                    "content_hash": spectrum["content_hash"],
                }
            )
            content_exclusion_rows.append(
                {
                    "identity": row["identity"],
                    "query_source": row["query_source"],
                    "content_hash": spectrum["content_hash"],
                }
            )
    r2_exclusions = sorted(set().union(*cohort_sets.values()))
    assignment_schema = pa.schema([
        pa.field("identity", pa.string()), pa.field("cohort", pa.string()), pa.field("is_smoke", pa.bool_()),
        pa.field("query_source", pa.string()), pa.field("source_membership_json", pa.string()), pa.field("neutral_mass", pa.float64()),
        pa.field("mass_bin", pa.string()), pa.field("polarity", pa.string()), pa.field("query_group_key", pa.string()),
        pa.field("grouping_kind", pa.string()), pa.field("views_usable_before_content_dedup", pa.int32()),
        pa.field("views_after_content_dedup_before_cap", pa.int32()), pa.field("energy_conditions_before_cap", pa.int32()),
        pa.field("views_retained", pa.int32()), pa.field("is_multiview", pa.bool_()), pa.field("has_singleton_energy", pa.bool_()),
        pa.field("has_merged_energy", pa.bool_()), pa.field("has_missing_energy", pa.bool_()),
        pa.field("other_source_structure_membership_pre_R2", pa.bool_()),
    ])
    spectra_schema = pa.schema([
        pa.field("identity", pa.string()), pa.field("cohort", pa.string()), pa.field("query_source", pa.string()),
        pa.field("query_group_key", pa.string()), pa.field("row_index", pa.uint64()), pa.field("view_rank", pa.int32()),
        pa.field("quality", pa.float32()), pa.field("energy_class", pa.string()), pa.field("is_merged_energy", pa.bool_()),
        pa.field("collision_energy_json", pa.string()), pa.field("content_hash", pa.string()),
    ])
    content_schema = pa.schema([pa.field("identity", pa.string()), pa.field("query_source", pa.string()), pa.field("content_hash", pa.string())])
    exclusion_schema = pa.schema([pa.field("identity", pa.string())])
    _parquet_write(work / "split_assignments.parquet", assignment_rows, assignment_schema)
    _parquet_write(work / "query_spectra.parquet", spectra_rows, spectra_schema)
    _parquet_write(work / "r1_query_content_exclusions.parquet", content_exclusion_rows, content_schema)
    _parquet_write(work / "r2_excluded_identities.parquet", [{"identity": value} for value in r2_exclusions], exclusion_schema)
    work.replace(destination)
    files = {
        "row_assignment_path": destination / "split_assignments.parquet",
        "query_spectra_path": destination / "query_spectra.parquet",
        "r1_content_exclusions_path": destination / "r1_query_content_exclusions.parquet",
        "r2_exclusions_path": destination / "r2_excluded_identities.parquet",
    }
    aggregate_rows: list[dict[str, Any]] = []
    min_multiview = int(config["cohorts"]["min_multiview_target_per_broad_cohort"])
    for name, members in {**cohort_sets, "smoke": smoke_ids}.items():
        relevant = [row for row in assignment_rows if row["identity"] in members]
        aggregate_rows.append(
            {
                "producing_run_id": run.run_id,
                "split_key": split_key,
                "cohort": name,
                "identities": len(members),
                "query_groups": len(relevant),
                "multiview_groups": sum(bool(row["is_multiview"]) for row in relevant),
                "multiview_target": min_multiview if name in {"development", "confirmation"} else "not-applicable",
                "multiview_target_met": (sum(bool(row["is_multiview"]) for row in relevant) >= min_multiview) if name in {"development", "confirmation"} else "not-applicable",
                "other_source_structure_membership": sum(bool(row["other_source_structure_membership_pre_R2"]) for row in relevant),
                "groups_with_merged": sum(bool(row["has_merged_energy"]) for row in relevant),
                "groups_with_singleton": sum(bool(row["has_singleton_energy"]) for row in relevant),
                "median_views_retained": data_layer._quantile([float(row["views_retained"]) for row in relevant], 0.5),
                "query_grouping": "pseudo" if audit["uses_pseudogroups"] else "acquisition",
            }
        )
    split_counts_path = root / "tables" / "split_counts.csv"
    data_layer._write_csv(split_counts_path, aggregate_rows, list(aggregate_rows[0]) if aggregate_rows else ["cohort"])
    exclusions_path = root / "tables" / "exclusion_audit.csv"
    per_source = Counter(row["query_source"] for row in assignment_rows)
    data_layer._write_csv(
        exclusions_path,
        [
            {
                "producing_run_id": run.run_id,
                "split_key": split_key,
                "query_source": source,
                "R2_excluded_query_identities": count,
                "R1_query_content_hashes": sum(1 for row in content_exclusion_rows if row["query_source"] == source),
                "rule": "R2 removes all selected identities from spectral assets; R1 removes exact selected query content hashes",
            }
            for source, count in sorted(per_source.items())
        ],
        ["producing_run_id", "split_key", "query_source", "R2_excluded_query_identities", "R1_query_content_hashes", "rule"],
    )
    immutable_manifest = root / "manifests" / "splits" / f"split-{split_key}.json"
    if immutable_manifest.exists():
        raise RuntimeError(f"Immutable split manifest already exists: {immutable_manifest}")
    manifest = {
        "created_utc": utc_now(),
        "producing_run_id": run.run_id,
        "split_key": split_key,
        "algorithm_version": SPLIT_ALGORITHM_VERSION,
        "training_sha256": audit["training_sha256"],
        "audit_key": audit["audit_key"],
        "normalizer": audit["normalizer"],
        "seed": seed,
        "selection_algorithm": "deterministic SHA-256 rank with round-robin observed source/mass/polarity/view strata",
        "query_grouping": audit["grouping"],
        "pseudogroups": bool(audit["uses_pseudogroups"]),
        **{name: safe_relpath(path, root) for name, path in files.items()},
        **{name.replace("_path", "_sha256"): sha256_file(path) for name, path in files.items()},
        "p0_source_snapshot": audit["paths"]["p0_source_snapshot"],
        "p0_source_snapshot_sha256": audit["artifact_sha256"]["p0_source_snapshot"],
        "actual_counts": {row["cohort"]: row["identities"] for row in aggregate_rows},
        "disjointness_checked": True,
        "r1_rule": "remove query-source spectra and exact selected query-content copies; independently measured other-source reference spectra may remain",
        "r2_rule": "remove every selected development/confirmation/bridge identity from spectral indexes, analogue sets, fitting, and spectral caches",
        "r3_rule": "R2 plus remove the selected query identity from source-aware candidate pools",
        "candidate_pool_rule": "P0 is the immutable source-specific snapshot; each held-out query source is excluded at candidate construction, without answer injection",
        "notes": [
            "Bridge NP membership remains a documented source-name heuristic and is reported separately.",
            "Smoke is a subset of development; it is not a confirmation cohort.",
            "Pseudogroups are an exploratory approximation because this release lacks acquisition IDs.",
        ],
    }
    atomic_json(immutable_manifest, manifest)
    pointer = root / "manifests" / "splits_manifest.json"
    atomic_json(pointer, manifest)
    artifacts = [split_counts_path, exclusions_path, immutable_manifest, pointer, *files.values()]
    return {
        "artifacts": [str(path) for path in artifacts],
        "n_identities_attempted": len(usable),
        "n_identities_scored": len(assignment_rows),
        "summary": {row["cohort"]: row["identities"] for row in aggregate_rows},
    }
