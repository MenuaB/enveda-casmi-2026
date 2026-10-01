"""Frozen one-pass development/confirmation reporting for the selected C prefix."""
from __future__ import annotations

import json
import os
from collections import defaultdict
from pathlib import Path

import numpy as np

from casmi_exp010.scoring import c_order, paired_bootstrap, reciprocal_rank, source_macro_mrr

ROOT = Path(__file__).resolve().parents[3]
BASE_EXP = ROOT / "experiments/exp010"
EXP = Path(os.environ.get("EXP010_STATE_ROOT", str(BASE_EXP)))
PRIVATE = Path(os.environ.get("EXP010_PRIVATE_ROOT", "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010"))


def metrics(rows: list[dict[str, object]], arm: str) -> dict[str, object]:
    values = np.asarray([float(row[f"{arm}_mrr"]) for row in rows], float)
    return {"identity_mrr": float(values.mean()), "source_macro_mrr": source_macro_mrr(rows, arm),
            "top1": float(np.mean(values == 1)), "top5": float(np.mean(values >= .2)), "top25": float(np.mean(values > 0)), "identities": len(rows)}


def main() -> None:
    import xgboost as xgb
    spec = json.loads((BASE_EXP / "config.json").read_text()); fit = json.loads((EXP / "manifests/fit.json").read_text())
    rows = [json.loads(line) for line in (PRIVATE / "features/rows.jsonl").read_text().splitlines() if line]
    queries = [json.loads(line) for line in (PRIVATE / "features/queries.jsonl").read_text().splitlines() if line]
    names = spec["features"]["ordered_names"]; model = xgb.XGBRanker(); model.load_model(fit["model"]["path"])
    selected = int(fit["selected_trees"]); output: dict[str, object] = {"selected_trees": selected, "groups": {}}
    for cohort in ("development", "confirmation"):
        grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
        for row in rows:
            if row["cohort"] == cohort: grouped[str(row["query_id"])].append(row)
        result = []
        for query in (item for item in queries if item["cohort"] == cohort):
            group = grouped.get(str(query["query_id"]), [])
            if group:
                matrix = np.asarray([[float(row["feature"][name]) for name in names] for row in group], np.float32)
                prediction = model.predict(matrix, iteration_range=(0, selected)); mapping = {str(row["candidate"]): float(value) for row, value in zip(group, prediction, strict=True)}
            else:
                mapping = {}
            g_order = query["g_order"]
            c, reason = c_order(g_order, [row["candidate"] for row in group if row["supported"]], mapping, b_order=query["b_order"])
            g_mrr, g_rank = reciprocal_rank(query["answer_identity"], g_order); c_mrr, c_rank = reciprocal_rank(query["answer_identity"], c)
            result.append({"query_id": query["query_id"], "identity": query["identity"], "query_source": query["query_source"], "regime": query["regime"], "g_mrr": g_mrr, "c_mrr": c_mrr, "g_rank": g_rank, "c_rank": c_rank, "reason": reason})
        output["groups"][cohort] = {"G": metrics(result, "g"), "C": metrics(result, "c"),
                                      "paired": paired_bootstrap([row["g_mrr"] for row in result], [row["c_mrr"] for row in result], seed=20260929), "rows": result}
    destination = PRIVATE / "evaluation"; destination.mkdir(parents=True, exist_ok=True)
    (destination / "confirmation.json").write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__": main()
