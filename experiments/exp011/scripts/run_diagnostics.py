"""Run the frozen EXP011 profile or 256-identity exposed diagnostic replay."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp011"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_011")
EXP010 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1/fresh")
SOURCE = PRIVATE / "deps/mist"
PYDEPS = PRIVATE / "deps/python"
CHECKPOINT = PRIVATE / "models/mist_msg/mist_fp.ckpt"

sys.path.insert(0, str(EXP))
from casmi_exp011.mist_runtime import MODEL_SHA256, digest, rerank, selected_h_views
from casmi_exp011.scoring import paired_identity_bootstrap, reciprocal_rank, rerank_formula_positions, score_array_from_order


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True, default=str) + "\n")
    temporary.replace(path)


def identity_hash(identity: str) -> str:
    return hashlib.sha256(f"exp011|20261002|diagnostic|{identity}".encode()).hexdigest()


def selected_identities(limit: int) -> tuple[list[str], list[str]]:
    frame = pq.read_table(EXP010 / "splits/assignments.parquet").to_pandas()
    frame = frame[frame.cohort.astype(str) == "development"].copy()
    frame["hash"] = frame.identity.astype(str).map(identity_hash)
    frame = frame.sort_values(["hash", "identity"], kind="mergesort")
    diagnostic = frame.identity.astype(str).tolist()[:256]
    if limit >= 256:
        return diagnostic, []
    regular = diagnostic[:32]
    # Stress selection uses frozen input metadata only: high precursor-neutral
    # mass, then view-bin and the preregistered identity hash.  No answer rank,
    # candidate membership, or score is read.
    remaining = frame[~frame.identity.astype(str).isin(regular)].copy()
    remaining = remaining.sort_values(["neutral_mass", "view_bin", "hash"], ascending=[False, False, True], kind="mergesort")
    stress = remaining.identity.astype(str).tolist()[:16]
    combined = (regular + stress)[:limit]
    return combined, stress


def raw_paths() -> list[Path]:
    paths = []
    for shard in range(4):
        receipt = json.loads((EXP010 / f"features/parts/shard-{shard}/latest.json").read_text())
        path = Path(receipt["path"]) / "raw.pkl"
        if digest(path) != receipt["raw_sha256"]:
            raise RuntimeError(f"EXP010 parent cache hash mismatch: {path}")
        paths.append(path)
    return paths


def load_parent(identities: set[str]) -> tuple[list[dict[str, Any]], dict[str, np.ndarray], dict[str, Any], dict[str, dict[str, Any]], dict[str, list[int]]]:
    recs: list[dict[str, Any]] = []
    g_scores: dict[str, np.ndarray] = {}
    context: dict[str, dict[str, Any]] = {}
    expected_orders: dict[str, list[int]] = {}
    pool = None
    pool_hash = None
    for path in raw_paths():
        with path.open("rb") as stream:
            payload = pickle.load(stream)
        current_hash = hashlib.sha256(np.asarray(payload["pool"]["keys"], dtype=str).tobytes()).hexdigest()
        if pool_hash is None:
            pool, pool_hash = payload["pool"], current_hash
        elif current_hash != pool_hash:
            raise RuntimeError("EXP010 shard candidate pools differ")
        for record in payload["recs"]:
            mid = str(record["mid"])
            item = payload["context"].get(mid)
            if not item or item["cohort"] != "development" or str(item["identity"]) not in identities:
                continue
            recs.append(record)
            context[mid] = dict(item)
            expected = [int(value) for value in payload["orders"].get(mid, [])]
            expected_orders[mid] = expected
            if expected:
                g_scores[mid] = score_array_from_order(expected, record["cand"])
    if pool is None:
        raise RuntimeError("no parent caches loaded")
    return recs, g_scores, pool, context, expected_orders


def key_order(order: list[int], pool: dict[str, np.ndarray]) -> list[str]:
    return [str(pool["keys"][candidate]) for candidate in order]


def metric(rows: list[dict[str, Any]], arm: str) -> dict[str, Any]:
    values = np.asarray([row[f"{arm}_mrr"] for row in rows], dtype=float)
    by_source: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        by_source[row["query_source"]].append(float(row[f"{arm}_mrr"]))
    return {
        "mrr25": float(values.mean()),
        "hit1": float(np.mean(values == 1.0)),
        "coverage25": float(np.mean(values > 0)),
        "source_macro_mrr25": float(np.mean([np.mean(values) for _, values in sorted(by_source.items())])),
        "queries": len(rows),
    }


def rank_bucket(rank: int | None, catalog_present: bool) -> str:
    if rank is None:
        return "mass-filtered_or_unscored" if catalog_present else "catalog-absent"
    if rank == 1:
        return "1"
    if rank <= 25:
        return "2-25"
    if rank <= 32:
        return "26-32"
    if rank <= 256:
        return "33-256"
    return "beyond-prefix"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("profile", "diagnostic"), required=True)
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()
    limit = 48 if args.mode == "profile" else 256
    identities, stress = selected_identities(limit)
    started = time.time()
    recs, g_scores, pool, context, expected_orders = load_parent(set(identities))
    if set(context) != {f"development|{identity}|{regime}" for identity in identities for regime in ("R1", "R2")}:
        missing = sorted({f"development|{identity}|{regime}" for identity in identities for regime in ("R1", "R2")} - set(context))
        raise RuntimeError(f"diagnostic parent cache is incomplete: {missing[:5]}")
    # Consequential disabled-adapter parity: reconstructed G scores must recover
    # every complete saved G order, not only its top 25.
    for record in recs:
        mid = str(record["mid"])
        if not expected_orders[mid]:
            continue
        reconstructed = np.asarray(record["cand"])[np.argsort(-g_scores[mid], kind="mergesort")]
        seen, unique = set(), []
        for candidate in reconstructed:
            identity = str(pool["keys"][int(candidate)])
            if identity not in seen:
                seen.add(identity); unique.append(int(candidate))
        if unique != expected_orders[mid]:
            raise RuntimeError(f"disabled MIST does not reproduce complete G order: {mid}")
    cache_dir = PRIVATE / "cache/subformulae"
    output, diagnostics, detail = rerank(
        recs,
        g_scores,
        pool,
        CHECKPOINT,
        cache_dir,
        source_root=SOURCE,
        python_dependencies=PYDEPS,
        device=args.device,
        batch_size=32,
    )
    rows = []
    top32_rows = []
    oracle_rows = []
    breakdown: dict[str, Counter] = defaultdict(Counter)
    transitions = Counter()
    catalog_keys = set(map(str, pool["keys"]))
    for record in recs:
        mid = str(record["mid"]); item = context[mid]; answer = str(item["identity"])
        g_order = key_order(expected_orders[mid], pool)
        current = detail.get(mid, {"final_order": expected_orders[mid], "groups": [], "formula_scores": {}})
        m_order = key_order(current["final_order"], pool)
        g_mrr, g_rank = reciprocal_rank(answer, g_order)
        m_mrr, m_rank = reciprocal_rank(answer, m_order)
        catalog_present = answer in catalog_keys
        row = {"mid": mid, **item, "g_mrr": g_mrr, "m_mrr": m_mrr, "g_rank": g_rank, "m_rank": m_rank,
               "valid_h_views": len(selected_h_views(record)), "catalog_present": catalog_present,
               "g_rank_bucket": rank_bucket(g_rank, catalog_present)}
        rows.append(row)
        relation = "improved" if m_mrr > g_mrr else "worsened" if m_mrr < g_mrr else "tied"
        breakdown["overall"][relation] += 1
        breakdown[f"regime:{item['regime']}"][relation] += 1
        breakdown[f"source:{item['query_source']}"][relation] += 1
        breakdown[f"g_rank:{rank_bucket(g_rank, catalog_present)}"][relation] += 1
        breakdown["supported_positive" if row["valid_h_views"] else "negative_or_no_h_fallback"][relation] += 1
        for instrument in sorted(set(map(str, record.get("instruments", [])))) or ["unknown"]:
            breakdown[f"instrument:{instrument}"][relation] += 1
        if g_mrr == 0 and m_mrr > 0:
            transitions["improved_from_zero"] += 1
        elif g_mrr > 0 and m_mrr == 0:
            transitions["worsened_to_zero"] += 1
        elif 0 < m_mrr < g_mrr:
            transitions["worsened_within_top25"] += 1
        elif 0 < g_mrr < m_mrr:
            transitions["improved_within_top25"] += 1
        elif g_mrr == m_mrr == 0:
            transitions["tied_zero"] += 1
        else:
            transitions["tied_nonzero"] += 1

        groups32 = []
        for formula, candidates, positions in current["groups"]:
            kept = [(candidate, position) for candidate, position in zip(candidates, positions, strict=True) if position < 32]
            if len(kept) >= 2:
                groups32.append((formula, [candidate for candidate, _ in kept], [position for _, position in kept]))
        top32, _ = rerank_formula_positions(expected_orders[mid], groups32, current["formula_scores"])
        top32_mrr, _ = reciprocal_rank(answer, key_order(top32, pool))
        top32_rows.append({**row, "m_mrr": top32_mrr})

        oracle = list(expected_orders[mid])
        for _, candidates, positions in current["groups"]:
            answer_candidates = [candidate for candidate in candidates if str(pool["keys"][candidate]) == answer]
            if answer_candidates:
                answer_candidate = answer_candidates[0]
                current = oracle.index(answer_candidate)
                earliest = min(positions)
                oracle[current], oracle[earliest] = oracle[earliest], oracle[current]
                break
        oracle_mrr, _ = reciprocal_rank(answer, key_order(oracle, pool))
        if oracle_mrr + 1e-12 < g_mrr:
            raise RuntimeError(f"within-formula oracle fell below G: {mid}")
        oracle_rows.append({**row, "m_mrr": oracle_mrr})

    groups = {}
    for regime in ("R1", "R2", "ALL"):
        subset = rows if regime == "ALL" else [row for row in rows if row["regime"] == regime]
        g_metric, m_metric = metric(subset, "g"), metric(subset, "m")
        groups[regime] = {
            "G": g_metric,
            "M": m_metric,
            "delta_mrr25": m_metric["mrr25"] - g_metric["mrr25"],
            "delta_source_macro_mrr25": m_metric["source_macro_mrr25"] - g_metric["source_macro_mrr25"],
            "paired_identity_bootstrap": paired_identity_bootstrap(subset, seed=20261002),
            "improved": sum(row["m_mrr"] > row["g_mrr"] for row in subset),
            "worsened": sum(row["m_mrr"] < row["g_mrr"] for row in subset),
            "tied": sum(row["m_mrr"] == row["g_mrr"] for row in subset),
        }
    result = {
        "stage": args.mode,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "selection": {
            "identities": len(identities),
            "identity_sha256": hashlib.sha256("\n".join(identities).encode()).hexdigest(),
            "hash_rule": "sha256(UTF8(exp011|20261002|diagnostic|identity)), ascending hex then identity",
            "stress_identities": stress,
            "labels_not_used_for_selection": True,
        },
        "parent": {
            "queries": len(recs),
            "disabled_adapter_complete_order_parity": True,
            "source": "EXP010 correction_v1 fresh development parent captures",
        },
        "metrics": groups,
        "top32_local_only": {"G": metric(top32_rows, "g"), "M": metric(top32_rows, "m")},
        "within_formula_oracle": {"G": metric(oracle_rows, "g"), "oracle": metric(oracle_rows, "m")},
        "breakdown": {key: dict(value) for key, value in sorted(breakdown.items())},
        "mrr_transitions": dict(transitions),
        "runtime": {"wall_seconds": time.time() - started, "device": args.device},
        "mist": diagnostics,
        "model_sha256": MODEL_SHA256,
        "limitations": [
            "The 256 identities are exposed diagnostics inherited from EXP010 correction-v1, not fresh confirmation.",
            "R1/R2 remove reference leakage but cannot remove unknown frozen-model pretraining exposure.",
            "The deployment catalog remains frozen and may contain query-source-only structures locally.",
            "M can only move same-formula candidates in G's first 256 positions and only for genuine protonated positive views.",
        ],
    }
    destination = PRIVATE / f"runs/{args.mode}/result.json"
    atomic_json(destination, result)
    receipt = {"path": str(destination), "sha256": digest(destination), "metrics": groups, "runtime": result["runtime"], "mist": diagnostics}
    atomic_json(EXP / f"manifests/{args.mode}.json", receipt)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
