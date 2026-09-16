"""Metadata-only compatibility audit for optional FRIGID and MSFlow smoke runs.

This stage deliberately does *not* clone repositories, download checkpoints,
import model packages, or execute a model.  It records the narrow distinction
between claims in the supplied literature snapshot and facts that are visible
on this machine.  A later inference stage must pin released code and assets
again before it can treat either system as runnable.
"""

from __future__ import annotations

import csv
import importlib.metadata
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable

from .util import atomic_json, safe_relpath, utc_now


AUTHOR_REPORTED = "author-reported"
LOCALLY_OBSERVED = "locally-observed"
UNTESTED = "untested"

REMOTE_TIMEOUT_SECONDS = 20
OFFLINE_ENVIRONMENT_VARIABLE = "CASMI_EXP001_COMPATIBILITY_OFFLINE"
CHECKPOINT_SUFFIXES = {".bin", ".ckpt", ".pt", ".pth", ".safetensors"}


# These are deliberately modest claims. They come from the supplied source
# snapshot, not from importing a moving repository or executing its code.
MODEL_SPECS: tuple[dict[str, str], ...] = (
    {
        "name": "FRIGID",
        "repository_url": "https://github.com/coleygroup/FRIGID.git",
        "repository_source": "context/source_index.json citation 20",
        "checkpoint_claim": (
            "The supplied review describes separate spectrum-encoder, molecular-generator, "
            "and forward-model checkpoints; exact release files and hashes were not verified."
        ),
        "interface_claim": (
            "Formula- and fingerprint-conditioned masked diffusion over SAFE molecular "
            "sequences, with forward-spectrum-guided iterative refinement."
        ),
        "formula_claim": (
            "The supplied review describes known-formula and predicted-top-five-formula "
            "experiments; it does not verify a current deployable formula-prediction path here."
        ),
        "ion_claim": "Competition-adduct coverage is not established by the supplied snapshot.",
        "energy_claim": "Current handling of collision energy and merged-energy rows is not established.",
        "vocabulary_claim": (
            "SAFE is the reported molecular representation; exact element, token, and length "
            "limits are not established."
        ),
        "license_claim": "Repository and checkpoint license terms have not been read in this audit.",
        "exposure_claim": (
            "Training/pretraining provenance and possible competition-data exposure are unknown."
        ),
        "dependency_claim": (
            "The reported pipeline includes spectrum encoding, molecular generation, and a "
            "forward model; exact dependency versions and offline requirements are unverified."
        ),
    },
    {
        "name": "MSFlow",
        "repository_url": "https://github.com/ghaith-mq/MSFlow.git",
        "repository_source": "context/source_index.json citation 35",
        "checkpoint_claim": (
            "The supplied review says the repository links encoder and decoder weights; no "
            "weight file, version, hash, or compatibility was locally verified."
        ),
        "interface_claim": (
            "Discrete flow over SAFE tokens conditioned on continuous CDDD molecular descriptors "
            "predicted from spectra."
        ),
        "formula_claim": (
            "Formula-informed preprocessing is noted in the supplied review, but its current "
            "formula requirement and deployable formula-free behavior are unverified."
        ),
        "ion_claim": "Competition-adduct coverage is not established by the supplied snapshot.",
        "energy_claim": "Current handling of collision energy and merged-energy rows is not established.",
        "vocabulary_claim": (
            "SAFE is the reported molecular representation; exact element, token, and length "
            "limits are not established."
        ),
        "license_claim": "Repository and checkpoint license terms have not been read in this audit.",
        "exposure_claim": (
            "Training/pretraining provenance and possible competition-data exposure are unknown."
        ),
        "dependency_claim": (
            "The reported system depends on a spectrum-to-descriptor path plus encoder/decoder "
            "assets; exact dependency versions and offline requirements are unverified."
        ),
    },
)


def _fact(value: Any, category: str, basis: str, **extra: Any) -> dict[str, Any]:
    """Make an evidence-labelled manifest field with a consistent schema."""
    if category not in {AUTHOR_REPORTED, LOCALLY_OBSERVED, UNTESTED}:
        raise ValueError(f"Unsupported evidence category: {category}")
    return {
        "value": value,
        "evidence_category": category,
        "basis": basis,
        **extra,
    }


def _offline_requested() -> bool:
    value = os.environ.get(OFFLINE_ENVIRONMENT_VARIABLE, "")
    return value.strip().lower() in {"1", "true", "yes", "on"}


def probe_remote_head(
    repository_url: str,
    *,
    timeout_seconds: int = REMOTE_TIMEOUT_SECONDS,
    enabled: bool | None = None,
) -> dict[str, Any]:
    """Return a best-effort remote HEAD pin without cloning or downloading code.

    Failure to reach GitHub is an expected audit result, not a stage failure.
    Interactive credential prompts are disabled because both repositories are
    public URLs and this stage must never solicit or print credentials.
    """
    if enabled is None:
        enabled = not _offline_requested()
    command = ["git", "ls-remote", "--exit-code", repository_url, "HEAD"]
    if not enabled:
        return {
            "status": "not_attempted_offline",
            "commit": None,
            "ref": "HEAD",
            "command": command,
            "evidence_category": UNTESTED,
            "detail": f"{OFFLINE_ENVIRONMENT_VARIABLE} disabled the optional remote probe.",
        }

    environment = dict(os.environ)
    environment["GIT_TERMINAL_PROMPT"] = "0"
    environment["GCM_INTERACTIVE"] = "Never"
    try:
        completed = subprocess.run(
            command,
            text=True,
            capture_output=True,
            check=False,
            timeout=timeout_seconds,
            env=environment,
        )
    except subprocess.TimeoutExpired:
        return {
            "status": "timed_out",
            "commit": None,
            "ref": "HEAD",
            "command": command,
            "evidence_category": UNTESTED,
            "detail": f"git ls-remote did not finish within {timeout_seconds} seconds.",
        }
    except OSError as exc:
        return {
            "status": "unavailable",
            "commit": None,
            "ref": "HEAD",
            "command": command,
            "evidence_category": UNTESTED,
            "detail": f"Could not start git ls-remote ({type(exc).__name__}).",
        }

    if completed.returncode != 0:
        return {
            "status": "unavailable",
            "commit": None,
            "ref": "HEAD",
            "command": command,
            "evidence_category": UNTESTED,
            "detail": f"git ls-remote exited with status {completed.returncode}; no remote pin recorded.",
        }
    match = re.search(r"^([0-9a-fA-F]{40,64})\s+HEAD\s*$", completed.stdout, flags=re.MULTILINE)
    if not match:
        return {
            "status": "invalid_response",
            "commit": None,
            "ref": "HEAD",
            "command": command,
            "evidence_category": UNTESTED,
            "detail": "git ls-remote succeeded but did not return a parseable HEAD object ID.",
        }
    return {
        "status": "pinned_remote_head",
        "commit": match.group(1).lower(),
        "ref": "HEAD",
        "command": command,
        "evidence_category": LOCALLY_OBSERVED,
        "detail": "Observed by metadata-only git ls-remote; no repository was cloned.",
    }


def _run_local_git(directory: Path, arguments: list[str]) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(directory), *arguments],
            text=True,
            capture_output=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode:
        return None
    value = completed.stdout.strip()
    return value or None


def _candidate_model_directories(root: Path, model: str) -> list[Path]:
    variants = (model, model.lower(), model.upper())
    candidates: list[Path] = []
    for parent in (root / "external", root / "models", root / "checkpoints"):
        for variant in variants:
            candidate = parent / variant
            if candidate not in candidates:
                candidates.append(candidate)
    return candidates


def _local_repository(root: Path, model: str) -> dict[str, Any]:
    for directory in _candidate_model_directories(root, model):
        if not (directory / ".git").exists():
            continue
        commit = _run_local_git(directory, ["rev-parse", "HEAD"])
        origin = _run_local_git(directory, ["remote", "get-url", "origin"])
        return {
            "status": "local_clone_found",
            "path": safe_relpath(directory, root),
            "commit": commit,
            "origin": origin,
            "evidence_category": LOCALLY_OBSERVED,
            "detail": "Local checkout metadata was read; source files were not imported or executed.",
        }
    return {
        "status": "no_local_clone",
        "path": None,
        "commit": None,
        "origin": None,
        "evidence_category": LOCALLY_OBSERVED,
        "detail": "No expected local model checkout was present under external/, models/, or checkpoints/.",
    }


def _checkpoint_files(root: Path, model: str) -> dict[str, Any]:
    """List a bounded set of local model files without reading model weights."""
    discovered: list[dict[str, Any]] = []
    scanned_directories: list[str] = []
    for directory in _candidate_model_directories(root, model):
        if not directory.is_dir():
            continue
        scanned_directories.append(safe_relpath(directory, root))
        try:
            paths: Iterable[Path] = directory.rglob("*")
            for path in paths:
                if len(discovered) >= 50:
                    break
                if not path.is_file() or path.suffix.lower() not in CHECKPOINT_SUFFIXES:
                    continue
                discovered.append(
                    {
                        "path": safe_relpath(path, root),
                        "bytes": path.stat().st_size,
                        "sha256": None,
                        "hash_status": "not_computed_metadata_only",
                    }
                )
        except OSError:
            # An unreadable local asset must not make an evidence audit fail.
            continue
    return {
        "status": "local_files_present_unhashed" if discovered else "not_locally_present",
        "files": discovered,
        "scanned_directories": scanned_directories,
        "evidence_category": LOCALLY_OBSERVED,
        "detail": (
            "Only filenames and sizes were inspected; no checkpoint was loaded or hashed."
            if discovered
            else "No expected local checkpoint file was found."
        ),
    }


def _read_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def _project_path(root: Path, value: Any) -> Path | None:
    if not isinstance(value, str) or not value.strip():
        return None
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        candidate.resolve().relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def _parquet_footer_ok(path: Path) -> bool:
    try:
        if path.stat().st_size < 8:
            return False
        with path.open("rb") as stream:
            header = stream.read(4)
            stream.seek(-4, os.SEEK_END)
            footer = stream.read(4)
    except OSError:
        return False
    return header == b"PAR1" and footer == b"PAR1"


def _spectral_fields_present(fields: Any) -> bool:
    if not isinstance(fields, list):
        return False
    lowered = {str(field).strip().lower() for field in fields}
    if lowered & {"peaks", "spectrum", "msms_peaks", "peak_list"}:
        return True
    return bool(lowered & {"mz", "mzs", "peak_mz", "fragment_mz"}) and bool(
        lowered & {"intensity", "intensities", "peak_intensity", "fragment_intensity"}
    )


def raw_spectrum_readiness(root: Path) -> dict[str, Any]:
    """Require a complete, immutable official training artifact and peak fields.

    A staged download, a dummy test file, and a generic Parquet file all fail
    closed. This check does not read rows or use labels.
    """
    manifest_path = root / "manifests" / "data_manifest.json"
    manifest = _read_json(manifest_path)
    if not isinstance(manifest, dict):
        return _fact(
            {"status": "missing_data_manifest", "clean_raw_spectrum_path": False, "path": None},
            LOCALLY_OBSERVED,
            "No readable manifests/data_manifest.json was available.",
        )
    if manifest.get("data_mode") != "full_official_release":
        return _fact(
            {
                "status": "not_full_official_release",
                "clean_raw_spectrum_path": False,
                "path": None,
                "data_mode": manifest.get("data_mode"),
            },
            LOCALLY_OBSERVED,
            "The data manifest does not declare a full official release.",
        )
    record = next(
        (
            item
            for item in manifest.get("records", [])
            if isinstance(item, dict) and item.get("role") == "official_labeled_training"
        ),
        None,
    )
    if not isinstance(record, dict):
        return _fact(
            {"status": "missing_labeled_training_record", "clean_raw_spectrum_path": False, "path": None},
            LOCALLY_OBSERVED,
            "The full-release manifest has no official_labeled_training record.",
        )
    path = _project_path(root, record.get("path"))
    if path is None:
        return _fact(
            {"status": "unsafe_or_missing_training_path", "clean_raw_spectrum_path": False, "path": None},
            LOCALLY_OBSERVED,
            "The training path was absent or outside the project root.",
        )
    if not path.is_file():
        return _fact(
            {
                "status": "training_file_missing",
                "clean_raw_spectrum_path": False,
                "path": safe_relpath(path, root),
            },
            LOCALLY_OBSERVED,
            "The manifest path does not currently point to a regular file.",
        )
    partial_marker = path.with_suffix(path.suffix + ".kaggle-partial")
    if partial_marker.exists():
        return _fact(
            {
                "status": "training_download_partial",
                "clean_raw_spectrum_path": False,
                "path": safe_relpath(path, root),
            },
            LOCALLY_OBSERVED,
            "A Kaggle partial-download marker is present beside the training file.",
        )
    if path.suffix.lower() != ".parquet" or not _parquet_footer_ok(path):
        return _fact(
            {
                "status": "training_parquet_unverified",
                "clean_raw_spectrum_path": False,
                "path": safe_relpath(path, root),
            },
            LOCALLY_OBSERVED,
            "The labeled training artifact did not have complete Parquet magic bytes.",
        )
    fields = record.get("schema_fields")
    if not _spectral_fields_present(fields):
        return _fact(
            {
                "status": "spectral_schema_unverified",
                "clean_raw_spectrum_path": False,
                "path": safe_relpath(path, root),
                "schema_fields": fields if isinstance(fields, list) else None,
            },
            LOCALLY_OBSERVED,
            "The pinned training record does not expose a recognizable peak-array schema.",
        )
    return _fact(
        {
            "status": "ready",
            "clean_raw_spectrum_path": True,
            "path": safe_relpath(path, root),
            "schema_fields": fields,
        },
        LOCALLY_OBSERVED,
        "A full official, complete Parquet training artifact with recognizable peak fields is pinned.",
    )


def deployable_formula_readiness(root: Path, config: dict[str, Any]) -> dict[str, Any]:
    """Look only for an explicit local non-oracle formula-predictor manifest.

    A model paper mentioning predicted formulas is not an executable formula
    source. The manifest contract is intentionally small so a later formula
    stage can make its status explicit rather than silently using labels.
    """
    candidates = (
        root / "manifests" / "formula_predictor_manifest.json",
        root / "manifests" / "formula_model_manifest.json",
    )
    configured = config.get("generation", {}).get("formula_predictor") if isinstance(config, dict) else None
    for path in candidates:
        value = _read_json(path)
        if not isinstance(value, dict):
            continue
        deployable = value.get("deployable") is True
        oracle = value.get("uses_ground_truth_formula") is True
        status = value.get("status")
        if deployable and not oracle:
            return _fact(
                {
                    "status": "ready",
                    "deployable_formula_path": True,
                    "manifest": safe_relpath(path, root),
                    "declared_status": status,
                },
                LOCALLY_OBSERVED,
                "A local manifest explicitly declares a non-oracle deployable formula predictor.",
            )
        return _fact(
            {
                "status": "formula_manifest_not_deployable",
                "deployable_formula_path": False,
                "manifest": safe_relpath(path, root),
                "declared_status": status,
                "uses_ground_truth_formula": oracle,
            },
            LOCALLY_OBSERVED,
            "A formula manifest exists but does not explicitly authorize non-oracle deployment.",
        )
    return _fact(
        {
            "status": "not_configured",
            "deployable_formula_path": False,
            "configured_formula_predictor": configured,
        },
        LOCALLY_OBSERVED,
        "No explicit local non-oracle formula-predictor manifest was found; a paper claim is not a deployable path.",
    )


def gpu_allocation_readiness(root: Path) -> dict[str, Any]:
    """Treat configuration capacity and visible hardware as distinct from allocation."""
    scheduler_variables = ("SLURM_JOB_ID", "PBS_JOBID", "LSB_JOBID")
    visibility_variables = ("CUDA_VISIBLE_DEVICES", "NVIDIA_VISIBLE_DEVICES")
    scheduler_present = {name: bool(os.environ.get(name)) for name in scheduler_variables}
    visible_values = {name: os.environ.get(name) for name in visibility_variables}
    visible_gpu = any(value and value.strip().lower() not in {"", "-1", "none", "void"} for value in visible_values.values())
    scheduler_job = any(scheduler_present.values())
    allocated = bool(visible_gpu and scheduler_job)
    preflight = _read_json(root / "manifests" / "preflight.json")
    preflight_gpu = None
    if isinstance(preflight, dict) and isinstance(preflight.get("gpu_inventory"), dict):
        preflight_gpu = preflight["gpu_inventory"].get("available")
    if allocated:
        status = "scheduler_allocation_observed"
        detail = "A scheduler job and a nonempty GPU visibility mask are present."
    elif visible_gpu:
        status = "gpu_visible_allocation_unverified"
        detail = "A GPU visibility mask is present without a recognized scheduler allocation."
    else:
        status = "no_allocated_gpu_observed"
        detail = "No scheduler-backed GPU visibility mask is present; configured GPU caps are not allocations."
    return _fact(
        {
            "status": status,
            "allocated_gpu": allocated,
            "scheduler_job_present": scheduler_present,
            "gpu_visibility_present": {name: bool(value) for name, value in visible_values.items()},
            "preflight_gpu_available": preflight_gpu,
        },
        LOCALLY_OBSERVED,
        detail,
    )


def _dependency_environment() -> dict[str, Any]:
    packages = ("torch", "rdkit", "numpy", "pandas", "pyarrow")
    observed: dict[str, dict[str, Any]] = {}
    for package in packages:
        installed = importlib.util.find_spec(package) is not None
        try:
            version = importlib.metadata.version(package) if installed else None
        except importlib.metadata.PackageNotFoundError:
            version = None
        observed[package] = {"installed": installed, "version": version}
    return {
        "python": sys.version.split()[0],
        "packages": observed,
        "evidence_category": LOCALLY_OBSERVED,
        "detail": "Package metadata was inspected without importing a model or its code.",
    }


def _model_record(
    *,
    root: Path,
    spec: dict[str, str],
    remote: dict[str, Any],
    raw_spectra: dict[str, Any],
    formula: dict[str, Any],
    gpu: dict[str, Any],
    dependencies: dict[str, Any],
) -> dict[str, Any]:
    model = spec["name"]
    local_repository = _local_repository(root, model)
    checkpoints = _checkpoint_files(root, model)
    local_commit = local_repository.get("commit")
    remote_commit = remote.get("commit")
    if local_commit:
        commit = _fact(
            local_commit,
            LOCALLY_OBSERVED,
            "Read from a local Git checkout; remote provenance still requires comparison.",
        )
    elif remote_commit:
        commit = _fact(
            remote_commit,
            LOCALLY_OBSERVED,
            "Observed via git ls-remote HEAD; no repository was cloned.",
        )
    else:
        commit = _fact(None, UNTESTED, "No local or remote commit could be pinned in this audit.")

    raw_ready = bool(raw_spectra["value"].get("clean_raw_spectrum_path"))
    formula_ready = bool(formula["value"].get("deployable_formula_path"))
    gpu_ready = bool(gpu["value"].get("allocated_gpu"))
    blockers: list[str] = []
    if not raw_ready:
        blockers.append("no clean raw-spectrum path")
    if not formula_ready:
        blockers.append("no deployable non-oracle formula path")
    if not gpu_ready:
        blockers.append("no allocated GPU")
    if checkpoints["status"] != "local_files_present_unhashed":
        blockers.append("no locally verified checkpoint")
    status = "compatibility_only" if blockers else "prerequisites_visible_inference_not_run"
    return {
        "model": model,
        "repository": {
            "url": _fact(
                spec["repository_url"],
                AUTHOR_REPORTED,
                f"Repository link supplied by {spec['repository_source']}.",
            ),
            "remote_probe": remote,
            "local_checkout": local_repository,
        },
        "commit": commit,
        "checkpoint": {
            "local_status": checkpoints,
            "author_reported": _fact(
                spec["checkpoint_claim"],
                AUTHOR_REPORTED,
                "Supplied literature/pilot snapshot; no checkpoint was downloaded or loaded here.",
            ),
        },
        "interface": _fact(
            spec["interface_claim"],
            AUTHOR_REPORTED,
            "Supplied literature/pilot snapshot; current command-line input schema remains untested.",
        ),
        "formula": {
            "model_claim": _fact(
                spec["formula_claim"], AUTHOR_REPORTED, "Supplied literature/pilot snapshot."
            ),
            "local_deployable_path": formula,
        },
        "ion": _fact(spec["ion_claim"], UNTESTED, "No released preprocessing was inspected."),
        "energy": _fact(spec["energy_claim"], UNTESTED, "No released preprocessing was inspected."),
        "vocabulary": _fact(
            spec["vocabulary_claim"],
            AUTHOR_REPORTED,
            "Supplied literature/pilot snapshot; exact released vocabulary was not inspected.",
        ),
        "license": _fact(spec["license_claim"], UNTESTED, "No local or remote license file was inspected."),
        "exposure": _fact(spec["exposure_claim"], UNTESTED, "No checkpoint card or training corpus was audited."),
        "dependencies": {
            "model_claim": _fact(
                spec["dependency_claim"], AUTHOR_REPORTED, "Supplied literature/pilot snapshot."
            ),
            "local_environment": dependencies,
        },
        "input_readiness": {
            "raw_spectra": raw_spectra,
            "deployable_formula": formula,
            "allocated_gpu": gpu,
        },
        "compatibility": {
            "status": status,
            "blockers": blockers,
            "reason": (
                "This metadata-only stage did not execute a model. Inference remains outside scope "
                "until each blocker is independently resolved and assets are pinned."
            ),
        },
    }


def _csv_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    return str(value)


def _support_rows(models: list[dict[str, Any]]) -> tuple[list[dict[str, str]], list[str]]:
    fields = [
        "model",
        "compatibility_status",
        "blockers",
        "repository_url",
        "repository_url_evidence_category",
        "remote_commit",
        "remote_commit_status",
        "remote_commit_evidence_category",
        "pinned_commit",
        "pinned_commit_evidence_category",
        "local_checkout_commit",
        "local_checkpoint_status",
        "checkpoint_author_reported",
        "checkpoint_author_reported_evidence_category",
        "interface",
        "interface_evidence_category",
        "formula",
        "formula_evidence_category",
        "ion",
        "ion_evidence_category",
        "energy",
        "energy_evidence_category",
        "vocabulary",
        "vocabulary_evidence_category",
        "license",
        "license_evidence_category",
        "exposure",
        "exposure_evidence_category",
        "dependency_claim",
        "dependency_claim_evidence_category",
        "clean_raw_spectrum_path",
        "deployable_formula_path",
        "allocated_gpu",
    ]
    rows: list[dict[str, str]] = []
    for record in models:
        repository = record["repository"]
        remote = repository["remote_probe"]
        checkpoint = record["checkpoint"]
        formula = record["formula"]
        readiness = record["input_readiness"]
        rows.append(
            {
                "model": record["model"],
                "compatibility_status": record["compatibility"]["status"],
                "blockers": "; ".join(record["compatibility"]["blockers"]),
                "repository_url": _csv_value(repository["url"]["value"]),
                "repository_url_evidence_category": repository["url"]["evidence_category"],
                "remote_commit": _csv_value(remote.get("commit")),
                "remote_commit_status": _csv_value(remote.get("status")),
                "remote_commit_evidence_category": _csv_value(remote.get("evidence_category")),
                "pinned_commit": _csv_value(record["commit"]["value"]),
                "pinned_commit_evidence_category": record["commit"]["evidence_category"],
                "local_checkout_commit": _csv_value(repository["local_checkout"].get("commit")),
                "local_checkpoint_status": checkpoint["local_status"]["status"],
                "checkpoint_author_reported": _csv_value(checkpoint["author_reported"]["value"]),
                "checkpoint_author_reported_evidence_category": checkpoint["author_reported"]["evidence_category"],
                "interface": _csv_value(record["interface"]["value"]),
                "interface_evidence_category": record["interface"]["evidence_category"],
                "formula": _csv_value(formula["model_claim"]["value"]),
                "formula_evidence_category": formula["model_claim"]["evidence_category"],
                "ion": _csv_value(record["ion"]["value"]),
                "ion_evidence_category": record["ion"]["evidence_category"],
                "energy": _csv_value(record["energy"]["value"]),
                "energy_evidence_category": record["energy"]["evidence_category"],
                "vocabulary": _csv_value(record["vocabulary"]["value"]),
                "vocabulary_evidence_category": record["vocabulary"]["evidence_category"],
                "license": _csv_value(record["license"]["value"]),
                "license_evidence_category": record["license"]["evidence_category"],
                "exposure": _csv_value(record["exposure"]["value"]),
                "exposure_evidence_category": record["exposure"]["evidence_category"],
                "dependency_claim": _csv_value(record["dependencies"]["model_claim"]["value"]),
                "dependency_claim_evidence_category": record["dependencies"]["model_claim"]["evidence_category"],
                "clean_raw_spectrum_path": _csv_value(
                    readiness["raw_spectra"]["value"].get("clean_raw_spectrum_path")
                ),
                "deployable_formula_path": _csv_value(
                    readiness["deployable_formula"]["value"].get("deployable_formula_path")
                ),
                "allocated_gpu": _csv_value(readiness["allocated_gpu"]["value"].get("allocated_gpu")),
            }
        )
    return rows, fields


def _atomic_csv(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def audit_compatibility(
    *,
    root: Path,
    config: dict[str, Any],
    config_path: Path,
    run: Any,
    cohort: str,
    regime: str,
) -> dict[str, Any]:
    """Write the asset manifest and support table for the compatibility stage.

    ``config_path``, ``run``, ``cohort``, and ``regime`` are accepted to match
    the stage-runner contract. They are recorded by that runner; this audit
    intentionally does not use them to execute a model or change its inputs.
    """
    del config_path, run, cohort, regime
    root = root.resolve()
    raw_spectra = raw_spectrum_readiness(root)
    formula = deployable_formula_readiness(root, config)
    gpu = gpu_allocation_readiness(root)
    dependencies = _dependency_environment()
    models = [
        _model_record(
            root=root,
            spec=spec,
            remote=probe_remote_head(spec["repository_url"]),
            raw_spectra=raw_spectra,
            formula=formula,
            gpu=gpu,
            dependencies=dependencies,
        )
        for spec in MODEL_SPECS
    ]
    blockers = [
        label
        for label, ready in (
            ("clean raw-spectrum path", raw_spectra["value"].get("clean_raw_spectrum_path")),
            ("deployable non-oracle formula path", formula["value"].get("deployable_formula_path")),
            ("allocated GPU", gpu["value"].get("allocated_gpu")),
        )
        if not ready
    ]
    decision = {
        "status": "compatibility_only" if blockers else "prerequisites_visible_inference_not_run",
        "blockers": blockers,
        "statement": (
            "No FRIGID or MSFlow inference was attempted. Compatibility-only is the defensible "
            "result while one or more required input/allocation gates are absent."
            if blockers
            else "Prerequisites are visible, but this stage is metadata-only and did not run inference."
        ),
        "next_requirements": [
            "Pin a release commit and checkpoint hashes after reading their licenses.",
            "Verify raw-spectrum/adduct/energy preprocessing against each pinned interface.",
            "Use a non-oracle formula source where a model requires one.",
            "Run only under an explicitly allocated GPU before considering the 32-molecule smoke profile.",
        ],
    }
    manifest = {
        "schema_version": 1,
        "created_utc": utc_now(),
        "audit_mode": "metadata_only_no_download_no_model_execution",
        "network_policy": {
            "only_optional_operation": "git ls-remote --exit-code <public-repository> HEAD",
            "offline_override": OFFLINE_ENVIRONMENT_VARIABLE,
            "checkpoint_downloads": False,
            "repository_clones": False,
            "model_execution": False,
        },
        "input_readiness": {
            "raw_spectra": raw_spectra,
            "deployable_formula": formula,
            "allocated_gpu": gpu,
        },
        "local_dependency_environment": dependencies,
        "models": models,
        "decision": decision,
    }
    manifest_path = root / "manifests" / "asset_manifest.json"
    table_path = root / "tables" / "model_support.csv"
    atomic_json(manifest_path, manifest)
    rows, fields = _support_rows(models)
    _atomic_csv(table_path, rows, fields)
    return {
        "artifacts": [str(manifest_path), str(table_path)],
        "n_identities_attempted": None,
        "n_identities_scored": None,
        "summary": {
            "decision": decision["status"],
            "blockers": blockers,
            "models": {record["model"]: record["compatibility"]["status"] for record in models},
        },
    }
