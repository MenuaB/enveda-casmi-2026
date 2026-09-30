"""EXP010 evidence capture using the frozen EXP009 GLACIER prediction path."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np

ENERGIES = (10.0, 20.0, 40.0)


def _match(predicted: tuple[np.ndarray, np.ndarray], observed: tuple[np.ndarray, np.ndarray], precursor: float) -> dict[str, float]:
    """Frozen greedy cosine plus the plan's raw-intensity matching fractions."""
    pmz, pint = (np.asarray(value, float) for value in predicted)
    omz, oint = (np.asarray(value, float) for value in observed)
    pk = np.isfinite(pmz) & np.isfinite(pint) & (pint > 0) & (np.abs(pmz - precursor) > .01)
    ok = np.isfinite(omz) & np.isfinite(oint) & (oint > 0) & (np.abs(omz - precursor) > .01)
    pmz, pint, omz, oint = pmz[pk], pint[pk], omz[ok], oint[ok]
    root_pred, root_obs = np.sqrt(pint), np.sqrt(oint)
    pred_norm, obs_norm = float(np.linalg.norm(root_pred)), float(np.linalg.norm(root_obs))
    pairs: list[tuple[float, int, int]] = []
    for pi, mass in enumerate(pmz):
        for oi in np.flatnonzero(np.abs(omz - mass) <= .01):
            pairs.append((float(root_pred[pi] * root_obs[oi]), pi, int(oi)))
    pairs.sort(key=lambda item: (-item[0], item[1], item[2]))
    used_pred: set[int] = set(); used_obs: set[int] = set(); dot = 0.0
    for value, pi, oi in pairs:
        if pi not in used_pred and oi not in used_obs:
            used_pred.add(pi); used_obs.add(oi); dot += value
    cosine = dot / (pred_norm * obs_norm) if pred_norm and obs_norm else 0.0
    observed_total = float(oint.sum()); predicted_total = float(pint.sum())
    matched_observed = float(oint[list(used_obs)].sum()) if used_obs else 0.0
    matched_predicted = float(pint[list(used_pred)].sum()) if used_pred else 0.0
    high = omz >= .5 * precursor
    matched_high = float(oint[[index for index in used_obs if high[index]]].sum()) if used_obs else 0.0
    return {
        "cosine": cosine,
        "peak_fraction": len(used_obs) / len(omz) if len(omz) else 0.0,
        "observed_intensity_fraction": matched_observed / observed_total if observed_total else 0.0,
        "predicted_intensity_fraction": matched_predicted / predicted_total if predicted_total else 0.0,
        "observed_high_mass_intensity_fraction": matched_high / observed_total if observed_total else 0.0,
    }


def _aggregate(values: list[tuple[tuple[str, str], float]]) -> float | None:
    grouped: dict[tuple[str, str], list[float]] = defaultdict(list)
    for state, value in values:
        if np.isfinite(value): grouped[state].append(float(value))
    return float(np.mean([np.mean(item) for item in grouped.values()])) if grouped else None


def rerank_with_evidence(recs: list[dict[str, Any]], baseline_scores: dict[str, np.ndarray], pool: dict[str, np.ndarray],
                         checkpoint: str, runtime: Any, *, shortlist_k: int = 32, batch_size: int = 32) -> tuple[dict[str, list[int]], dict[str, dict[int, dict[str, float]]], dict[str, Any]]:
    """Run frozen predictions once and retain only fixed-schema candidate evidence."""
    import ms_pred.common as common

    by_mid = {record["mid"]: record for record in recs}
    baseline: dict[str, list[int]] = {}; requests: dict[tuple[int, str, str], tuple[int, str, str, str]] = {}
    states: dict[tuple[str, int], set[tuple[str, str]]] = defaultdict(set)
    valid_atoms = set(common.chem_utils.VALID_ATOM_NUM)
    unsupported = invalid = 0
    for mid, scores in baseline_scores.items():
        record = by_mid[mid]
        raw = record["cand"][np.argsort(-scores, kind="mergesort")].tolist()
        order = runtime.unique_by_key(raw, pool["keys"])
        baseline[mid] = order
        for candidate in order[:shortlist_k]:
            smiles = str(pool["smiles"][candidate])
            if not runtime._valid_structure(smiles, valid_atoms):
                invalid += 1; continue
            for adduct, original in zip(record["adducts"], record["instruments"], strict=True):
                instrument = runtime.instrument_family(original)
                if adduct not in common.ion2onehot_pos or instrument is None:
                    unsupported += 1; continue
                states[(mid, candidate)].add((adduct, instrument))
                requests.setdefault((candidate, adduct, instrument), (candidate, smiles, adduct, instrument))
    predicted, diagnostic = runtime._predict(list(requests.values()), checkpoint, batch_size, 0)
    orders: dict[str, list[int]] = {}; evidence: dict[str, dict[int, dict[str, float]]] = {}
    changed = changed_top1 = supported_candidates = scored_views = 0
    for mid, base_order in baseline.items():
        record = by_mid[mid]; candidate_evidence: dict[int, dict[str, float]] = {}; learned: dict[int, float] = {}
        for candidate in base_order[:shortlist_k]:
            all_views: list[tuple[tuple[str, str], dict[str, float], dict[float, float]]] = []
            for observed, precursor, adduct, original in zip(record["specs"], record["precursors"], record["adducts"], record["instruments"], strict=True):
                instrument = runtime.instrument_family(original)
                if (adduct, instrument) not in states.get((mid, candidate), set()): continue
                native: dict[float, dict[str, float]] = {}
                for energy in ENERGIES:
                    item = predicted.get((candidate, adduct, instrument, energy))
                    if item is not None: native[energy] = _match(item, observed, float(precursor))
                if native:
                    winning = min(native, key=lambda energy: (-native[energy]["cosine"], energy))
                    all_views.append(((adduct, instrument), native[winning], {energy: item["cosine"] for energy, item in native.items()}))
            score = _aggregate([(state, item["cosine"]) for state, item, _ in all_views])
            if score is None: continue
            learned[candidate] = score; supported_candidates += 1; scored_views += len(all_views)
            state_values: dict[tuple[str, str], list[float]] = defaultdict(list)
            for state, item, _ in all_views: state_values[state].append(item["cosine"])
            state_means = np.asarray([np.mean(item) for item in state_values.values()], float)
            values: dict[str, float] = {
                "g_cosine": score, "state_min": float(state_means.min()), "state_max": float(state_means.max()),
                "state_std": float(state_means.std()), "mean_within_state_view_std": float(np.mean([np.std(item) for item in state_values.values()])),
            }
            for energy, name in zip(ENERGIES, ("cosine_e10", "cosine_e20", "cosine_e40"), strict=True):
                current = _aggregate([(state, energies[energy]) for state, _, energies in all_views if energy in energies])
                values[name] = float(current) if current is not None else float("nan")
            for key, name in (("peak_fraction", "observed_matched_peak_fraction"),
                              ("observed_intensity_fraction", "observed_matched_intensity_fraction"),
                              ("predicted_intensity_fraction", "predicted_matched_intensity_fraction"),
                              ("observed_high_mass_intensity_fraction", "observed_high_mass_matched_intensity_fraction")):
                values[name] = _aggregate([(state, item[key]) for state, item, _ in all_views]) or 0.0
            values["supported_view_fraction"] = len(all_views) / len(record["specs"]) if record["specs"] else 0.0
            candidate_evidence[candidate] = values
        if learned:
            for candidate, values in candidate_evidence.items():
                values["cosine_margin_other"] = float(learned[candidate] - max((score for other, score in learned.items() if other != candidate), default=learned[candidate])) if len(learned) > 1 else 0.0
        supported_positions = [index for index, candidate in enumerate(base_order) if candidate in learned]
        order = list(base_order)
        if len(supported_positions) >= 2 and not np.allclose([learned[base_order[index]] for index in supported_positions], learned[base_order[supported_positions[0]]]):
            arranged = sorted((base_order[index] for index in supported_positions), key=lambda candidate: (-learned[candidate], base_order.index(candidate)))
            for index, candidate in zip(supported_positions, arranged, strict=True): order[index] = candidate
        orders[mid] = order; evidence[mid] = candidate_evidence
        changed += order != base_order; changed_top1 += bool(order) and order[0] != base_order[0]
    diagnostic.update({"queries": len(orders), "supported_candidates": supported_candidates, "scored_views": scored_views,
                       "unsupported_view_candidate_pairs": unsupported, "invalid_structures": invalid,
                       "changed_rows": changed, "changed_top1": changed_top1, "shortlist_k": shortlist_k})
    return orders, evidence, diagnostic
