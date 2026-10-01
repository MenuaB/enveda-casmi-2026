"""Convert frozen parent shard captures into the fixed EXP010 candidate schema."""
from __future__ import annotations

import hashlib
import json
import math
import os
import pickle
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp010"
PRIVATE = Path(os.environ.get("EXP010_PRIVATE_ROOT", "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010"))


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""): h.update(block)
    return h.hexdigest()


def unique_order(candidates: np.ndarray, scores: np.ndarray, keys: np.ndarray) -> list[int]:
    out, seen = [], set()
    for candidate in candidates[np.argsort(-scores, kind="mergesort")]:
        key = str(keys[int(candidate)])
        if key not in seen: seen.add(key); out.append(int(candidate))
    return out


def main() -> None:
    spec = json.loads((EXP / "config.json").read_text()); names = spec["features"]["ordered_names"]
    output = PRIVATE / "features"; output.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    queries: list[dict[str, object]] = []
    parts = []
    for shard in range(spec["limits"]["concurrent_local_gpus"]):
        receipt_path = output / "parts" / f"shard-{shard}" / "latest.json"
        if not receipt_path.is_file(): raise RuntimeError(f"shard {shard} has no successful receipt")
        receipt = json.loads(receipt_path.read_text()); raw_path = Path(receipt["path"]) / "raw.pkl"
        if digest(raw_path) != receipt["raw_sha256"]: raise RuntimeError(f"shard {shard} raw cache hash mismatch")
        parts.append(receipt["raw_sha256"])
        with raw_path.open("rb") as stream: payload = pickle.load(stream)
        keys = payload["pool"]["keys"]
        catalog_keys = set(map(str, keys))
        for rec in payload["recs"]:
            mid = str(rec["mid"]); context = payload["context"][mid]
            if mid not in payload["baseline"]:
                queries.append({"query_id": mid, **context, "answer_identity": context["identity"],
                                "b_order": [], "g_order": [], "answer_supported": False,
                                "candidate_count": 0, "valid_query": bool(len(rec["cand"])),
                                "catalog_answer_present": context["identity"] in catalog_keys,
                                "local_source_excluded": False, "mass_answer_present": False,
                                "top32_answer_present": False, "parent_output": "unscored_fallback"})
                continue
            b = unique_order(rec["cand"], payload["baseline"][mid], keys); g = payload["orders"][mid]
            b_keys, g_keys = [str(keys[item]) for item in b], [str(keys[item]) for item in g]
            b_pos = {candidate: index + 1 for index, candidate in enumerate(b)}; g_pos = {candidate: index + 1 for index, candidate in enumerate(g)}
            raw_pos = {int(candidate): index for index, candidate in enumerate(rec["cand"])}; maximum = float(np.max(payload["baseline"][mid])) if len(rec["cand"]) else 0.0
            state_count = len(set(zip(rec.get("adducts", []), rec.get("instruments", []))))
            positive_fraction = float(np.mean(np.asarray(rec.get("modes", [])) > 0)) if len(rec.get("modes", [])) else 0.0
            answer_supported = any(str(keys[candidate]) == context["identity"] and candidate in payload["evidence"].get(mid, {}) for candidate in b[:32])
            coverage = {
                "valid_query": bool(len(rec["cand"])),
                "catalog_answer_present": context["identity"] in catalog_keys,
                # Parent B's frozen catalog contains no query-source candidate
                # removal, so this category is explicitly false for this arm.
                "local_source_excluded": False,
                "mass_answer_present": context["identity"] in b_keys,
                "top32_answer_present": context["identity"] in b_keys[:32],
            }
            queries.append({"query_id": mid, **context, "answer_identity": context["identity"],
                            "b_order": b_keys, "g_order": g_keys, "answer_supported": answer_supported,
                            "candidate_count": len(b[:32]), **coverage, "parent_output": "scored"})
            for candidate in b[:32]:
                index = raw_pos[candidate]; values = payload["evidence"].get(mid, {}).get(candidate)
                feature = {name: float("nan") for name in names}
                feature.update({"b_rank": float(b_pos[candidate]), "g_rank": float(g_pos.get(candidate, len(g) + 1)),
                                "b_score": float(payload["baseline"][mid][index]), "b_score_minus_max": float(payload["baseline"][mid][index] - maximum),
                                "b_fp_ranker_score": float(payload["s_pv"][mid][index]), "b_analogue_ranker_score": float(payload["s_ours"][mid][index]),
                                "candidate_direct": float(rec["lib"][index]), "query_max_direct": float(np.max(rec["lib"])) if len(rec["lib"]) else 0.,
                                "baseline_fragment": float(rec["frag"][index]), "log1p_view_count": math.log1p(len(rec.get("specs", []))),
                                "log1p_state_count": math.log1p(state_count), "positive_view_fraction": positive_fraction,
                                "inferred_neutral_mass": float(rec.get("target", float("nan")))})
                if values:
                    feature.update(values); feature.update({"missing_e10": float(not np.isfinite(feature["cosine_e10"])), "missing_e20": float(not np.isfinite(feature["cosine_e20"])), "missing_e40": float(not np.isfinite(feature["cosine_e40"]))})
                supported = bool(values) and all(np.isfinite(feature[name]) for name in names if name not in spec["features"]["optional_nan"])
                rows.append({"query_id": mid, **context, "candidate": str(keys[candidate]), "supported": supported,
                             "answer": int(str(keys[candidate]) == context["identity"]), "answer_in_supported": answer_supported,
                             "candidate_count": len(b[:32]), "g_position": g_pos.get(candidate, len(g) + 1),
                             "answer_identity": context["identity"], "b_order": b_keys, "g_order": g_keys,
                             **coverage, "feature": feature})
    path = output / "rows.jsonl"
    path.write_text("".join(json.dumps(row, allow_nan=True, separators=(",", ":")) + "\n" for row in rows))
    query_path = output / "queries.jsonl"
    query_path.write_text("".join(json.dumps(row, allow_nan=True, separators=(",", ":")) + "\n" for row in queries))
    receipt = {"schema_version": spec["features"]["schema_version"], "rows": len(rows), "rows_sha256": digest(path),
               "queries": len(queries), "queries_sha256": digest(query_path),
               "supported_rows": sum(bool(row["supported"]) for row in rows), "parent_parts": parts}
    (output / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__": main()
