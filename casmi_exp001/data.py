"""Data acquisition, schema resolution, audit, and split construction.

The code deliberately discovers the actual Arrow schema before assigning
competition meanings.  It does not treat the dummy test file as labels.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import uuid
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator

import numpy as np

from .normalization import NormalizationCache, normalize_smiles
from .util import atomic_json, atomic_text, read_json, safe_relpath, sha256_file, utc_now


COMPETITION_FILE_ROLES = {
    "sample_submission.csv": "submission_interface_only",
    "test.parquet": "dummy_test_interface_only",
    "train.parquet": "official_labeled_training",
}


@dataclass(frozen=True)
class ColumnMap:
    """Actual top-level data columns, resolved from a pinned Arrow schema."""

    smiles: str
    source: str | None
    adduct: str | None
    adduct_original: str | None
    precursor_mz: str | None
    mz: str | None
    intensity: str | None
    peaks: str | None
    collision_energy: str | None
    polarity: str | None
    acquisition: str | None
    formula: str | None
    provided_identity: str | None
    instrument: str | None
    identifier: str | None

    def as_dict(self) -> dict[str, str | None]:
        return {
            field: getattr(self, field)
            for field in (
                "smiles",
                "source",
                "adduct",
                "adduct_original",
                "precursor_mz",
                "mz",
                "intensity",
                "peaks",
                "collision_energy",
                "polarity",
                "acquisition",
                "formula",
                "provided_identity",
                "instrument",
                "identifier",
            )
        }


def _lowered_lookup(names: Iterable[str]) -> dict[str, str]:
    return {name.lower(): name for name in names}


def _first_available(lookup: dict[str, str], options: Iterable[str]) -> str | None:
    for option in options:
        if option.lower() in lookup:
            return lookup[option.lower()]
    return None


def resolve_columns(schema: Any) -> ColumnMap:
    """Map known semantic concepts only after seeing current top-level names."""
    names = list(schema.names)
    lookup = _lowered_lookup(names)
    smiles = _first_available(
        lookup, ("normalized_smiles", "canonical_smiles", "smiles", "structure_smiles")
    )
    if smiles is None:
        raise ValueError(
            "No recognizable labeled structure column. "
            f"Observed top-level fields: {names}"
        )
    peaks = _first_available(lookup, ("peaks", "spectrum", "msms_peaks", "peak_list"))
    return ColumnMap(
        smiles=smiles,
        source=_first_available(lookup, ("ingest_lib", "source", "library", "dataset", "origin")),
        # Current train has both fields. Canonical `adduct` is required for all
        # mass/filter/hash logic; `adduct_orig` is provenance only.
        adduct=_first_available(lookup, ("adduct", "ion_adduct", "precursor_type", "adduct_orig")),
        adduct_original=_first_available(lookup, ("adduct_orig", "adduct_raw")),
        precursor_mz=_first_available(
            lookup, ("precursor_mz", "precursor_mz_value", "precursor", "parent_mz")
        ),
        mz=_first_available(lookup, ("ms2_mzs", "mz", "mzs", "peak_mz", "fragment_mz", "masses")),
        intensity=_first_available(
            lookup,
            (
                "ms2_normalized_intensities",
                "intensity",
                "intensities",
                "peak_intensity",
                "fragment_intensity",
                "abundance",
            ),
        ),
        peaks=peaks,
        collision_energy=_first_available(
            lookup,
            ("collision_energy_ev", "collision_energy", "collision_energies", "ce", "energy", "nce"),
        ),
        polarity=_first_available(lookup, ("ionization_mode", "polarity", "ion_mode", "mode")),
        acquisition=_first_available(
            lookup, ("acquisition_id", "sample_id", "group_id", "molecule_id", "compound_id")
        ),
        formula=_first_available(lookup, ("molecular_formula", "formula", "formulae")),
        provided_identity=_first_available(lookup, ("inchikey14",)),
        instrument=_first_available(lookup, ("instrument_type", "instrument", "instrument_name")),
        identifier=_first_available(lookup, ("spectrum_id", "row_id", "id", "uuid")),
    )


def _field_type(schema: Any, field: str) -> Any:
    position = schema.get_field_index(field)
    if position < 0:
        raise ValueError(f"Schema has no resolved field {field!r}")
    return schema.field(position).type


def _is_string_type(value: Any) -> bool:
    import pyarrow as pa

    return pa.types.is_string(value) or pa.types.is_large_string(value)


def _is_numeric_list_type(value: Any) -> bool:
    import pyarrow as pa

    if not (pa.types.is_list(value) or pa.types.is_large_list(value)):
        return False
    child = value.value_type
    return pa.types.is_integer(child) or pa.types.is_floating(child)


def validate_train_schema_contract(schema: Any, columns: ColumnMap) -> None:
    """Reject incompatible labeled input rather than silently dropping semantics."""
    required = (
        "smiles",
        "source",
        "adduct",
        "precursor_mz",
        "mz",
        "intensity",
        "polarity",
        "collision_energy",
    )
    missing = [name for name in required if getattr(columns, name) is None]
    if missing:
        raise ValueError(
            "Current train schema lacks required semantic fields: "
            + ", ".join(missing)
            + f"; observed fields: {list(schema.names)}"
        )
    for semantic in ("smiles", "source", "adduct", "polarity"):
        field = getattr(columns, semantic)
        assert field is not None
        if not _is_string_type(_field_type(schema, field)):
            raise ValueError(f"Resolved {semantic} field {field!r} must be string-like")
    precursor = columns.precursor_mz
    assert precursor is not None
    import pyarrow as pa

    precursor_type = _field_type(schema, precursor)
    if not (pa.types.is_integer(precursor_type) or pa.types.is_floating(precursor_type)):
        raise ValueError(f"Resolved precursor field {precursor!r} must be numeric")
    for semantic in ("mz", "intensity", "collision_energy"):
        field = getattr(columns, semantic)
        assert field is not None
        if not _is_numeric_list_type(_field_type(schema, field)):
            raise ValueError(f"Resolved {semantic} field {field!r} must be a numeric list")

def parquet_schema_fingerprint(path: Path) -> tuple[Any, str, int]:
    import pyarrow.parquet as pq

    parquet = pq.ParquetFile(path)
    schema = parquet.schema_arrow.remove_metadata()
    return schema, hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(), parquet.metadata.num_rows


def _kaggle_command(root: Path) -> list[str]:
    executable = root / ".venv" / "bin" / "kaggle"
    if executable.is_file():
        return [str(executable)]
    discovered = shutil.which("kaggle")
    if discovered:
        return [discovered]
    return [sys.executable, "-m", "kaggle"]


def _run_checked(command: list[str], cwd: Path, log_path: Path) -> str:
    """Run a credential-free command and persist stdout/stderr in ignored run logs."""
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    atomic_text(
        log_path,
        "\n".join(
            [
                "$ " + " ".join(command),
                "returncode=" + str(result.returncode),
                "--- stdout ---",
                result.stdout,
                "--- stderr ---",
                result.stderr,
            ]
        ),
    )
    if result.returncode:
        raise RuntimeError(
            f"Command failed ({result.returncode}); inspect local run log {safe_relpath(log_path, cwd)}"
        )
    return result.stdout


@dataclass(frozen=True)
class KaggleListingFile:
    """One exact file record from the authenticated Kaggle CSV listing."""

    filename: str
    byte_count: int
    creation_date: str | None
    row: dict[str, str]

    def manifest_row(self) -> dict[str, Any]:
        return {
            "name": self.filename,
            "bytes": self.byte_count,
            "creation_date": self.creation_date,
            "row": dict(self.row),
        }


@dataclass(frozen=True)
class KaggleListing:
    """Parsed listing plus a hash of the exact captured CSV content."""

    sha256: str
    header: tuple[str, ...]
    files: dict[str, KaggleListingFile]


def parse_kaggle_listing(listing: str) -> KaggleListing:
    """Parse the Kaggle CLI CSV listing and reject ambiguous rows.

    The result deliberately does not infer file presence from a substring.  A
    later stage can therefore bind a staged object to the exact name and byte
    count advertised by the authenticated listing captured for that run.
    """
    reader = csv.DictReader(io.StringIO(listing, newline=""))
    if reader.fieldnames is None:
        raise ValueError("Kaggle file listing has no CSV header")
    raw_header = tuple(reader.fieldnames)
    header = tuple(field.strip() for field in raw_header)
    if raw_header != header:
        raise ValueError(f"Kaggle file listing has whitespace in header: {reader.fieldnames}")
    if any(not field for field in header):
        raise ValueError(f"Kaggle file listing has an empty header field: {reader.fieldnames}")
    by_folded_name: dict[str, str] = {}
    for field in header:
        folded = field.casefold()
        if folded in by_folded_name:
            raise ValueError(f"Kaggle file listing repeats header {field!r}")
        by_folded_name[folded] = field
    try:
        name_field = by_folded_name["name"]
        size_field = by_folded_name["size"]
    except KeyError as exc:
        raise ValueError(
            "Kaggle file listing must contain exact name and size columns; "
            f"observed: {list(reader.fieldnames)}"
        ) from exc
    creation_field = by_folded_name.get("creationdate")

    files: dict[str, KaggleListingFile] = {}
    for line_number, raw_row in enumerate(reader, start=2):
        if raw_row.get(None):
            raise ValueError(f"Kaggle file listing has extra columns on line {line_number}")
        row = {
            field: ("" if raw_row.get(field) is None else str(raw_row[field]).strip())
            for field in header
        }
        if not any(row.values()):
            continue
        filename = row[name_field]
        size_text = row[size_field]
        if not filename:
            raise ValueError(f"Kaggle file listing has an empty name on line {line_number}")
        if filename in {".", ".."} or "/" in filename or "\\" in filename:
            raise ValueError(f"Kaggle file listing has unsafe file name {filename!r}")
        if not re.fullmatch(r"[0-9]+", size_text):
            raise ValueError(
                f"Kaggle file listing has non-integer size {size_text!r} for {filename!r}"
            )
        byte_count = int(size_text)
        if byte_count <= 0:
            raise ValueError(f"Kaggle file listing has non-positive size for {filename!r}")
        if filename in files:
            raise ValueError(f"Kaggle file listing repeats file name {filename!r}")
        creation_date = row[creation_field] if creation_field and row[creation_field] else None
        files[filename] = KaggleListingFile(
            filename=filename,
            byte_count=byte_count,
            creation_date=creation_date,
            row=row,
        )
    if not files:
        raise ValueError("Kaggle file listing has no file rows")
    return KaggleListing(
        sha256=hashlib.sha256(listing.encode("utf-8")).hexdigest(),
        header=header,
        files=files,
    )


def _required_listing_files(listing: KaggleListing) -> dict[str, KaggleListingFile]:
    missing = [filename for filename in COMPETITION_FILE_ROLES if filename not in listing.files]
    if missing:
        raise RuntimeError(
            "Current listing lacks expected official interface/training files: " + ", ".join(missing)
        )
    return {filename: listing.files[filename] for filename in COMPETITION_FILE_ROLES}


def _persist_listing_provenance(root: Path, listing_text: str, listing: KaggleListing) -> list[Path]:
    """Retain the exact captured listing under a content-addressed filename."""
    listing_directory = root / "manifests" / "kaggle_listings"
    immutable = listing_directory / f"listing-{listing.sha256}.csv"
    if immutable.exists():
        if immutable.read_text(encoding="utf-8") != listing_text:
            raise RuntimeError(f"Listing hash collision or altered immutable listing: {immutable}")
    else:
        atomic_text(immutable, listing_text)
    # Preserve the historical pointer used by existing provenance while making
    # its content-addressed counterpart the immutable source of truth.
    current = root / "manifests" / "kaggle_files.csv"
    atomic_text(current, listing_text)
    return [immutable, current]


def _safe_staging_directory(root: Path) -> Path:
    timestamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    downloads = root / "data" / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    destination = downloads / f"staging_{timestamp}_{uuid.uuid4().hex[:8]}"
    destination.mkdir(parents=False, exist_ok=False)
    return destination


def _staging_sidecar(staging: Path) -> Path:
    return staging / ".casmi-acquisition-listing.json"


def _partial_marker(path: Path) -> Path:
    return path.with_name(path.name + ".kaggle-partial")


def _write_staging_sidecar(staging: Path, competition: str, listing: KaggleListing) -> None:
    atomic_json(
        _staging_sidecar(staging),
        {
            "schema_version": 1,
            "competition": competition,
            "listing_sha256": listing.sha256,
            "listing_header": list(listing.header),
            "listing_files": {
                filename: record.manifest_row()
                for filename, record in sorted(listing.files.items())
            },
        },
    )


def _staging_matches_listing(
    staging: Path,
    competition: str,
    listing: KaggleListing,
    expected: KaggleListingFile,
) -> bool:
    try:
        payload = read_json(_staging_sidecar(staging))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    if not isinstance(payload, dict):
        return False
    if payload.get("schema_version") != 1:
        return False
    if payload.get("competition") != competition or payload.get("listing_sha256") != listing.sha256:
        return False
    records = payload.get("listing_files")
    if not isinstance(records, dict):
        return False
    record = records.get(expected.filename)
    if not isinstance(record, dict):
        return False
    return (
        record.get("name") == expected.filename
        and record.get("bytes") == expected.byte_count
        and record.get("creation_date") == expected.creation_date
    )


def _validate_parquet_magic(path: Path) -> None:
    size = path.stat().st_size
    if size < 8:
        raise ValueError(f"Parquet file is too small for header/footer validation: {path}")
    with path.open("rb") as stream:
        header = stream.read(4)
        stream.seek(-4, os.SEEK_END)
        footer = stream.read(4)
    if header != b"PAR1" or footer != b"PAR1":
        raise ValueError(f"Parquet file lacks required PAR1 header/footer: {path}")


def _validate_expected_file(
    path: Path,
    expected: KaggleListingFile,
    *,
    require_no_partial_marker: bool,
) -> None:
    """Validate a file before it can be reused or promoted as an official object."""
    if path.name != expected.filename:
        raise ValueError(f"Expected exact listed name {expected.filename!r}; got {path.name!r}")
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected regular file for {expected.filename!r}: {path}")
    actual_bytes = path.stat().st_size
    if actual_bytes != expected.byte_count:
        raise ValueError(
            f"Expected {expected.byte_count} bytes for {expected.filename!r}; got {actual_bytes}"
        )
    if require_no_partial_marker and _partial_marker(path).exists():
        raise ValueError(f"Download remains marked partial for {expected.filename!r}: {path}")
    if path.suffix.lower() == ".parquet":
        _validate_parquet_magic(path)


def _complete_staged_file(
    root: Path,
    competition: str,
    listing: KaggleListing,
    expected: KaggleListingFile,
) -> Path | None:
    """Return only a staging object cryptographically tied to this exact listing."""
    downloads = root / "data" / "downloads"
    if not downloads.is_dir():
        return None
    candidates = sorted(path for path in downloads.glob("staging_*") if path.is_dir())
    for staging in reversed(candidates):
        if not _staging_matches_listing(staging, competition, listing, expected):
            continue
        candidate = staging / expected.filename
        try:
            _validate_expected_file(candidate, expected, require_no_partial_marker=True)
        except ValueError:
            # Historical and failed downloads stay preserved but are never
            # silently reused as current official material.
            continue
        return candidate
    return None


def _ensure_competition_file(
    root: Path,
    competition: str,
    listing: KaggleListing,
    expected: KaggleListingFile,
    log_dir: Path,
) -> Path:
    existing = _complete_staged_file(root, competition, listing, expected)
    if existing is not None:
        return existing
    staging = _safe_staging_directory(root)
    _write_staging_sidecar(staging, competition, listing)
    destination = staging / expected.filename
    marker = _partial_marker(destination)
    marker.touch(exist_ok=False)
    command = _kaggle_command(root) + [
        "competitions",
        "download",
        competition,
        "-f",
        expected.filename,
        "-p",
        str(staging),
    ]
    _run_checked(command, root, log_dir / f"download_{expected.filename}.log")
    # Keep the marker in place on every validation failure so a later run will
    # not mistake the failed object for a reusable download.
    _validate_expected_file(destination, expected, require_no_partial_marker=False)
    marker.unlink()
    _validate_expected_file(destination, expected, require_no_partial_marker=True)
    return destination


def _promote_immutable(
    root: Path,
    staged: Path,
    expected: KaggleListingFile,
) -> tuple[Path, str]:
    """Promote only a complete listing-matched staging object into raw storage."""
    _validate_expected_file(staged, expected, require_no_partial_marker=True)
    digest = sha256_file(staged)
    release = root / "data" / "raw" / f"release-{digest[:16]}"
    release.mkdir(parents=True, exist_ok=True)
    destination = release / expected.filename
    if destination.exists():
        _validate_expected_file(destination, expected, require_no_partial_marker=False)
        if sha256_file(destination) != digest:
            raise RuntimeError(f"Immutable release collision at {destination}")
        return destination, digest
    shutil.move(str(staged), str(destination))
    _validate_expected_file(destination, expected, require_no_partial_marker=False)
    return destination, digest


def _manifest_raw_path(root: Path, raw_path: object) -> Path | None:
    if not isinstance(raw_path, str) or not raw_path:
        return None
    path = Path(raw_path)
    if not path.is_absolute():
        path = root / path
    try:
        path.resolve().relative_to((root / "data" / "raw").resolve())
    except ValueError:
        return None
    return path


def _revalidate_pinned_release(
    root: Path,
    role: str,
    expected: KaggleListingFile,
) -> tuple[Path, str] | None:
    """Reuse a pinned raw object only after listing, location, and hash checks."""
    try:
        manifest = read_json(root / "manifests" / "data_manifest.json")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(manifest, dict):
        return None
    for record in manifest.get("records", []):
        if not isinstance(record, dict) or record.get("role") != role:
            continue
        if record.get("bytes") != expected.byte_count:
            # The current listing differs; a fresh object is needed rather than
            # treating an old pinned release as the latest upstream version.
            continue
        path = _manifest_raw_path(root, record.get("path"))
        if path is None or path.name != expected.filename:
            continue
        expected_digest = record.get("sha256")
        if not isinstance(expected_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_digest):
            continue
        try:
            _validate_expected_file(path, expected, require_no_partial_marker=False)
        except ValueError as exc:
            raise RuntimeError(f"Pinned immutable release failed revalidation: {path}") from exc
        actual_digest = sha256_file(path)
        if actual_digest != expected_digest:
            raise RuntimeError(f"Pinned immutable release hash mismatch: {path}")
        if path.parent.name != f"release-{actual_digest[:16]}":
            raise RuntimeError(f"Pinned immutable release directory is inconsistent: {path}")
        return path, actual_digest
    return None


def _inspect_parquet(root: Path, path: Path, role: str) -> Path:
    output = root / "manifests" / f"schema_{role}.json"
    command = [
        sys.executable,
        "scripts/inspect_parquet.py",
        str(path),
        "--output",
        str(output),
        "--sha256",
    ]
    _run_checked(command, root, root / "runs" / "acquire-inspection.log")
    return output


def acquire_data(
    *,
    root: Path,
    config: dict[str, Any],
    config_path: Path,
    run: Any,
    cohort: str,
    regime: str,
) -> dict[str, Any]:
    """Pin the fresh official release and explicitly label non-training files."""
    log_dir = run.directory / "logs"
    kaggle = _kaggle_command(root)
    listing_text = _run_checked(
        kaggle
        + [
            "competitions",
            "files",
            config["competition"],
            "--page-size",
            "200",
            "-v",
        ],
        root,
        log_dir / "kaggle_files.log",
    )
    listing = parse_kaggle_listing(listing_text)
    expected_files = _required_listing_files(listing)
    listing_artifacts = _persist_listing_provenance(root, listing_text, listing)

    records: list[dict[str, Any]] = []
    artifacts: list[Path] = list(listing_artifacts)
    for filename, role in COMPETITION_FILE_ROLES.items():
        expected = expected_files[filename]
        prior = _revalidate_pinned_release(root, role, expected)
        if prior is None:
            staged = _ensure_competition_file(
                root, config["competition"], listing, expected, log_dir
            )
            raw, digest = _promote_immutable(root, staged, expected)
            acquisition_method = "downloaded_and_promoted_after_listing_validation"
        else:
            raw, digest = prior
            acquisition_method = "revalidated_existing_immutable_release"
        _validate_expected_file(raw, expected, require_no_partial_marker=False)
        record: dict[str, Any] = {
            "path": safe_relpath(raw, root),
            "source": f"kaggle competition {config['competition']} file {filename}",
            "source_url": f"https://www.kaggle.com/competitions/{config['competition']}/data",
            "download_utc": utc_now(),
            "upstream_version": (
                f"listing_sha256={listing.sha256}; creationDate={expected.creation_date or 'not-provided'}"
            ),
            "listing_sha256": listing.sha256,
            "listing_row": expected.manifest_row(),
            "listed_name": expected.filename,
            "listed_bytes": expected.byte_count,
            "bytes": raw.stat().st_size,
            "sha256": digest,
            "role": role,
            "acquisition_method": acquisition_method,
            "license_or_access": "competition access; verify rules separately",
            "scope": "full",
            "correction_status": (
                "current file listing; water-loss correction announced upstream but content not independently proven"
                if filename == "train.parquet"
                else "not-applicable"
            ),
        }
        if raw.suffix.lower() == ".parquet":
            schema, schema_digest, rows = parquet_schema_fingerprint(raw)
            role_name = "train" if filename == "train.parquet" else "test"
            schema_artifact = _inspect_parquet(root, raw, role_name)
            record.update(
                {
                    "schema_sha256": schema_digest,
                    "rows": rows,
                    "schema_fields": list(schema.names),
                    "schema_manifest": safe_relpath(schema_artifact, root),
                }
            )
            artifacts.append(schema_artifact)
        records.append(record)
    manifest = {
        "experiment_id": config["experiment_id"],
        "created_utc": utc_now(),
        "data_mode": "full_official_release",
        "listing": {
            "sha256": listing.sha256,
            "csv": safe_relpath(listing_artifacts[0], root),
            "current_csv": safe_relpath(listing_artifacts[1], root),
            "header": list(listing.header),
            "rows": [record.manifest_row() for _, record in sorted(listing.files.items())],
        },
        "records": records,
        "notes": [
            "The downloadable test.parquet is retained only for interface/schema inspection.",
            "No dummy-test row may be used as labeled validation or accuracy evidence.",
            "Full-network transfer occurred before any local row selection.",
            "Every promoted object matched exact name and byte count from the captured listing.",
            "A release listing and file hash cannot prove semantic correction status.",
        ],
    }
    destination = root / "manifests" / "data_manifest.json"
    atomic_json(destination, manifest)
    artifacts.append(destination)
    return {
        "artifacts": [str(path) for path in artifacts],
        "n_identities_attempted": None,
        "n_identities_scored": None,
        "summary": {
            "data_mode": "full_official_release",
            "listing_sha256": listing.sha256,
            "records": [{"role": r["role"], "bytes": r["bytes"]} for r in records],
        },
    }

def _train_record(root: Path) -> dict[str, Any]:
    from .util import read_json

    manifest = read_json(root / "manifests" / "data_manifest.json")
    if not manifest:
        raise RuntimeError("Missing data manifest; run the acquire stage first")
    for record in manifest.get("records", []):
        if record.get("role") == "official_labeled_training":
            return record
    raise RuntimeError("Data manifest has no labeled official training artifact")


def training_path(root: Path) -> Path:
    path = root / _train_record(root)["path"]
    if not path.is_file():
        raise RuntimeError(f"Training artifact listed in manifest is absent: {path}")
    return path


def _scalar(batch: Any, field: str | None, index: int) -> Any:
    if not field:
        return None
    position = batch.schema.get_field_index(field)
    if position < 0:
        return None
    return batch.column(position)[index].as_py()


def _as_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    return numeric if math.isfinite(numeric) else None


def _text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _normalised_source(value: Any) -> str:
    return _text(value) or "__missing_source__"


def _energy_values(value: Any) -> list[float]:
    if value is None:
        return []
    if isinstance(value, (int, float)):
        numeric = _as_float(value)
        return [numeric] if numeric is not None else []
    if isinstance(value, str):
        values = []
        for fragment in re.split(r"[,;/| ]+", value.strip("[]() ")):
            numeric = _as_float(fragment)
            if numeric is not None:
                values.append(numeric)
        return values
    if isinstance(value, dict):
        for key in ("values", "energy", "collision_energy", "ce"):
            if key in value:
                return _energy_values(value[key])
        return []
    try:
        values = []
        for item in value:
            numeric = _as_float(item)
            if numeric is not None:
                values.append(numeric)
        return values
    except TypeError:
        return []


def _sequence(value: Any) -> list[float] | None:
    if value is None:
        return None
    if isinstance(value, np.ndarray):
        value = value.tolist()
    if isinstance(value, (str, bytes, dict)):
        return None
    try:
        result = []
        for item in value:
            numeric = _as_float(item)
            if numeric is None:
                return None
            result.append(numeric)
        return result
    except TypeError:
        return None


def _peaks_from_value(value: Any) -> tuple[list[float] | None, list[float] | None]:
    """Handle a list-of-struct peak representation without guessing field names."""
    if value is None:
        return None, None
    if isinstance(value, dict):
        lookup = _lowered_lookup(value.keys())
        mz_key = _first_available(lookup, ("mz", "mzs", "mass", "masses", "fragment_mz"))
        int_key = _first_available(lookup, ("intensity", "intensities", "abundance", "peak_intensity"))
        return _sequence(value.get(mz_key)) if mz_key else None, _sequence(value.get(int_key)) if int_key else None
    if isinstance(value, (list, tuple)) and value and isinstance(value[0], dict):
        mzs, intensities = [], []
        for peak in value:
            lookup = _lowered_lookup(peak.keys())
            mz_key = _first_available(lookup, ("mz", "mass", "fragment_mz"))
            int_key = _first_available(lookup, ("intensity", "abundance", "peak_intensity"))
            if not mz_key or not int_key:
                return None, None
            mz = _as_float(peak.get(mz_key))
            intensity = _as_float(peak.get(int_key))
            if mz is None or intensity is None:
                return None, None
            mzs.append(mz)
            intensities.append(intensity)
        return mzs, intensities
    return None, None


def extract_peaks(batch: Any, columns: ColumnMap, index: int) -> tuple[list[float] | None, list[float] | None]:
    """Return parallel peak arrays or None values for an unsupported/missing row."""
    mzs = _sequence(_scalar(batch, columns.mz, index))
    intensities = _sequence(_scalar(batch, columns.intensity, index))
    if mzs is not None or intensities is not None:
        return mzs, intensities
    return _peaks_from_value(_scalar(batch, columns.peaks, index))


def peak_quality(mzs: list[float] | None, intensities: list[float] | None) -> tuple[float, dict[str, bool]]:
    flags = {
        "missing": mzs is None or intensities is None,
        "length_mismatch": False,
        "nonfinite": False,
        "nonpositive_mz": False,
        "negative_intensity": False,
        "empty": False,
        "all_zero": False,
        "unsorted": False,
        "duplicate_mz": False,
    }
    if flags["missing"]:
        return 0.0, flags
    if len(mzs) != len(intensities):
        flags["length_mismatch"] = True
        return 0.0, flags
    if not mzs:
        flags["empty"] = True
        return 0.0, flags
    mz = np.asarray(mzs, dtype=np.float64)
    intensity = np.asarray(intensities, dtype=np.float64)
    flags["nonfinite"] = not (np.isfinite(mz).all() and np.isfinite(intensity).all())
    flags["nonpositive_mz"] = bool(np.any(mz <= 0))
    flags["negative_intensity"] = bool(np.any(intensity < 0))
    flags["unsorted"] = bool(np.any(np.diff(mz) < 0))
    flags["duplicate_mz"] = len(np.unique(mz)) < len(mz)
    total = float(np.sum(np.clip(intensity, 0, None)))
    flags["all_zero"] = total <= 0
    if any(flags[key] for key in ("nonfinite", "nonpositive_mz", "negative_intensity", "all_zero")):
        return 0.0, flags
    probability = np.clip(intensity, 0, None) / total
    entropy = float(-np.sum(np.where(probability > 0, probability * np.log(probability), 0.0)))
    # Label-free usable-peak/entropy rule used only to choose a fixed primary view.
    return float(len(mz) + entropy), flags


def spectrum_content_hash(
    mzs: list[float] | None,
    intensities: list[float] | None,
    *,
    precursor_mz: float | None,
    adduct: str | None,
    polarity: str | None,
) -> str | None:
    if mzs is None or intensities is None or len(mzs) != len(intensities):
        return None
    pairs = sorted(
        (round(float(mz), 6), round(float(intensity), 8))
        for mz, intensity in zip(mzs, intensities)
        if math.isfinite(float(mz)) and math.isfinite(float(intensity))
    )
    payload = json.dumps(
        {"adduct": adduct, "polarity": polarity, "precursor_mz": precursor_mz, "peaks": pairs},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.blake2b(payload.encode("utf-8"), digest_size=16).hexdigest()


def _row_columns(columns: ColumnMap) -> list[str]:
    return sorted({value for value in columns.as_dict().values() if value is not None})


def _identity_mass(smiles: str) -> tuple[float | None, int | None, int | None, str | None]:
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors

        molecule = Chem.MolFromSmiles(smiles)
        if molecule is None:
            return None, None, None, "rdkit_failed"
        return (
            float(Descriptors.ExactMolWt(molecule)),
            int(molecule.GetNumAtoms()),
            int(molecule.GetNumBonds()),
            None,
        )
    except Exception as exc:
        return None, None, None, type(exc).__name__


def _write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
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


def _quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    return float(np.quantile(np.asarray(values, dtype=float), q))


def _build_overlap_rows(identity_state: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    membership: dict[str, set[str]] = defaultdict(set)
    for identity, state in identity_state.items():
        for source in state["sources"]:
            membership[source].add(identity)
    rows = []
    ordered_sources = sorted(membership)
    for left in ordered_sources:
        for right in ordered_sources:
            intersection = len(membership[left] & membership[right])
            rows.append(
                {
                    "source_left": left,
                    "source_right": right,
                    "intersection_identities": intersection,
                    "left_identities": len(membership[left]),
                    "right_identities": len(membership[right]),
                    "jaccard": (
                        intersection / len(membership[left] | membership[right])
                        if membership[left] | membership[right]
                        else 0.0
                    ),
                }
            )
    return rows



def _safe_json(value: Any) -> str | None:
    if value is None:
        return None
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    except (TypeError, ValueError):
        return str(value)


def _make_audit_figures(
    root: Path,
    inventory_rows: list[dict[str, Any]],
    overlap_rows: list[dict[str, Any]],
    ion_rows: list[dict[str, Any]],
    peak_flags: Counter[str],
) -> list[Path]:
    """Create a compact, nonredundant set of aggregate figures."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return []

    figure_dir = root / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    sources = [row["source"] for row in inventory_rows]
    if sources:
        def bar(values: list[float], label: str, title: str, filename: str) -> None:
            fig, axis = plt.subplots(figsize=(max(7, 0.6 * len(sources)), 4))
            axis.bar(range(len(sources)), values)
            axis.set_xticks(range(len(sources)), sources, rotation=45, ha="right")
            axis.set_ylabel(label)
            axis.set_title(title)
            fig.tight_layout()
            destination = figure_dir / filename
            fig.savefig(destination, dpi=160)
            plt.close(fig)
            paths.append(destination)

        bar([float(row["rows"]) for row in inventory_rows], "rows", "Spectra by source", "source_rows.png")
        bar(
            [float(row["unique_identities"]) for row in inventory_rows],
            "identities",
            "Scored identities by source",
            "source_identities.png",
        )
        bar(
            [float(row["merged_energy_rows"]) / max(1, float(row["rows"])) for row in inventory_rows],
            "fraction",
            "Merged-energy row prevalence",
            "merged_energy_prevalence.png",
        )
    if peak_flags:
        names, values = zip(*sorted(peak_flags.items()))
        fig, axis = plt.subplots(figsize=(max(7, 0.55 * len(names)), 4))
        axis.bar(range(len(names)), values)
        axis.set_xticks(range(len(names)), names, rotation=45, ha="right")
        axis.set_ylabel("rows flagged")
        axis.set_title("Peak validity diagnostics")
        fig.tight_layout()
        destination = figure_dir / "peak_validity.png"
        fig.savefig(destination, dpi=160)
        plt.close(fig)
        paths.append(destination)
    residuals = [row["median_abs_ppm"] for row in ion_rows if row.get("median_abs_ppm") is not None]
    labels = [f"{row['source']}:{row['adduct']}" for row in ion_rows if row.get("median_abs_ppm") is not None]
    if residuals:
        order = np.argsort(residuals)[-30:]
        fig, axis = plt.subplots(figsize=(10, 4))
        axis.bar(range(len(order)), np.asarray(residuals)[order])
        axis.set_xticks(range(len(order)), np.asarray(labels)[order], rotation=75, ha="right", fontsize=7)
        axis.set_ylabel("median absolute ppm")
        axis.set_title("Label-derived neutral-mass residual audit")
        fig.tight_layout()
        destination = figure_dir / "ion_residuals.png"
        fig.savefig(destination, dpi=160)
        plt.close(fig)
        paths.append(destination)
    if overlap_rows:
        ordered = sorted({row["source_left"] for row in overlap_rows})
        if 1 < len(ordered) <= 25:
            matrix = np.zeros((len(ordered), len(ordered)))
            offsets = {source: index for index, source in enumerate(ordered)}
            for row in overlap_rows:
                matrix[offsets[row["source_left"]], offsets[row["source_right"]]] = row[
                    "intersection_identities"
                ]
            fig, axis = plt.subplots(figsize=(max(5, len(ordered) * 0.8), max(4, len(ordered) * 0.7)))
            image = axis.imshow(matrix, cmap="viridis")
            axis.set_xticks(range(len(ordered)), ordered, rotation=45, ha="right")
            axis.set_yticks(range(len(ordered)), ordered)
            axis.set_title("Source identity overlap")
            fig.colorbar(image, ax=axis, label="intersection identities")
            fig.tight_layout()
            destination = figure_dir / "source_overlap.png"
            fig.savefig(destination, dpi=160)
            plt.close(fig)
            paths.append(destination)
    return paths


def audit_data(
    *,
    root: Path,
    config: dict[str, Any],
    config_path: Path,
    run: Any,
    cohort: str,
    regime: str,
) -> dict[str, Any]:
    """Stream the full labeled release into identity and row-metadata indexes."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    from .adducts import neutral_mass_from_precursor_mz
    from .normalization import normalizer_status

    record = _train_record(root)
    path = training_path(root)
    parquet = pq.ParquetFile(path)
    schema = parquet.schema_arrow
    columns = resolve_columns(schema)
    data_hash = str(record["sha256"])
    processed = root / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    row_metadata_path = processed / f"row_metadata-{data_hash[:16]}.parquet"
    identity_path = processed / f"identity_index-{data_hash[:16]}.parquet"
    output_schema = pa.schema(
        [
            pa.field("row_index", pa.uint64()),
            pa.field("row_key", pa.string()),
            pa.field("identity", pa.string()),
            pa.field("source", pa.string()),
            pa.field("adduct", pa.string()),
            pa.field("precursor_mz", pa.float64()),
            pa.field("polarity", pa.string()),
            pa.field("collision_energy_json", pa.string()),
            pa.field("acquisition", pa.string()),
            pa.field("group_key", pa.string()),
            pa.field("peak_count", pa.int32()),
            pa.field("quality", pa.float32()),
            pa.field("is_merged_energy", pa.bool_()),
            pa.field("content_hash", pa.string()),
            pa.field("metadata_hash", pa.string()),
        ]
    )
    writer = pq.ParquetWriter(row_metadata_path, output_schema, compression="zstd")
    cache = NormalizationCache(require_official_version=True)
    identity_state: dict[str, dict[str, Any]] = {}
    source_stats: dict[str, Counter[str]] = defaultdict(Counter)
    source_adducts: dict[str, Counter[str]] = defaultdict(Counter)
    peak_flags: Counter[str] = Counter()
    content_counts: Counter[str] = Counter()
    metadata_counts: Counter[str] = Counter()
    ion_residuals: dict[tuple[str, str], list[float]] = defaultdict(list)
    ion_errors: Counter[str] = Counter()
    row_offset = 0
    valid_rows = 0
    invalid_labels = 0
    columns_to_read = _row_columns(columns)

    try:
        for batch in parquet.iter_batches(
            batch_size=int(config["data"]["arrow_batch_rows"]), columns=columns_to_read
        ):
            output: dict[str, list[Any]] = {field.name: [] for field in output_schema}
            for local_index in range(batch.num_rows):
                absolute_index = row_offset + local_index
                raw_smiles = _text(_scalar(batch, columns.smiles, local_index))
                source = _normalised_source(_scalar(batch, columns.source, local_index))
                source_stats[source]["rows"] += 1
                if raw_smiles is None:
                    invalid_labels += 1
                    source_stats[source]["invalid_label_rows"] += 1
                    continue
                try:
                    normalized = cache.normalize(raw_smiles)
                    identity = normalized.inchikey14
                    canonical_smiles = normalized.canonical_tautomer_smiles
                except Exception:
                    invalid_labels += 1
                    source_stats[source]["invalid_label_rows"] += 1
                    continue
                valid_rows += 1
                source_stats[source]["valid_label_rows"] += 1
                formula = _text(_scalar(batch, columns.formula, local_index))
                state = identity_state.get(identity)
                if state is None:
                    mass, atoms, bonds, mass_error = _identity_mass(canonical_smiles)
                    state = {
                        "identity": identity,
                        "raw_smiles": raw_smiles,
                        "canonical_smiles": canonical_smiles,
                        "formula": formula,
                        "neutral_mass": mass,
                        "atom_count": atoms,
                        "bond_count": bonds,
                        "mass_error": mass_error,
                        "sources": set(),
                        "rows": 0,
                    }
                    identity_state[identity] = state
                state["sources"].add(source)
                state["rows"] += 1
                adduct = _text(_scalar(batch, columns.adduct, local_index))
                precursor_mz = _as_float(_scalar(batch, columns.precursor_mz, local_index))
                polarity = _text(_scalar(batch, columns.polarity, local_index))
                energy_raw = _scalar(batch, columns.collision_energy, local_index)
                energies = _energy_values(energy_raw)
                acquisition = _text(_scalar(batch, columns.acquisition, local_index))
                group_key = (
                    f"{source}|acquisition:{acquisition}"
                    if acquisition
                    else f"{source}|identity:{identity}"
                )
                mzs, intensities = extract_peaks(batch, columns, local_index)
                quality, flags = peak_quality(mzs, intensities)
                for name, flagged in flags.items():
                    if flagged:
                        peak_flags[name] += 1
                        source_stats[source][f"peak_{name}"] += 1
                peak_count = len(mzs) if mzs is not None else 0
                content_hash = spectrum_content_hash(
                    mzs,
                    intensities,
                    precursor_mz=precursor_mz,
                    adduct=adduct,
                    polarity=polarity,
                )
                if content_hash:
                    content_counts[content_hash] += 1
                metadata_payload = _safe_json(
                    {
                        "source": source,
                        "adduct": adduct,
                        "precursor_mz": precursor_mz,
                        "polarity": polarity,
                        "energy": energy_raw,
                    }
                )
                metadata_hash = hashlib.blake2b(
                    (metadata_payload or "").encode("utf-8"), digest_size=16
                ).hexdigest()
                metadata_counts[metadata_hash] += 1
                if adduct:
                    source_adducts[source][adduct] += 1
                if len(energies) > 1:
                    source_stats[source]["merged_energy_rows"] += 1
                if precursor_mz is not None and adduct and state["neutral_mass"] is not None:
                    try:
                        inferred = neutral_mass_from_precursor_mz(precursor_mz, adduct)
                        residual = inferred - float(state["neutral_mass"])
                        ppm = residual / float(state["neutral_mass"]) * 1_000_000
                        ion_residuals[(source, adduct)].append(ppm)
                    except Exception as exc:
                        ion_errors[f"{type(exc).__name__}:{adduct}"] += 1

                output["row_index"].append(absolute_index)
                output["row_key"].append(f"{data_hash[:16]}:{absolute_index}")
                output["identity"].append(identity)
                output["source"].append(source)
                output["adduct"].append(adduct)
                output["precursor_mz"].append(precursor_mz)
                output["polarity"].append(polarity)
                output["collision_energy_json"].append(_safe_json(energy_raw))
                output["acquisition"].append(acquisition)
                output["group_key"].append(group_key)
                output["peak_count"].append(peak_count)
                output["quality"].append(quality)
                output["is_merged_energy"].append(len(energies) > 1)
                output["content_hash"].append(content_hash)
                output["metadata_hash"].append(metadata_hash)
            if output["row_index"]:
                writer.write_table(pa.Table.from_pydict(output, schema=output_schema))
            row_offset += batch.num_rows
    finally:
        writer.close()

    identity_rows: list[dict[str, Any]] = []
    for state in identity_state.values():
        identity_rows.append(
            {
                "identity": state["identity"],
                "raw_smiles": state["raw_smiles"],
                "canonical_tautomer_smiles": state["canonical_smiles"],
                "formula": state["formula"],
                "neutral_mass": state["neutral_mass"],
                "atom_count": state["atom_count"],
                "bond_count": state["bond_count"],
                "mass_error": state["mass_error"],
                "sources_json": json.dumps(sorted(state["sources"])),
                "source_count": len(state["sources"]),
                "rows": state["rows"],
            }
        )
    pq.write_table(pa.Table.from_pylist(identity_rows), identity_path, compression="zstd")

    identities_by_source: dict[str, set[str]] = defaultdict(set)
    formulas_by_source: dict[str, set[str]] = defaultdict(set)
    for identity, state in identity_state.items():
        for source in state["sources"]:
            identities_by_source[source].add(identity)
            if state["formula"]:
                formulas_by_source[source].add(str(state["formula"]))
    inventory_rows: list[dict[str, Any]] = []
    for source in sorted(source_stats):
        stats = source_stats[source]
        inventory_rows.append(
            {
                "producing_run_id": run.run_id,
                "source": source,
                "rows": stats["rows"],
                "valid_labeled_rows": stats["valid_label_rows"],
                "invalid_labeled_rows": stats["invalid_label_rows"],
                "unique_identities": len(identities_by_source[source]),
                "unique_formulas": len(formulas_by_source[source]),
                "spectra_per_identity": stats["valid_label_rows"] / max(1, len(identities_by_source[source])),
                "merged_energy_rows": stats["merged_energy_rows"],
                "adduct_categories": len(source_adducts[source]),
            }
        )
    overlap_rows = _build_overlap_rows(identity_state)
    ion_rows: list[dict[str, Any]] = []
    for (source, adduct), ppm_values in sorted(ion_residuals.items()):
        absolute = [abs(value) for value in ppm_values]
        ion_rows.append(
            {
                "producing_run_id": run.run_id,
                "source": source,
                "adduct": adduct,
                "n": len(ppm_values),
                "median_signed_ppm": _quantile(ppm_values, 0.5),
                "median_abs_ppm": _quantile(absolute, 0.5),
                "p95_abs_ppm": _quantile(absolute, 0.95),
                "p99_abs_ppm": _quantile(absolute, 0.99),
                "within_10ppm_fraction": sum(value <= 10 for value in absolute) / max(1, len(absolute)),
                "note": "label-derived audit only; not an inference feature",
            }
        )
    table_dir = root / "tables"
    inventory_path = table_dir / "data_inventory.csv"
    overlap_path = table_dir / "overlap.csv"
    ion_path = table_dir / "ion_audit.csv"
    peak_path = table_dir / "peak_audit.csv"
    _write_csv(inventory_path, inventory_rows, list(inventory_rows[0]) if inventory_rows else ["source"])
    _write_csv(
        overlap_path,
        overlap_rows,
        list(overlap_rows[0]) if overlap_rows else ["source_left", "source_right"],
    )
    _write_csv(ion_path, ion_rows, list(ion_rows[0]) if ion_rows else ["source", "adduct", "n"])
    _write_csv(
        peak_path,
        [
            {"producing_run_id": run.run_id, "flag": flag, "rows": count}
            for flag, count in sorted(peak_flags.items())
        ],
        ["producing_run_id", "flag", "rows"],
    )
    figures = _make_audit_figures(root, inventory_rows, overlap_rows, ion_rows, peak_flags)
    audit_manifest = root / "manifests" / "audit_manifest.json"
    atomic_json(
        audit_manifest,
        {
            "created_utc": utc_now(),
            "producing_run_id": run.run_id,
            "training_sha256": data_hash,
            "rows_scanned": row_offset,
            "valid_labeled_rows": valid_rows,
            "invalid_labeled_rows": invalid_labels,
            "unique_scored_identities": len(identity_state),
            "columns": columns.as_dict(),
            "grouping": (
                "within-source acquisition_id when present; otherwise source-by-identity pseudo-groups"
            ),
            "identity_index": safe_relpath(identity_path, root),
            "row_metadata": safe_relpath(row_metadata_path, root),
            "normalizer": normalizer_status(),
            "peak_flags": dict(peak_flags),
            "duplicate_content_hashes": sum(count > 1 for count in content_counts.values()),
            "duplicate_metadata_tuples": sum(count > 1 for count in metadata_counts.values()),
            "ion_parse_errors": dict(ion_errors),
            "notes": [
                "Exact content hashes include precursor/adduct/polarity and canonicalized peak pairs.",
                "Metadata tuple repeats are a separate diagnostic, not evidence of copied scans.",
                "No input to later deployment-style prediction includes label-derived formula or residual fields.",
            ],
        },
    )
    artifacts = [
        inventory_path,
        overlap_path,
        ion_path,
        peak_path,
        audit_manifest,
        *figures,
    ]
    return {
        "artifacts": [str(path) for path in artifacts],
        "n_identities_attempted": len(identity_state) + invalid_labels,
        "n_identities_scored": len(identity_state),
        "summary": {
            "rows_scanned": row_offset,
            "valid_labeled_rows": valid_rows,
            "invalid_labeled_rows": invalid_labels,
            "unique_scored_identities": len(identity_state),
            "identity_index": safe_relpath(identity_path, root),
        },
    }



def _stable_rank(seed: int, *parts: str) -> str:
    payload = "|".join([str(seed), *parts]).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _mass_bin(value: float | None) -> str:
    if value is None or not math.isfinite(value):
        return "unknown"
    lower = int(math.floor(value / 100.0) * 100)
    return f"{lower:04d}-{lower + 100:04d}"


def _is_np_source(source: str) -> bool:
    lowered = source.lower()
    return any(token in lowered for token in ("natural", "nplib", "npl", "_np", "-np", "np_"))


def _stratified_take(
    records: list[dict[str, Any]], count: int, seed: int, label: str
) -> list[dict[str, Any]]:
    """Round-robin deterministic sampling keeps rare observed strata represented."""
    buckets: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        bucket = (
            str(record["query_source"]),
            str(record["mass_bin"]),
            str(record["polarity"]),
            str(record["view_bin"]),
        )
        buckets[bucket].append(record)
    for bucket, values in buckets.items():
        values.sort(key=lambda row: _stable_rank(seed, label, bucket[0], row["identity"]))
    selected: list[dict[str, Any]] = []
    positions = {bucket: 0 for bucket in buckets}
    ordered = sorted(buckets)
    while len(selected) < min(count, len(records)):
        advanced = False
        for bucket in ordered:
            position = positions[bucket]
            if position >= len(buckets[bucket]):
                continue
            selected.append(buckets[bucket][position])
            positions[bucket] += 1
            advanced = True
            if len(selected) >= count:
                break
        if not advanced:
            break
    return selected


def _read_identity_rows(path: Path) -> list[dict[str, Any]]:
    import pyarrow.parquet as pq

    return pq.read_table(path).to_pylist()


def _read_selected_metadata(
    row_metadata_path: Path, pairs: set[tuple[str, str]]
) -> dict[tuple[str, str], list[dict[str, Any]]]:
    import pyarrow.parquet as pq

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    parquet = pq.ParquetFile(row_metadata_path)
    columns = [
        "row_index",
        "identity",
        "source",
        "polarity",
        "group_key",
        "quality",
        "is_merged_energy",
        "collision_energy_json",
    ]
    for batch in parquet.iter_batches(batch_size=65536, columns=columns):
        for row in batch.to_pylist():
            key = (row["identity"], row["source"])
            if key in pairs:
                grouped[key].append(row)
    return grouped


def _choose_query_group(rows: list[dict[str, Any]], max_views: int) -> tuple[str, list[dict[str, Any]], int]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[row["group_key"]].append(row)
    if not groups:
        raise ValueError("Cannot choose a query group from no rows")
    chosen_key = sorted(
        groups,
        key=lambda key: (
            -len(groups[key]),
            _stable_rank(0, "group", key),
        ),
    )[0]
    candidates = sorted(
        groups[chosen_key],
        key=lambda row: (-float(row["quality"] or 0), int(row["row_index"])),
    )
    return chosen_key, candidates[:max_views], len(candidates)


def build_splits(
    *,
    root: Path,
    config: dict[str, Any],
    config_path: Path,
    run: Any,
    cohort: str,
    regime: str,
) -> dict[str, Any]:
    """Freeze identity-level cohorts and source-aware R1/R2/R3 exclusions."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    from .util import read_json

    audit = read_json(root / "manifests" / "audit_manifest.json")
    if not audit:
        raise RuntimeError("Missing audit manifest; run the audit stage first")
    identity_path = root / audit["identity_index"]
    row_metadata_path = root / audit["row_metadata"]
    identities = _read_identity_rows(identity_path)
    seed = int(config["seed"])

    # Construct provisional source membership before observed metadata strata are applied.
    usable: list[dict[str, Any]] = []
    for row in identities:
        sources = json.loads(row["sources_json"])
        if not sources:
            continue
        query_source = sorted(
            sources, key=lambda source: _stable_rank(seed, "query-source", row["identity"], source)
        )[0]
        usable.append(
            {
                "identity": row["identity"],
                "query_source": query_source,
                "sources": sources,
                "neutral_mass": row["neutral_mass"],
                "mass_bin": _mass_bin(row["neutral_mass"]),
                "is_np": any(_is_np_source(source) for source in sources),
                "polarity": "unresolved-before-row-selection",
                "view_bin": "unresolved-before-row-selection",
            }
        )

    # Apply observed source, polarity, and group-view strata before sampling.
    pair_summary = _metadata_pair_summary(row_metadata_path)
    observed_usable: list[dict[str, Any]] = []
    for candidate in usable:
        available_sources = [
            source
            for source in candidate["sources"]
            if (candidate["identity"], source) in pair_summary
        ]
        if not available_sources:
            continue
        selected_source = sorted(
            available_sources,
            key=lambda source: (
                -int(pair_summary[(candidate["identity"], source)]["rows"]),
                _stable_rank(seed, "query-source", candidate["identity"], source),
            ),
        )[0]
        observed = pair_summary[(candidate["identity"], selected_source)]
        polarity_counts = observed["polarities"]
        selected_polarity = sorted(
            polarity_counts, key=lambda value: (-polarity_counts[value], value)
        )[0]
        max_group_views = max(observed["groups"].values()) if observed["groups"] else observed["rows"]
        selected_view_bin = (
            "1" if max_group_views == 1 else "2-4" if max_group_views <= 4
            else "5-16" if max_group_views <= 16 else "17+"
        )
        observed_usable.append(
            {
                **candidate,
                "query_source": selected_source,
                "polarity": selected_polarity,
                "view_bin": selected_view_bin,
            }
        )
    usable = observed_usable
    if not usable:
        raise RuntimeError("No valid identities available after audit")

    # Choose bridge first so broad cohorts can be explicitly disjoint.
    bridge_candidates = [row for row in usable if row["is_np"]]
    bridge_target_total = min(256, len(bridge_candidates))
    bridge_development = _stratified_take(
        bridge_candidates, bridge_target_total // 2, seed, "bridge-development"
    )
    bridge_selected_ids = {row["identity"] for row in bridge_development}
    bridge_remaining = [
        row for row in bridge_candidates if row["identity"] not in bridge_selected_ids
    ]
    bridge_confirmation = _stratified_take(
        bridge_remaining,
        bridge_target_total - len(bridge_development),
        seed,
        "bridge-confirmation",
    )
    bridge_selected_ids.update(row["identity"] for row in bridge_confirmation)

    broad_candidates = [row for row in usable if row["identity"] not in bridge_selected_ids]
    development = _stratified_take(
        broad_candidates, int(config["cohorts"]["broad_development_target"]), seed, "development"
    )
    development_ids = {row["identity"] for row in development}
    confirmation = _stratified_take(
        [row for row in broad_candidates if row["identity"] not in development_ids],
        int(config["cohorts"]["broad_confirmation_target"]),
        seed,
        "confirmation",
    )
    confirmation_ids = {row["identity"] for row in confirmation}
    smoke = _stratified_take(
        development, int(config["cohorts"]["smoke_from_development"]), seed, "smoke"
    )
    smoke_ids = {row["identity"] for row in smoke}

    cohort_sets = {
        "development": development_ids,
        "confirmation": confirmation_ids,
        "bridge_development": {row["identity"] for row in bridge_development},
        "bridge_confirmation": {row["identity"] for row in bridge_confirmation},
    }
    names = list(cohort_sets)
    for position, left in enumerate(names):
        for right in names[position + 1 :]:
            overlap = cohort_sets[left] & cohort_sets[right]
            if overlap:
                raise AssertionError(f"Cohort identity overlap: {left}/{right} has {len(overlap)} identities")

    selected_records: list[dict[str, Any]] = []
    for cohort_name, records in (
        ("development", development),
        ("confirmation", confirmation),
        ("bridge_development", bridge_development),
        ("bridge_confirmation", bridge_confirmation),
    ):
        for row in records:
            selected_records.append({**row, "cohort": cohort_name, "is_smoke": row["identity"] in smoke_ids})
    pairs = {(row["identity"], row["query_source"]) for row in selected_records}
    rows_by_pair = _read_selected_metadata(row_metadata_path, pairs)
    selected_spectra: list[dict[str, Any]] = []
    split_rows: list[dict[str, Any]] = []
    max_views = int(config["data"]["max_query_views"])
    for row in selected_records:
        pair = (row["identity"], row["query_source"])
        observed = rows_by_pair.get(pair, [])
        if not observed:
            # This should be impossible given query-source selection from source membership.
            raise AssertionError(f"No observed rows for selected identity/source {pair}")
        group_key, retained, views_before_cap = _choose_query_group(observed, max_views)
        polarities = Counter(str(value.get("polarity") or "__missing__") for value in retained)
        polarity = sorted(polarities, key=lambda key: (-polarities[key], key))[0]
        is_multiview = len(retained) >= 2
        has_merged = any(bool(value["is_merged_energy"]) for value in retained)
        has_singleton = any(not bool(value["is_merged_energy"]) for value in retained)
        split_rows.append(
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
                "views_before_cap": views_before_cap,
                "views_retained": len(retained),
                "is_multiview": is_multiview,
                "has_singleton_energy": has_singleton,
                "has_merged_energy": has_merged,
            }
        )
        for rank, spectrum in enumerate(retained):
            selected_spectra.append(
                {
                    "identity": row["identity"],
                    "cohort": row["cohort"],
                    "query_source": row["query_source"],
                    "query_group_key": group_key,
                    "row_index": spectrum["row_index"],
                    "view_rank": rank,
                    "quality": spectrum["quality"],
                    "is_merged_energy": spectrum["is_merged_energy"],
                    "collision_energy_json": spectrum["collision_energy_json"],
                }
            )

    processed = root / "data" / "processed"
    split_path = processed / f"split_assignments-{audit['training_sha256'][:16]}.parquet"
    spectra_path = processed / f"query_spectra-{audit['training_sha256'][:16]}.parquet"
    pq.write_table(pa.Table.from_pylist(split_rows), split_path, compression="zstd")
    pq.write_table(pa.Table.from_pylist(selected_spectra), spectra_path, compression="zstd")
    r2_exclusions = sorted(development_ids | confirmation_ids | cohort_sets["bridge_development"] | cohort_sets["bridge_confirmation"])
    r2_path = processed / f"r2_excluded_identities-{audit['training_sha256'][:16]}.parquet"
    pq.write_table(pa.Table.from_pydict({"identity": r2_exclusions}), r2_path, compression="zstd")

    aggregate_rows = []
    for name, identities_in_cohort in {
        **cohort_sets,
        "smoke": smoke_ids,
    }.items():
        relevant = [row for row in split_rows if row["identity"] in identities_in_cohort]
        aggregate_rows.append(
            {
                "producing_run_id": run.run_id,
                "cohort": name,
                "identities": len(identities_in_cohort),
                "query_groups": len(relevant),
                "multiview_groups": sum(row["is_multiview"] for row in relevant),
                "groups_with_merged": sum(row["has_merged_energy"] for row in relevant),
                "groups_with_singleton": sum(row["has_singleton_energy"] for row in relevant),
                "median_views_retained": _quantile(
                    [float(row["views_retained"]) for row in relevant], 0.5
                ),
            }
        )
    split_counts_path = root / "tables" / "split_counts.csv"
    _write_csv(
        split_counts_path,
        aggregate_rows,
        list(aggregate_rows[0]) if aggregate_rows else ["cohort", "identities"],
    )
    source_exclusions: Counter[str] = Counter()
    for row in split_rows:
        source_exclusions[row["query_source"]] += 1
    exclusion_path = root / "tables" / "exclusion_audit.csv"
    _write_csv(
        exclusion_path,
        [
            {
                "producing_run_id": run.run_id,
                "query_source": source,
                "R2_excluded_query_identities": count,
                "rule": "all development/confirmation selected identities excluded from spectral assets",
            }
            for source, count in sorted(source_exclusions.items())
        ],
        ["producing_run_id", "query_source", "R2_excluded_query_identities", "rule"],
    )
    manifest_path = root / "manifests" / "splits_manifest.json"
    atomic_json(
        manifest_path,
        {
            "created_utc": utc_now(),
            "producing_run_id": run.run_id,
            "training_sha256": audit["training_sha256"],
            "normalizer": audit["normalizer"],
            "seed": seed,
            "selection_algorithm": "deterministic SHA-256 rank with round-robin observed strata",
            "query_grouping": audit["grouping"],
            "row_assignment_path": safe_relpath(split_path, root),
            "row_assignment_sha256": sha256_file(split_path),
            "query_spectra_path": safe_relpath(spectra_path, root),
            "query_spectra_sha256": sha256_file(spectra_path),
            "r2_exclusions_path": safe_relpath(r2_path, root),
            "r2_exclusions_sha256": sha256_file(r2_path),
            "actual_counts": {row["cohort"]: row["identities"] for row in aggregate_rows},
            "disjointness_checked": True,
            "r2_rule": (
                "all selected development and confirmation identities are excluded from spectral "
                "indexes, analogue sets, fitting, and derived spectral caches"
            ),
            "r3_rule": "R2 plus selected query identity removal from source-aware candidate pools",
            "candidate_pool_rule": (
                "P0 snapshots structures from sources other than each held-out query source before "
                "R2 spectral exclusions; it never injects query labels"
            ),
            "notes": [
                "Bridge NP membership uses a documented source-name heuristic and is reported separately.",
                "Smoke identities are a subset of development, not a separate confirmation cohort.",
            ],
        },
    )
    return {
        "artifacts": [str(split_counts_path), str(exclusion_path), str(manifest_path)],
        "n_identities_attempted": len(usable),
        "n_identities_scored": len(split_rows),
        "summary": {
            "development": len(development_ids),
            "confirmation": len(confirmation_ids),
            "smoke": len(smoke_ids),
            "bridge_development": len(cohort_sets["bridge_development"]),
            "bridge_confirmation": len(cohort_sets["bridge_confirmation"]),
        },
    }

def _metadata_pair_summary(row_metadata_path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    """Aggregate observed source/polarity/view strata without touching raw peaks."""
    import pyarrow.parquet as pq

    summary: dict[tuple[str, str], dict[str, Any]] = {}
    parquet = pq.ParquetFile(row_metadata_path)
    for batch in parquet.iter_batches(
        batch_size=65536, columns=["identity", "source", "polarity", "group_key"]
    ):
        for row in batch.to_pylist():
            key = (row["identity"], row["source"])
            state = summary.setdefault(key, {"rows": 0, "polarities": Counter(), "groups": Counter()})
            state["rows"] += 1
            state["polarities"][str(row["polarity"] or "__missing__")] += 1
            state["groups"][str(row["group_key"])] += 1
    return summary
