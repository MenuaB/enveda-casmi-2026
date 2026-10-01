"""Apply EXP010's frozen confirmation veto and coverage accounting once."""
from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from casmi_exp010.scoring import error_bucket, identity_grouped_bootstrap, reciprocal_rank

ROOT = Path(__file__).resolve().parents[3]
BASE_EXP = ROOT / "experiments/exp010"
PRIVATE = Path(os.environ.get("EXP010_PRIVATE_ROOT", "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010"))


def main() -> None:
    spec = json.loads((BASE_EXP / "config.json").read_text())
    evaluation = json.loads((PRIVATE / "evaluation/confirmation.json").read_text())
    rows = [json.loads(line) for line in (PRIVATE / "features/rows.jsonl").read_text().splitlines() if line]
    queries = [json.loads(line) for line in (PRIVATE / "features/queries.jsonl").read_text().splitlines() if line]
    outcome: dict[str, object] = {"confirmation": {}, "development": {}, "coverage": {}, "decision": {}}
    for cohort in ("development", "confirmation"):
        records = list(evaluation["groups"][cohort]["rows"])
        by_regime: dict[str, list[dict[str, object]]] = defaultdict(list)
        for row in records:
            by_regime[str(row["regime"])].append(row)
        for regime, group in sorted(by_regime.items()):
            g = [float(row["g_mrr"]) for row in group]
            c = [float(row["c_mrr"]) for row in group]
            outcome[cohort][regime] = {
                "identities": len(group), "g_identity_mrr": float(np.mean(g)), "c_identity_mrr": float(np.mean(c)),
                "paired": identity_grouped_bootstrap(group, seed=20260929),
                "changed_rows": sum(row["reason"] == "reranked" for row in group),
                "fallback_reasons": dict(sorted(Counter(str(row["reason"]) for row in group).items())),
            }
    confirmation = outcome["confirmation"]
    veto = spec["submission"]["catastrophic_loss_veto"]
    catastrophic = all(
        int(confirmation[regime]["identities"]) >= int(veto["min_confirmation_identities_per_regime"])
        and float(confirmation[regime]["paired"]["delta"]) <= float(veto["delta_identity_mrr_lte"])
        and float(confirmation[regime]["paired"]["high"]) < 0.0
        for regime in spec["cohorts"]["regimes"]
    )
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        grouped[str(row["query_id"])].append(row)
    evaluated = {str(row["query_id"]): row for cohort in ("development", "confirmation")
                 for row in evaluation["groups"][cohort]["rows"]}
    coverage = Counter(); ranking = Counter()
    oracle_credit = actual_g = actual_c = 0.0; rank_2_25_rr_loss = 0.0
    coverage_count = 0
    for first in queries:
        if str(first["cohort"]) not in {"development", "confirmation"}:
            continue
        group = grouped.get(str(first["query_id"]), [])
        if str(first["query_id"]) not in evaluated:
            raise RuntimeError(f"evaluation alignment failure for {first['query_id']}")
        result = evaluated[str(first["query_id"])]
        coverage_count += 1
        bucket = error_bucket({**first, "c_mrr": result["c_mrr"]})
        coverage[bucket] += 1
        actual_g += float(result["g_mrr"]); actual_c += float(result["c_mrr"])
        g_rank = result["g_rank"]
        if g_rank == 1: ranking["g_top1"] += 1
        elif g_rank is not None and 2 <= int(g_rank) <= 25:
            ranking["g_rank_2_25"] += 1; rank_2_25_rr_loss += 1.0 - 1.0 / int(g_rank)
        else: ranking["g_not_top25"] += 1
        supported = {str(item["candidate"]) for item in group if item["supported"]}
        if str(first["answer_identity"]) not in supported:
            ranking["unsupported_evidence_records"] += 1
            # Unsupported answers cannot be promoted by C, so preserve G credit.
            oracle_credit += float(result["g_mrr"])
        else:
            supported_positions = [index for index, candidate in enumerate(first["g_order"][:32]) if str(candidate) in supported]
            movable = 1.0 / (min(supported_positions) + 1) if supported_positions and min(supported_positions) < 25 else 0.0
            oracle_credit += max(float(result["g_mrr"]), movable)
    if oracle_credit + 1e-12 < actual_g:
        raise RuntimeError("supported-position oracle must preserve or exceed actual G credit")
    outcome["coverage"] = {"denominator": coverage_count, "buckets": dict(sorted(coverage.items())),
                           "unique_identities": len({str(row["identity"]) for row in queries if str(row["cohort"]) in {"development", "confirmation"}}),
                           "g_mrr": actual_g / coverage_count, "c_mrr": actual_c / coverage_count,
                           "oracle_earliest_supported_g_position_mrr": oracle_credit / coverage_count,
                           "ranking": {**dict(sorted(ranking.items())), "rank_2_25_reciprocal_rank_loss": rank_2_25_rr_loss}}
    dev_changed = sum(int(value["changed_rows"]) for value in outcome["development"].values())
    outcome["decision"] = {
        "catastrophic_confirmation_veto": catastrophic,
        "development_no_op": dev_changed == 0,
        "action": "do_not_submit_veto" if catastrophic else "submit_C_after_deployment_parity",
        "rationale": "both regimes satisfy the frozen catastrophic-loss rule" if catastrophic else "the frozen policy requires a valid C submission",
    }
    destination = PRIVATE / "evaluation" / "assessment.json"
    destination.write_text(json.dumps(outcome, indent=2) + "\n")


if __name__ == "__main__":
    main()
