"""Configuration loading and lightweight protocol guardrails."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def load_config(path: Path) -> dict[str, Any]:
    import yaml

    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a mapping at {path}")
    validate_config(value)
    return value


def validate_config(config: dict[str, Any]) -> None:
    required = {"experiment_id", "seed", "resources", "cohorts", "evaluation", "execution"}
    missing = sorted(required - set(config))
    if missing:
        raise ValueError(f"Config missing required sections: {missing}")
    resources = config["resources"]
    if resources["max_cpu_workers"] > 8:
        raise ValueError("Protocol does not permit more than eight CPU workers")
    if resources["max_gpus"] > 1 or resources["max_gpu_hours_total"] > 12:
        raise ValueError("Config exceeds Experiment 001 GPU cap")
    if config["execution"].get("leaderboard_submission"):
        raise ValueError("Experiment 001 explicitly forbids leaderboard submission")
    if config.get("generation", {}).get("train_new_models"):
        raise ValueError("Experiment 001 explicitly forbids new model training")


def nested(config: dict[str, Any], *keys: str, default: Any = None) -> Any:
    value: Any = config
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            return default
