"""Small, dependency-light provenance and atomic-output helpers."""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import os
import platform
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_text(value: str) -> str:
    return sha256_bytes(value.encode("utf-8"))


def sha256_file(path: Path, block_bytes: int = 8 * 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(block_bytes), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_optional_file(path: Path | None) -> str | None:
    return sha256_file(path) if path is not None and path.is_file() else None


def atomic_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
    ) as stream:
        stream.write(content)
        temporary = Path(stream.name)
    temporary.replace(path)


def atomic_json(path: Path, value: Any) -> None:
    atomic_text(path, json.dumps(value, indent=2, sort_keys=True, default=str) + "\n")


def read_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def git_head(root: Path) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def git_diff_hash(root: Path) -> str | None:
    try:
        diff = subprocess.check_output(["git", "diff", "--binary"], cwd=root)
    except (OSError, subprocess.CalledProcessError):
        return None
    return sha256_bytes(diff) if diff else None


def config_hash(config_path: Path) -> str:
    return sha256_file(config_path)


def manifest_hash(path: Path) -> str | None:
    return sha256_optional_file(path)


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    """Append one JSON record with a single atomic OS write where possible."""
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (canonical_json(record) + "\n").encode("utf-8")
    descriptor = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
    try:
        os.write(descriptor, encoded)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def resource_snapshot() -> dict[str, Any]:
    snapshot: dict[str, Any] = {
        "platform": platform.platform(),
        "pid": os.getpid(),
        "peak_rss_gib": None,
        "peak_gpu_memory_gib": None,
    }
    try:
        import resource

        # Linux ru_maxrss is KiB; only Linux is a supported execution target here.
        snapshot["peak_rss_gib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2
    except (ImportError, OSError, AttributeError):
        pass
    return snapshot


def safe_relpath(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path.resolve())


@dataclass
class StageRun:
    """Append-only ledger record plus isolated run-directory metadata."""

    root: Path
    stage: str
    config_path: Path
    command: str
    cohort: str = "not-applicable"
    regime: str = "not-applicable"
    normalizer_version: str = "unresolved"
    asset_manifest: Path | None = None
    split_manifest: Path | None = None
    data_manifest: Path | None = None

    def __post_init__(self) -> None:
        token = f"{self.stage}-{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"
        self.run_id = token
        self.directory = self.root / "runs" / token
        self.started_monotonic = time.monotonic()
        self._terminal = False
        self.seed: int | None = None

    def _record(self, event: str, **extra: Any) -> dict[str, Any]:
        record: dict[str, Any] = {
            "run_id": self.run_id,
            "event": event,
            "timestamp_utc": utc_now(),
            "stage": self.stage,
            "code_commit": git_head(self.root),
            "dirty_diff_sha256": git_diff_hash(self.root),
            "config_sha256": config_hash(self.config_path),
            "data_manifest_sha256": manifest_hash(self.data_manifest),
            "split_manifest_sha256": manifest_hash(self.split_manifest),
            "normalizer_version": self.normalizer_version,
            "asset_manifest_sha256": manifest_hash(self.asset_manifest),
            "seed": self.seed,
            "command": self.command,
            "cohort": self.cohort,
            "regime": self.regime,
            "output_directory": safe_relpath(self.directory, self.root),
            "elapsed_seconds": None,
            "gpu_hours_allocated": None,
            "peak_rss_gib": None,
            "peak_gpu_memory_gib": None,
            "n_identities_attempted": None,
            "n_identities_scored": None,
            "metrics_path": None,
            "artifact_hashes": {},
            "error_summary": None,
        }
        record.update(extra)
        return record

    def start(self, seed: int) -> None:
        self.directory.mkdir(parents=True, exist_ok=False)
        self.seed = seed
        record = self._record("started")
        atomic_json(self.directory / "run_started.json", record)
        append_jsonl(self.root / "manifests" / "experiment_ledger.jsonl", record)

    def finish(
        self,
        status: str,
        *,
        n_identities_attempted: int | None = None,
        n_identities_scored: int | None = None,
        metrics_path: Path | None = None,
        artifact_paths: list[Path] | None = None,
        error_summary: str | None = None,
    ) -> None:
        if self._terminal:
            return
        if status not in {"completed", "failed", "blocked", "cancelled"}:
            raise ValueError(f"Unsupported terminal event: {status}")
        elapsed = time.monotonic() - self.started_monotonic
        artifacts = {
            safe_relpath(path, self.root): sha256_file(path)
            for path in (artifact_paths or [])
            if path.is_file()
        }
        resources = resource_snapshot()
        record = self._record(
            status,
            elapsed_seconds=elapsed,
            peak_rss_gib=resources["peak_rss_gib"],
            peak_gpu_memory_gib=resources["peak_gpu_memory_gib"],
            n_identities_attempted=n_identities_attempted,
            n_identities_scored=n_identities_scored,
            metrics_path=safe_relpath(metrics_path, self.root) if metrics_path else None,
            artifact_hashes=artifacts,
            error_summary=error_summary,
        )
        atomic_json(self.directory / "run_terminal.json", record)
        append_jsonl(self.root / "manifests" / "experiment_ledger.jsonl", record)
        self._terminal = True


@contextlib.contextmanager
def managed_stage(run: StageRun, seed: int) -> Iterator[StageRun]:
    run.start(seed)
    try:
        yield run
    except Exception as exc:
        run.finish("failed", error_summary=f"{type(exc).__name__}: {exc}")
