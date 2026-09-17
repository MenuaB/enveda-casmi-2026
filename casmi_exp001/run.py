"""Resumable command-line stage runner for CASMI Experiment 001.

Examples:
    .venv/bin/python -m casmi_exp001.run --stage acquire --config configs/exp001.yaml
    .venv/bin/python -m casmi_exp001.run --stage baseline --cohort smoke --resume

Every invocation writes a started and terminal ledger event.  Compact stage
checkpoints are tracked under ``manifests/stage_checkpoints``; bulky outputs
remain in ignored ``runs/`` and ``data/`` directories and are hash-referenced.
"""

from __future__ import annotations

import argparse
import importlib
import json
import shlex
import sys
from pathlib import Path
from typing import Any, Callable

from .config import load_config
from .storage import validate_configured_data_storage
from .util import (
    StageRun,
    atomic_json,
    config_hash,
    git_head,
    managed_stage,
    manifest_hash,
    read_json,
    safe_relpath,
    sha256_file,
    utc_now,
)


STAGE_TARGETS = {
    "acquire": "casmi_exp001.data:acquire_data",
    "audit": "casmi_exp001.audit:audit_data",
    "audit_validate": "casmi_exp001.audit:validate_audit_output",
    "split": "casmi_exp001.audit:build_splits",
    "baseline": "casmi_exp001.baselines:run_baselines",
    "multiview": "casmi_exp001.baselines:run_multiview",
    "compatibility": "casmi_exp001.compatibility:audit_compatibility",
    "p1": "casmi_exp001.p1:run_p1_coverage",
    "analogue": "casmi_exp001.analogue:run_analogue_bridge",
    "report": "casmi_exp001.report:write_reports",
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def resolve_target(target: str) -> Callable[..., dict[str, Any]]:
    module_name, function_name = target.split(":", 1)
    module = importlib.import_module(module_name)
    function = getattr(module, function_name)
    return function


def normalizer_version() -> str:
    try:
        from .normalization import NORMALIZER_VERSION

        return NORMALIZER_VERSION
    except (ImportError, AttributeError):
        return "unresolved"


def checkpoint_path(root: Path, stage: str) -> Path:
    return root / "manifests" / "stage_checkpoints" / f"{stage}.json"


def compatible_checkpoint(
    root: Path, stage: str, config_path: Path, *, cohort: str, regime: str
) -> dict[str, Any] | None:
    checkpoint = read_json(checkpoint_path(root, stage))
    if not checkpoint or checkpoint.get("status") != "completed":
        return None
    requirements = {
        "code_commit": git_head(root),
        "config_sha256": config_hash(config_path),
        "data_manifest_sha256": manifest_hash(root / "manifests" / "data_manifest.json"),
        "split_manifest_sha256": manifest_hash(root / "manifests" / "splits_manifest.json"),
        "cohort": cohort,
        "regime": regime,
    }
    for key, expected in requirements.items():
        if checkpoint.get(key) != expected:
            return None
    for relative, expected_hash in checkpoint.get("artifact_hashes", {}).items():
        path = root / relative
        if not path.is_file() or sha256_file(path) != expected_hash:
            return None
    return checkpoint


def write_checkpoint(
    root: Path,
    stage: str,
    config_path: Path,
    *,
    cohort: str,
    regime: str,
    outcome: dict[str, Any],
) -> Path:
    artifacts = [Path(path) for path in outcome.get("artifacts", [])]
    artifact_hashes = {
        safe_relpath(path, root): sha256_file(path) for path in artifacts if path.is_file()
    }
    value = {
        "stage": stage,
        "status": "completed",
        "completed_utc": utc_now(),
        "code_commit": git_head(root),
        "config_sha256": config_hash(config_path),
        "data_manifest_sha256": manifest_hash(root / "manifests" / "data_manifest.json"),
        "split_manifest_sha256": manifest_hash(root / "manifests" / "splits_manifest.json"),
        "cohort": cohort,
        "regime": regime,
        "artifact_hashes": artifact_hashes,
        "summary": outcome.get("summary", {}),
        "run_id": outcome.get("run_id"),
    }
    destination = checkpoint_path(root, stage)
    atomic_json(destination, value)
    return destination


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=sorted(STAGE_TARGETS))
    parser.add_argument("--config", type=Path, default=Path("configs/exp001.yaml"))
    parser.add_argument(
        "--cohort",
        default="all",
        choices=["all", "smoke", "development", "confirmation", "bridge"],
        help="Named frozen cohort; smoke must be completed before broader baselines.",
    )
    parser.add_argument("--regime", default="not-applicable", choices=["not-applicable", "R1", "R2", "R3"])
    parser.add_argument("--resume", action="store_true", help="Reuse only a dependency-compatible checkpoint.")
    parser.add_argument("--force", action="store_true", help="Ignore a compatible checkpoint; never overwrites raw data.")
    parser.add_argument("--workers", type=int, default=None, help="Lower (never raise) configured CPU worker count.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = project_root()
    config_path = (root / args.config).resolve() if not args.config.is_absolute() else args.config.resolve()
    config = load_config(config_path)
    validate_configured_data_storage(config, root)
    if args.workers is not None:
        if not 1 <= args.workers <= config["resources"]["max_cpu_workers"]:
            raise SystemExit("--workers must be between 1 and configured max_cpu_workers")
        config["resources"]["max_cpu_workers"] = args.workers
    if args.stage == "baseline" and args.cohort == "all":
        raise SystemExit("Choose smoke, development, confirmation, or bridge for baseline runs")
    if args.stage == "multiview" and args.cohort == "all":
        raise SystemExit("Choose an explicit frozen cohort for multiview runs")

    command = shlex.join([sys.executable, "-m", "casmi_exp001.run", *sys.argv[1:]])
    run = StageRun(
        root=root,
        stage=args.stage,
        config_path=config_path,
        command=command,
        cohort=args.cohort,
        regime=args.regime,
        normalizer_version=normalizer_version(),
        data_manifest=root / "manifests" / "data_manifest.json",
        split_manifest=root / "manifests" / "splits_manifest.json",
        asset_manifest=root / "manifests" / "asset_manifest.json",
    )
    if args.resume and not args.force:
        checkpoint = compatible_checkpoint(
            root, args.stage, config_path, cohort=args.cohort, regime=args.regime
        )
        if checkpoint:
            with managed_stage(run, config["seed"]):
                resumed = run.directory / "resumed_checkpoint.json"
                atomic_json(resumed, checkpoint)
                run.finish("completed", artifact_paths=[resumed])
            print(json.dumps({"status": "resumed", "checkpoint": str(checkpoint_path(root, args.stage))}))
            return 0

    function = resolve_target(STAGE_TARGETS[args.stage])
    with managed_stage(run, config["seed"]):
        outcome = function(
            root=root,
            config=config,
            config_path=config_path,
            run=run,
            cohort=args.cohort,
            regime=args.regime,
        )
        if not isinstance(outcome, dict):
            raise TypeError(f"Stage {args.stage} returned {type(outcome).__name__}, not a dict")
        outcome["run_id"] = run.run_id
        checkpoint = write_checkpoint(
            root,
            args.stage,
            config_path,
            cohort=args.cohort,
            regime=args.regime,
            outcome=outcome,
        )
        artifacts = [Path(path) for path in outcome.get("artifacts", [])] + [checkpoint]
        metrics = Path(outcome["metrics_path"]) if outcome.get("metrics_path") else None
        run.finish(
            "completed",
            n_identities_attempted=outcome.get("n_identities_attempted"),
            n_identities_scored=outcome.get("n_identities_scored"),
            metrics_path=metrics,
            artifact_paths=artifacts,
        )
    print(json.dumps({"status": "completed", "stage": args.stage, "run_id": run.run_id, "summary": outcome.get("summary", {})}, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
