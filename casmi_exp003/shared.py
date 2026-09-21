"""Shared, label-free inference semantics used locally and in Kaggle packaging."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from casmi_exp001.adducts import AdductError, get_adduct, neutral_mass_from_precursor_mz


FEATURE_NAMES: tuple[str, ...] = (
    "direct", "direct_rank", "direct_max", "direct_delta_max", "direct_present",
    "analogue_power", "analogue_rank", "analogue_max", "analogue_delta_max",
    "analogue_linear", "analogue_best_tanimoto", "analogue_top_tanimoto",
    "analogue_mean_tanimoto", "analogue_top_similarity", "log_candidate_count",
    "fingerprint_raw_z", "fingerprint_raw_rank", "fingerprint_raw_delta_max",
    "fingerprint_corrected_z", "fingerprint_corrected_rank", "fingerprint_is_max",
    "fragment", "fragment_rank", "fragment_delta_max", "fragment_z",
)


class SharedSemanticsError(ValueError):
    pass


def normalized_polarity(value: object) -> str | None:
    text = str(value or "").strip().lower()
    if text in {"positive", "pos", "+"}:
        return "positive"
    if text in {"negative", "neg", "-"}:
        return "negative"
    return None


def usable_views(rows: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Filter spectra and aligned metadata, then retain one physical ion state.

    The first individually valid view in stable ``view_rank`` order is the
    anchor. Only views with the same exact adduct and polarity enter mass,
    encoder, direct, analogue and fragment channels. Unsupported or empty views
    never leave behind detached metadata.
    """
    ordered = sorted((dict(row) for row in rows), key=lambda row: (int(row.get("view_rank", 0)), int(row.get("row_index", 0))))
    valid: list[dict[str, Any]] = []
    reasons: dict[str, int] = {}
    for row in ordered:
        try:
            get_adduct(row.get("adduct"))
            neutral = neutral_mass_from_precursor_mz(row.get("precursor_mz"), row.get("adduct"))
        except (AdductError, TypeError, ValueError):
            reasons["unsupported_adduct_or_precursor"] = reasons.get("unsupported_adduct_or_precursor", 0) + 1
            continue
        mz = np.asarray(row.get("ms2_mzs", []), dtype=np.float32)
        intensity = np.nan_to_num(np.asarray(row.get("ms2_normalized_intensities", []), dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
        if mz.ndim != 1 or intensity.ndim != 1 or len(mz) != len(intensity) or not len(mz) or intensity.max(initial=0.0) <= 0:
            reasons["empty_or_misaligned_spectrum"] = reasons.get("empty_or_misaligned_spectrum", 0) + 1
            continue
        polarity = normalized_polarity(row.get("ionization_mode"))
        if polarity is None:
            reasons["unsupported_polarity"] = reasons.get("unsupported_polarity", 0) + 1
            continue
        row["neutral_mass"] = float(neutral)
        row["normalized_polarity"] = polarity
        valid.append(row)
    if not valid:
        return [], {"input_views": len(rows), "individually_valid_views": 0, "retained_views": 0, "excluded": reasons, "status": "no_usable_views"}
    anchor = valid[0]
    anchor_instrument = str(anchor.get("instrument_type") or "").strip()
    retained = [row for row in valid if row["adduct"] == anchor["adduct"]
                and row["normalized_polarity"] == anchor["normalized_polarity"]
                and str(row.get("instrument_type") or "").strip() == anchor_instrument]
    incompatible = len(valid) - len(retained)
    if incompatible:
        reasons["heterogeneous_physical_state"] = reasons.get("heterogeneous_physical_state", 0) + incompatible
    return retained, {
        "input_views": len(rows), "individually_valid_views": len(valid), "retained_views": len(retained),
        "excluded": reasons, "status": "supported", "anchor_adduct": anchor["adduct"],
        "anchor_polarity": anchor["normalized_polarity"],
        "anchor_instrument": anchor_instrument,
        "neutral_mass": float(np.median([row["neutral_mass"] for row in retained])),
    }


def source_eligible(sources: object, query_source: str) -> bool:
    if sources is None:
        return True
    return any(str(source) != str(query_source) for source in sources)


def candidate_indices(*, sorted_masses: np.ndarray, sources: np.ndarray, target_mass: float,
                      query_source: str, tight_ppm: float = 10.0,
                      fallback_ppm: float = 30.0) -> tuple[np.ndarray, str]:
    """Choose source-eligible candidates, deciding fallback after filtering."""
    mass = np.asarray(sorted_masses, dtype=float)
    if mass.ndim != 1 or len(mass) != len(sources) or np.any(mass[1:] < mass[:-1]):
        raise SharedSemanticsError("Candidate masses/sources must be aligned and sorted")
    for ppm, label in ((tight_ppm, "tight"), (fallback_ppm, "fallback")):
        tol = float(target_mass) * float(ppm) / 1e6
        lo = int(np.searchsorted(mass, target_mass - tol, side="left"))
        hi = int(np.searchsorted(mass, target_mass + tol, side="right"))
        selected = np.fromiter((i for i in range(lo, hi) if source_eligible(sources[i], query_source)), dtype=np.int64)
        if len(selected):
            return selected, label
    return np.empty(0, dtype=np.int64), "empty"


def stable_ranked_identities(identities: Sequence[object], scores: Sequence[float], top_k: int | None = None) -> list[str]:
    ids = np.asarray([str(value) for value in identities], dtype=str)
    score = np.asarray(scores, dtype=float)
    if len(ids) != len(score) or not np.isfinite(score).all():
        raise SharedSemanticsError("Ranking inputs are misaligned or nonfinite")
    if len(set(ids.tolist())) != len(ids):
        raise SharedSemanticsError("Candidates must be deduplicated by scored identity")
    ranked = ids[np.lexsort((ids, -score))].tolist()
    return ranked if top_k is None else ranked[:top_k]


def deterministic_uniform_negatives(identity: str, regime: str, candidate_ids: Sequence[object], *,
                                    maximum: int = 32, seed: int = 20260918) -> np.ndarray:
    ids = np.asarray(candidate_ids, dtype=object)
    positive = np.flatnonzero(ids == identity)
    if len(positive) != 1:
        return np.empty(0, dtype=np.int64)
    negatives = np.flatnonzero(ids != identity)
    if not len(negatives):
        return np.empty(0, dtype=np.int64)
    digest = hashlib.sha256(f"{seed}|{identity}|{regime}|uniform".encode()).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    return np.sort(rng.choice(negatives, size=min(maximum, len(negatives)), replace=False))


def cache_key(*, asset_hashes: Mapping[str, str], shared_code_sha256: str,
              regime: str, fold: str, excluded_identities: Iterable[str],
              query_source: str, content_hashes: Iterable[str]) -> str:
    payload = {
        "asset_hashes": dict(sorted(asset_hashes.items())), "shared_code_sha256": shared_code_sha256,
        "regime": regime, "fold": fold, "excluded_identities": sorted(set(excluded_identities)),
        "query_source": query_source, "content_hashes": sorted(set(content_hashes)),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def reciprocal_rank(answer: str, ranked: Sequence[str], top_k: int = 25) -> tuple[float, int | None]:
    try:
        rank = list(ranked).index(answer) + 1
    except ValueError:
        return 0.0, None
    return (1.0 / rank if rank <= top_k else 0.0), rank


def paired_bootstrap(left: Sequence[float], right: Sequence[float], *, seed: int = 20260919,
                     resamples: int = 2000) -> dict[str, float]:
    a, b = np.asarray(left, float), np.asarray(right, float)
    if a.shape != b.shape or a.ndim != 1 or not len(a):
        raise SharedSemanticsError("Paired bootstrap inputs must be nonempty and aligned")
    delta = b - a
    rng = np.random.default_rng(seed)
    draws = np.asarray([delta[rng.integers(0, len(delta), len(delta))].mean() for _ in range(resamples)])
    return {"delta_mrr_at_25": float(delta.mean()), "low": float(np.quantile(draws, 0.025)), "high": float(np.quantile(draws, 0.975))}


@dataclass(frozen=True)
class FailureAccounting:
    declared: int
    metadata_view_supported: int
    full_catalog_answer_present: int
    mass_filter_answer_present: int
    scorer_input_answer_present: int
    top25_answer_present: int

    def validate(self) -> None:
        values = (self.declared, self.metadata_view_supported, self.full_catalog_answer_present,
                  self.mass_filter_answer_present, self.scorer_input_answer_present, self.top25_answer_present)
        if any(value < 0 for value in values) or any(a < b for a, b in zip(values, values[1:])):
            raise SharedSemanticsError("Failure-accounting stages must be nonincreasing")
