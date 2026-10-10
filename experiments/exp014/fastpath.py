"""Library-independent visible-fixture detection for quota-saving Kaggle commits.

EXP014 A-TRAIN (and B/C) took the full path on Kaggle because the guard hashed
`exp012_competition/test.parquet`, a file the notebook itself re-serialises with
`DataFrame.to_parquet`. Parquet bytes embed the pandas schema metadata and the
parquet-cpp-arrow version, so the same 400 molecules hashed three ways:
local 22a25631, Kaggle py3.12 4f3ff5e0, Kaggle py3.13 2d6d0978.

This module fingerprints the *mounted source* instead:

- `source_test_sha256` / `source_sample_sha256`: raw bytes of the competition
  files as mounted (never re-serialised). Kaggle serves the same bytes as
  `kaggle competitions download` (verified 2026-10-10).
- `content_sha256`: an explicit canonical hash of the decoded rows, so a
  re-encoded but identical fixture still matches. No library bytes in it.
- `molecule_ids_sha256`: sha256 of the compact JSON of the sample-submission IDs.

The fast path may only *detect* the fixture; hidden data cannot match any of
these. It never selects a prediction by test identity.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Any, Mapping

RERUN_ENV = "KAGGLE_IS_COMPETITION_RERUN"
FORCE_FULL_ENV = "EXP014_FORCE_FULL"


def file_sha256(path: Any) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def molecule_ids_sha256(ids: list[str]) -> str:
    return hashlib.sha256(json.dumps(list(ids), separators=(",", ":")).encode()).hexdigest()


def _field_bytes(value: Any) -> bytes:
    """Canonical bytes for one cell, independent of pandas/pyarrow versions."""
    if value is None:
        return b"N"
    if isinstance(value, (str, bytes)):
        raw = value.encode() if isinstance(value, str) else value
        return b"S" + struct.pack("<Q", len(raw)) + raw
    if isinstance(value, bool):
        return b"B1" if value else b"B0"
    if hasattr(value, "tolist") and not isinstance(value, (int, float)):
        value = value.tolist()
    if isinstance(value, (list, tuple)):
        return b"L" + struct.pack("<Q", len(value)) + b"".join(_field_bytes(item) for item in value)
    if isinstance(value, (int, float)) or hasattr(value, "__float__"):
        number = float(value)
        if math.isnan(number):
            return b"F" + b"nan"
        return b"F" + struct.pack("<d", number)
    raise TypeError(f"unsupported fixture cell type: {type(value).__name__}")


def content_sha256(frame: Any) -> str:
    """Hash the decoded rows (sorted by molecule_id, spectrum_id) column by column."""
    ordered = frame.sort_values(["molecule_id", "spectrum_id"], kind="mergesort")
    digest = hashlib.sha256()
    columns = sorted(str(name) for name in ordered.columns)
    digest.update(json.dumps(columns, separators=(",", ":")).encode())
    digest.update(struct.pack("<Q", len(ordered)))
    for name in columns:
        digest.update(b"C" + name.encode() + b"\0")
        for value in ordered[name].tolist():
            digest.update(_field_bytes(value))
    return digest.hexdigest()


def _safely(call) -> str:
    """Never raise: an observation that cannot be computed can never match the fixture."""
    try:
        return call()
    except Exception as error:  # noqa: BLE001 - fail closed to the full path
        return f"error:{type(error).__name__}"


def observe(source_test: Path, source_sample: Path, frame: Any, ids: list[str]) -> dict[str, str]:
    return {
        "source_test_sha256": _safely(lambda: file_sha256(source_test)),
        "source_sample_sha256": _safely(lambda: file_sha256(source_sample)),
        "content_sha256": _safely(lambda: content_sha256(frame)),
        "molecule_ids_sha256": _safely(lambda: molecule_ids_sha256(ids)),
    }


def decide_fast_commit(
    environ: Mapping[str, str], observed: Mapping[str, str], expected: Mapping[str, str]
) -> dict[str, Any]:
    """Fast only when this is not a rerun, not forced full, and the input is the fixture.

    Input identity needs the molecule-ID hash plus either the raw source bytes
    (test and sample) or the decoded content to match. Anything else, including an
    altered fixture or a competition rerun, selects the full champion path.
    """
    rerun = RERUN_ENV in environ
    forced = environ.get(FORCE_FULL_ENV) == "1"
    ids_ok = observed.get("molecule_ids_sha256") == expected["molecule_ids_sha256"]
    bytes_ok = (
        observed.get("source_test_sha256") == expected["source_test_sha256"]
        and observed.get("source_sample_sha256") == expected["source_sample_sha256"]
    )
    content_ok = observed.get("content_sha256") == expected["content_sha256"]
    fast = (not rerun) and (not forced) and ids_ok and (bytes_ok or content_ok)
    return {
        "fast": bool(fast),
        "rerun_env_present": rerun,
        "force_full": forced,
        "checks": {"molecule_ids": ids_ok, "source_bytes": bytes_ok, "content": content_ok},
        "observed": dict(observed),
    }
