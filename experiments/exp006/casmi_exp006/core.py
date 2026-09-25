from __future__ import annotations

import csv
import hashlib
import json
import os
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, sort_keys=True, default=str)
            handle.write("\n")
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def write_csv(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else []
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def rank(ids: np.ndarray, scores: np.ndarray, answer: str) -> tuple[float, int | None]:
    if not len(ids):
        return 0.0, None
    order = np.lexsort((np.asarray(ids, str), -np.asarray(scores, float)))
    found = np.flatnonzero(np.asarray(ids, str)[order] == answer)
    if not len(found):
        return 0.0, None
    position = int(found[0]) + 1
    return (1.0 / position if position <= 25 else 0.0), position


def bootstrap(delta: np.ndarray, *, seed: int, resamples: int) -> dict[str, float | int]:
    delta = np.asarray(delta, float)
    generator = np.random.default_rng(seed)
    means = np.empty(resamples, float)
    for index in range(resamples):
        means[index] = delta[generator.integers(0, len(delta), len(delta))].mean()
    return {
        "delta_mrr_at_25": float(delta.mean()),
        "low": float(np.quantile(means, 0.025)),
        "high": float(np.quantile(means, 0.975)),
        "wins": int((delta > 0).sum()),
        "ties": int((delta == 0).sum()),
        "losses": int((delta < 0).sum()),
    }


def aggregate(rows: Iterable[dict[str, Any]], arms: Sequence[str], *, seed: int, resamples: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    materialized = list(rows)
    metrics: list[dict[str, Any]] = []
    comparisons: list[dict[str, Any]] = []
    for cohort in ("broad", "np"):
        for policy in ("all_view", "three_view_mean_5"):
            for regime in ("R1", "R2"):
                selected = [row for row in materialized if row["cohort"] == cohort and row["policy"] == policy and row["regime"] == regime]
                if not selected:
                    continue
                by_identity: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
                for row in selected:
                    for arm in arms:
                        if f"{arm}_mrr" in row:
                            by_identity[row["identity"]][arm].append(row)
                values: dict[str, np.ndarray] = {}
                ranks: dict[str, list[int | None]] = {}
                for arm in arms:
                    if not by_identity or not all(arm in value for value in by_identity.values()):
                        continue
                    ordered = [by_identity[identity][arm] for identity in sorted(by_identity)]
                    values[arm] = np.asarray([np.mean([float(row[f"{arm}_mrr"]) for row in group]) for group in ordered])
                    ranks[arm] = [group[0].get(f"{arm}_rank") for group in ordered]
                    survived = np.asarray([value is not None for value in ranks[arm]], bool)
                    metrics.append({
                        "cohort": cohort, "policy": policy, "regime": regime, "arm": arm,
                        "identities": len(ordered), "mrr_at_25": float(values[arm].mean()),
                        "candidate_survival": int(survived.sum()),
                        "conditional_mrr_at_25": float(values[arm][survived].mean()) if survived.any() else 0.0,
                        "hit_at_1": float(np.mean([value is not None and value <= 1 for value in ranks[arm]])),
                        "hit_at_25": float(np.mean([value is not None and value <= 25 for value in ranks[arm]])),
                    })
                if "S" in values:
                    for arm, vector in values.items():
                        if arm == "S":
                            continue
                        comparisons.append({"cohort": cohort, "policy": policy, "regime": regime,
                                            "contrast": f"{arm}_minus_S", "identities": len(vector),
                                            **bootstrap(vector - values["S"], seed=seed, resamples=resamples)})
    return metrics, comparisons
