"""Data acquisition, schema resolution, audit, and split construction.

The code deliberately discovers the actual Arrow schema before assigning
competition meanings.  It does not treat the dummy test file as labels.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator

import numpy as np

from .normalization import NormalizationCache, normalize_smiles
from .util import atomic_json, atomic_text, safe_relpath, sha256_file, utc_now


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
    precursor_mz: str | None
    mz: str | None
    intensity: str | None
    peaks: str | None
    collision_energy: str | None
    polarity: str | None
    acquisition: str | None
    formula: str | None
    identifier: str | None

    def as_dict(self) -> dict[str, str | None]:
        return {
            field: getattr(self, field)
            for field in (
                "smiles",
                "source",
                "adduct",
                "precursor_mz",
                "mz",
                "intensity",
                "peaks",
                "collision_energy",
                "polarity",
                "acquisition",
                "formula",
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
        adduct=_first_available(lookup, ("adduct_orig", "adduct", "ion_adduct", "precursor_type")),
        precursor_mz=_first_available(
            lookup, ("precursor_mz", "precursor_mz_value", "precursor", "parent_mz")
        ),
        mz=_first_available(lookup, ("mz", "mzs", "peak_mz", "fragment_mz", "masses")),
        intensity=_first_available(
            lookup, ("intensity", "intensities", "peak_intensity", "fragment_intensity", "abundance")
        ),
        peaks=peaks,
        collision_energy=_first_available(
            lookup, ("collision_energy", "collision_energies", "ce", "energy", "nce")
        ),
        polarity=_first_available(lookup, ("polarity", "ion_mode", "mode")),
        acquisition=_first_available(
            lookup, ("acquisition_id", "sample_id", "group_id", "molecule_id", "compound_id")
        ),
        formula=_first_available(lookup, ("molecular_formula", "formula", "formulae")),
        identifier=_first_available(lookup, ("spectrum_id", "row_id", "id", "uuid")),
    )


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


def _safe_staging_directory(root: Path) -> Path:
    timestamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = root / "data" / "downloads" / f"staging_{timestamp}"
    destination.mkdir(parents=True, exist_ok=False)
    return destination


def _complete_staged_file(root: Path, filename: str) -> Path | None:
    candidates = sorted((root / "data" / "downloads").glob(f"staging_*/{filename}"))
    for candidate in reversed(candidates):
        partial = candidate.with_suffix(candidate.suffix + ".kaggle-partial")
        if candidate.is_file() and candidate.stat().st_size > 0 and not partial.exists():
            return candidate
    return None


def _ensure_competition_file(
    root: Path, filename: str, listing: str, log_dir: Path
) -> Path:
    existing = _complete_staged_file(root, filename)
    if existing:
        return existing
    staging = _safe_staging_directory(root)
    command = _kaggle_command(root) + [
        "competitions",
        "download",
        "enveda-CASMI26-molecule-id-mass-spectra",
        "-f",
        filename,
        "-p",
        str(staging),
    ]
    _run_checked(command, root, log_dir / f"download_{filename}.log")
    expected = staging / filename
    if not expected.is_file():
        files = sorted(path.name for path in staging.iterdir())
        raise RuntimeError(f"Expected {filename} after download; observed staging files: {files}")
    return expected


def _promote_immutable(root: Path, staged: Path, filename: str, digest: str) -> Path:
    release = root / "data" / "raw" / f"release-{digest[:16]}"
    release.mkdir(parents=True, exist_ok=True)
    destination = release / filename
    if destination.exists():
        if sha256_file(destination) != digest:
            raise RuntimeError(f"Immutable release collision at {destination}")
        return destination
    shutil.move(str(staged), str(destination))
    return destination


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
    listing = _run_checked(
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
    # The listing has no credential material; retain it as compact source provenance.
    listing_path = root / "manifests" / "kaggle_files.txt"
    atomic_text(listing_path, listing)
    missing = [name for name in COMPETITION_FILE_ROLES if name not in listing]
    if missing:
        raise RuntimeError(
            "Current listing lacks expected official interface/training files: " + ", ".join(missing)
        )

    records: list[dict[str, Any]] = []
    artifacts: list[Path] = [listing_path]
    for filename, role in COMPETITION_FILE_ROLES.items():
        staged = _ensure_competition_file(root, filename, listing, log_dir)
        digest = sha256_file(staged)
        raw = _promote_immutable(root, staged, filename, digest)
        record: dict[str, Any] = {
            "path": safe_relpath(raw, root),
            "source": f"kaggle competition {config['competition']} file {filename}",
            "source_url": f"https://www.kaggle.com/competitions/{config['competition']}/data",
            "download_utc": utc_now(),
            "upstream_version": "listing timestamp captured in manifests/kaggle_files.txt",
            "bytes": raw.stat().st_size,
            "sha256": digest,
            "role": role,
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
        "records": records,
        "notes": [
            "The downloadable test.parquet is retained only for interface/schema inspection.",
            "No dummy-test row may be used as labeled validation or accuracy evidence.",
            "Full-network transfer occurred before any local row selection.",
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
            "records": [{"role": r["role"], "bytes": r["bytes"]} for r in records],
        },
    }
