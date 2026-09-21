"""The one shared 25-feature provider for local evaluation and deployment."""
from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np

from casmi_exp002.fragment import explain_score, fragment_masses
from casmi_exp002.spectral import clean
from casmi_exp002.v2_features import rank_features
from .reference import IndexedReferenceLibrary, SlowReferenceLibrary
from .shared import candidate_indices, usable_views


@lru_cache(maxsize=500_000)
def _fragments(smiles: str) -> tuple[float, ...]:
    return tuple(fragment_masses(smiles).tolist())


def features_for_query(*, pool: dict[str, Any], library: IndexedReferenceLibrary,
                       query_source: str, query_rows: list[dict[str, Any]], logits: np.ndarray,
                       reference_excluded_identities: set[str], query_content_hashes: set[str]) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Construct complete, label-free features before any training sampling."""
    views, audit = usable_views(query_rows)
    if not views:
        return np.empty(0, dtype=object), np.empty((0, 25), np.float32), {**audit, "status": "unsupported_views"}
    target = float(audit["neutral_mass"])
    indices, window = candidate_indices(sorted_masses=pool["mass"], sources=pool["sources"], target_mass=target,
                                         query_source=query_source, tight_ppm=10.0, fallback_ppm=30.0)
    if not len(indices):
        return np.empty(0, dtype=object), np.empty((0, 25), np.float32), {**audit, "status": "empty_candidate_window", "candidate_window": window}
    spectra = [(view["ms2_mzs"], view["ms2_normalized_intensities"]) for view in views]
    direct = library.direct_scores(target_mass=target, query_spectra=spectra, query_source=query_source,
                                   excluded_identities=reference_excluded_identities,
                                   excluded_content=query_content_hashes)
    analogues = library.analogue_scores(target_mass=target, query_spectra=spectra, query_source=query_source,
                                        excluded_identities=reference_excluded_identities,
                                        excluded_content=query_content_hashes)
    candidate_ids = pool["identity"][indices]
    bits = np.unpackbits(np.asarray(pool["packed"][indices]), axis=1)[:, :pool["nbits"]].astype(np.float32)
    direct_values = np.asarray([direct.get(str(identity), 0.0) for identity in candidate_ids], np.float32)
    mapping = pool["identity_to_index"]
    analogue_indices = [mapping[identity] for identity, _ in analogues if identity in mapping]
    analogue_similarity = np.asarray([score for identity, score in analogues if identity in mapping], np.float32)
    analogue_bits = (np.unpackbits(np.asarray(pool["packed"][analogue_indices]), axis=1)[:, :pool["nbits"]].astype(np.float32)
                     if analogue_indices else None)
    mode = 1.0 if audit["anchor_polarity"] == "positive" else -1.0
    prepared = [clean(mz, intensity, entropy_weighting=False) for mz, intensity in spectra]
    fragment = np.asarray([
        max((explain_score(np.asarray(_fragments(str(smiles))), mz, intensity, mode=mode)
             for mz, intensity in prepared), default=0.0)
        for smiles in pool["smiles"][indices]
    ], np.float32)
    features = rank_features(bits, direct_values, analogue_bits, analogue_similarity,
                             np.asarray(logits, np.float32), fragment)
    if features.shape != (len(candidate_ids), 25) or not np.isfinite(features).all():
        raise ValueError("Shared feature matrix violates the frozen contract")
    return candidate_ids, features, {
        **audit, "status": "supported", "candidate_window": window,
        "candidate_count": int(len(indices)), "reference_direct_identities": len(direct),
        "analogue_count": len(analogue_indices),
    }
