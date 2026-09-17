"""Full fixed-P1 candidate-relative feature provider for EXP002."""
from __future__ import annotations

from functools import lru_cache
from typing import Any, Iterable

import numpy as np

from casmi_exp001.adducts import AdductError, neutral_mass_from_precursor_mz
from .fragment import explain_score, fragment_masses
from .reference import ReferenceLibrary
from .spectral import clean
from .v2_features import rank_features


@lru_cache(maxsize=500_000)
def _fragments(smiles: str) -> tuple[float, ...]:
    return tuple(fragment_masses(smiles).tolist())


def features_for_query(*, pool: dict[str,Any], library: ReferenceLibrary, identity: str,
                       query_source: str, query_rows: list[dict[str,Any]], logits: np.ndarray,
                       reference_excluded_identities: set[str], query_content_hashes: set[str]) -> tuple[np.ndarray,np.ndarray,dict[str,Any]]:
    """Construct all 25 features before any negative sampling.

    The answer identity is deliberately used only in the returned diagnostic;
    it never determines pool membership or a feature column.
    """
    try:
        masses=[neutral_mass_from_precursor_mz(float(x["precursor_mz"]),x["adduct"]) for x in query_rows]
    except (AdductError,TypeError,ValueError):
        return np.empty(0,dtype=object),np.empty((0,25),np.float32),{"status":"unsupported_adduct"}
    target=float(np.median(masses)); tol=target*10e-6
    lo=np.searchsorted(pool["mass"],target-tol); hi=np.searchsorted(pool["mass"],target+tol)
    ix=np.arange(lo,hi,dtype=np.int64)
    if not len(ix):
        tol=target*30e-6; lo=np.searchsorted(pool["mass"],target-tol); hi=np.searchsorted(pool["mass"],target+tol); ix=np.arange(lo,hi,dtype=np.int64)
    ix=np.asarray([i for i in ix if pool["sources"][i] is None or any(s != query_source for s in pool["sources"][i])],dtype=np.int64)
    if not len(ix): return np.empty(0,dtype=object),np.empty((0,25),np.float32),{"status":"empty_candidate_window","neutral_mass":target}
    spectra=[(x["ms2_mzs"],x["ms2_normalized_intensities"]) for x in query_rows]
    allowed=library.allowed(excluded_identities=reference_excluded_identities,query_source=query_source,excluded_content=query_content_hashes,allow_other_identity_sources=True)
    direct=library.direct_scores(target_mass=target,query_spectra=spectra,allowed_rows=allowed)
    analogues=library.analogue_scores(target_mass=target,query_spectra=spectra,allowed_rows=allowed)
    candidate_ids=pool["identity"][ix]; bits=np.unpackbits(np.asarray(pool["packed"][ix]),axis=1)[:,:pool["nbits"]].astype(np.float32)
    direct_values=np.asarray([direct.get(str(x),0.) for x in candidate_ids],np.float32)
    pool_index={str(x):i for i,x in enumerate(pool["identity"])}
    analogue_ix=[pool_index[x] for x,_ in analogues if x in pool_index]
    analogue_sim=np.asarray([score for x,score in analogues if x in pool_index],np.float32)
    analogue_bits=np.unpackbits(np.asarray(pool["packed"][analogue_ix]),axis=1)[:,:pool["nbits"]].astype(np.float32) if analogue_ix else None
    mode=float(np.mean([1. if str(x.get("ionization_mode","")).lower()=="positive" else -1. for x in query_rows]))
    prepared=[clean(mz,it,entropy_weighting=False) for mz,it in spectra]
    fragment=np.asarray([max((explain_score(np.asarray(_fragments(str(s))),mz,it,mode=mode) for mz,it in prepared),default=0.) for s in pool["smiles"][ix]],np.float32)
    x=rank_features(bits,direct_values,analogue_bits,analogue_sim,np.asarray(logits,np.float32),fragment)
    return candidate_ids,x,{"status":"supported","neutral_mass":target,"candidate_count":int(len(ix)),"answer_survives":bool(np.any(candidate_ids==identity)),"reference_rows":int(len(allowed)),"analogue_count":int(len(analogue_ix))}
