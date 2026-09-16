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
from typing import Any, Iterable, Iterator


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
        diff = subprocess.check_output(["git", "diff", "--binary"], cwd=root, stderr=subprocess.DEVNULL)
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

TERMINAL_EVENTS = frozenset({"completed", "failed", "blocked", "cancelled"})


def artifact_hashes(root: Path, paths: Iterable[Path] | None) -> dict[str, str]:
    """Hash existing supplied artifacts using stable project-relative keys."""
    return {
        safe_relpath(path, root): sha256_file(path)
        for path in (paths or [])
        if path.is_file()
    }


def _find_ledger_record(
    ledger_path: Path, run_id: str, events: set[str] | frozenset[str]
) -> dict[str, Any] | None:
    if not ledger_path.is_file():
        return None
    with ledger_path.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                # A partially written historic line must not prevent recovery.
                continue
            if (
                isinstance(record, dict)
                and record.get("run_id") == run_id
                and record.get("event") in events
            ):
                return record
    return None


def _elapsed_from_timestamp(started_timestamp: object, terminal_timestamp: str) -> float | None:
    if not isinstance(started_timestamp, str):
        return None
    try:
        started = dt.datetime.fromisoformat(started_timestamp.replace("Z", "+00:00"))
        terminal = dt.datetime.fromisoformat(terminal_timestamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    if started.tzinfo is None or terminal.tzinfo is None:
        return None
    return max(0.0, (terminal - started).total_seconds())


def _write_json_if_absent(path: Path, value: dict[str, Any]) -> bool:
    """Create a sidecar exactly once; return False if it is already present."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        return False
    complete = False
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, sort_keys=True, default=str)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        complete = True
    finally:
        if not complete:
            path.unlink(missing_ok=True)
    return True


def reconcile_orphaned_stage_run(
    root: Path,
    run_id: str,
    *,
    status: str = "cancelled",
    artifact_paths: Iterable[Path] | None = None,
    error_summary: str | None = None,
) -> dict[str, Any]:
    """Close an orphaned start record without replacing its original provenance."""
    if status not in {"cancelled", "failed"}:
        raise ValueError("Recovered runs may only be marked cancelled or failed")
    if not run_id or Path(run_id).name != run_id or run_id in {".", ".."}:
        raise ValueError(f"Unsafe run_id: {run_id!r}")

    root = root.resolve()
    run_directory = root / "runs" / run_id
    started_path = run_directory / "run_started.json"
    terminal_path = run_directory / "run_terminal.json"
    ledger_path = root / "manifests" / "experiment_ledger.jsonl"
    started = read_json(started_path)
    if not isinstance(started, dict):
        raise ValueError(f"Missing or invalid start record: {started_path}")
    if started.get("run_id") != run_id or started.get("event") != "started":
        raise ValueError(f"Start record does not describe started run {run_id!r}")

    existing_terminal = read_json(terminal_path)
    wrote_terminal = False
    if existing_terminal is not None:
        if not isinstance(existing_terminal, dict) or existing_terminal.get("run_id") != run_id:
            raise ValueError(f"Invalid terminal record: {terminal_path}")
        if existing_terminal.get("event") not in TERMINAL_EVENTS:
            raise ValueError(f"Terminal record is not terminal: {terminal_path}")
        terminal = existing_terminal
    else:
        prior_terminal = _find_ledger_record(ledger_path, run_id, TERMINAL_EVENTS)
        if prior_terminal is not None:
            terminal = prior_terminal
            _write_json_if_absent(terminal_path, terminal)
        else:
            original_artifacts = started.get("artifact_hashes", {})
            if not isinstance(original_artifacts, dict):
                raise ValueError("Start record has non-object artifact_hashes")
            terminal_timestamp = utc_now()
            terminal = dict(started)
            terminal.update(
                {
                    "event": status,
                    "timestamp_utc": terminal_timestamp,
                    "started_timestamp_utc": started.get("timestamp_utc"),
                    "elapsed_seconds": _elapsed_from_timestamp(
                        started.get("timestamp_utc"), terminal_timestamp
                    ),
                    "artifact_hashes": {
                        **original_artifacts,
                        **artifact_hashes(root, artifact_paths),
                    },
                    "error_summary": error_summary
                    or "Recovered orphaned started run after interruption or process exit.",
                    "recovery_source": safe_relpath(started_path, root),
                }
            )
            wrote_terminal = _write_json_if_absent(terminal_path, terminal)
            if not wrote_terminal:
                winner = read_json(terminal_path)
                if not isinstance(winner, dict):
                    raise ValueError(f"Invalid concurrent terminal record: {terminal_path}")
                terminal = winner

    # Restore a missing started entry after a crash between sidecar and ledger writes.
    if _find_ledger_record(ledger_path, run_id, {"started"}) is None:
        append_jsonl(ledger_path, started)
    if wrote_terminal or _find_ledger_record(ledger_path, run_id, TERMINAL_EVENTS) is None:
        append_jsonl(ledger_path, terminal)
    return terminal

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
    except KeyboardInterrupt:
        run.finish("cancelled", error_summary="KeyboardInterrupt")
        raise
    except Exception as exc:
        run.finish("failed", error_summary=f"{type(exc).__name__}: {exc}")
        raise
