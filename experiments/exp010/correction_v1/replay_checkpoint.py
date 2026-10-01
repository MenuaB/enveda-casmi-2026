"""Replay the immutable original C checkpoint on corrected, exposed panels."""
from __future__ import annotations

import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path

import numpy as np
import xgboost as xgb

from casmi_exp010.scoring import c_order, identity_grouped_bootstrap, reciprocal_rank, source_macro_mrr

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "experiments/exp010"
PRIVATE = Path(os.environ["EXP010_PRIVATE_ROOT"])


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def legacy_order(g_order: list[str], supported: set[str], predicted: dict[str, float], b_order: list[str]) -> list[str]:
    """The committed pre-correction slot traversal, retained only for audit."""
    positions = {value: index for index, value in enumerate(g_order[:32])}
    candidates = [value for value in b_order[:32] if value in supported and value in positions]
    if len(candidates) < 2:
        return list(g_order)
    values = np.asarray([predicted.get(value, np.nan) for value in candidates], float)
    if not np.isfinite(values).all() or np.all(values == values[0]):
        return list(g_order)
    result = list(g_order)
    for position, candidate in zip([positions[value] for value in candidates],
                                   sorted(candidates, key=lambda value: -predicted[value]), strict=True):
        result[position] = candidate
    return result


def summarize(rows: list[dict[str, object]], arm: str) -> dict[str, float]:
    values = np.asarray([float(row[f"{arm}_mrr"]) for row in rows], float)
    return {"identity_mrr": float(values.mean()), "source_macro_mrr": source_macro_mrr(rows, arm),
            "top1": float(np.mean(values == 1)), "top5": float(np.mean(values >= .2)), "top25": float(np.mean(values > 0))}


def main() -> None:
    spec = json.loads((BASE / "config.json").read_text())
    original_fit = json.loads((BASE / "manifests/fit.json").read_text())
    model_path = Path(original_fit["model"]["path"])
    if sha256(model_path) != original_fit["model"]["sha256"]:
        raise RuntimeError("original checkpoint hash mismatch")
    rows = [json.loads(line) for line in (PRIVATE / "features/rows.jsonl").read_text().splitlines() if line]
    queries = [json.loads(line) for line in (PRIVATE / "features/queries.jsonl").read_text().splitlines() if line]
    names = spec["features"]["ordered_names"]
    model = xgb.XGBRanker(); model.load_model(model_path)
    output: dict[str, object] = {"kind": "exposed_diagnostic_replay", "checkpoint": original_fit["model"], "groups": {}}
    by_query: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        by_query[str(row["query_id"])].append(row)
    for cohort in ("development", "confirmation"):
        result = []
        for query in (row for row in queries if row["cohort"] == cohort):
            group = by_query.get(str(query["query_id"]), [])
            supported = [row for row in group if row["supported"]]
            if supported:
                matrix = np.asarray([[float(row["feature"][name]) for name in names] for row in supported], np.float32)
                values = model.predict(matrix, iteration_range=(0, int(original_fit["selected_trees"])))
                prediction = {str(row["candidate"]): float(value) for row, value in zip(supported, values, strict=True)}
            else:
                prediction = {}
            fixed, reason = c_order(query["g_order"], prediction, prediction, b_order=query["b_order"])
            # c_order's second argument is the supported candidate set; a mapping
            # is iterable over its candidate keys and keeps this call concise.
            old = legacy_order(query["g_order"], set(prediction), prediction, query["b_order"])
            g_mrr, g_rank = reciprocal_rank(query["answer_identity"], query["g_order"])
            fixed_mrr, fixed_rank = reciprocal_rank(query["answer_identity"], fixed)
            old_mrr, old_rank = reciprocal_rank(query["answer_identity"], old)
            result.append({"identity": query["identity"], "query_id": query["query_id"], "query_source": query["query_source"], "regime": query["regime"],
                           "g_mrr": g_mrr, "g_rank": g_rank, "legacy_mrr": old_mrr, "legacy_rank": old_rank,
                           "c_mrr": fixed_mrr, "c_rank": fixed_rank, "reason": reason,
                           "ordering_changed": fixed != old})
        legacy_rows = [{**row, "c_mrr": row["legacy_mrr"]} for row in result]
        output["groups"][cohort] = {"G": summarize(result, "g"), "legacy_order_C": summarize(legacy_rows, "c"),
                                      "corrected_C": summarize(result, "c"), "paired_G_to_corrected_C": identity_grouped_bootstrap(result, seed=20261001),
                                      "ordering_changed_rows": sum(bool(row["ordering_changed"]) for row in result), "rows": result}
    target = PRIVATE / "replay" / "checkpoint_comparison.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"path": str(target), "sha256": sha256(target)}, indent=2))


if __name__ == "__main__":
    main()
