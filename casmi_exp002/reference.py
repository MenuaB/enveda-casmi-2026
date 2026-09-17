"""Read-only, source-aware public-reference spectra for EXP002 evidence."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np

from casmi_exp001.adducts import AdductError, neutral_mass_from_precursor_mz
from .spectral import clean_reference_library, entropy_search


@dataclass(frozen=True)
class ReferenceLibrary:
    identities: np.ndarray
    sources: np.ndarray
    content_hashes: np.ndarray
    masses: np.ndarray
    offsets: np.ndarray
    mz: np.ndarray
    intensity: np.ndarray
    # Loaded libraries carry a compact identity code.  It avoids a Python
    # dictionary scan over hundreds of thousands of reference rows for every
    # analogue query; hand-built test fixtures may leave these unset.
    identity_codes: np.ndarray | None = None
    unique_identities: np.ndarray | None = None
    clean_offsets: np.ndarray | None = None
    clean_mz: np.ndarray | None = None
    clean_intensity: np.ndarray | None = None

    def allowed(self, *, excluded_identities: set[str], query_source: str,
                excluded_content: set[str], allow_other_identity_sources: bool) -> np.ndarray:
        keep=np.isfinite(self.masses)
        if excluded_identities:
            keep &= ~np.isin(self.identities, np.asarray(sorted(excluded_identities),dtype=object))
        # R1 intentionally permits independent other-source spectra for the
        # query identity; R2 excludes it through excluded_identities.
        keep &= (self.sources != query_source)
        if excluded_content: keep &= ~np.isin(self.content_hashes,np.asarray(sorted(excluded_content),dtype=object))
        return np.flatnonzero(keep)

    def direct_scores(self, *, target_mass: float, query_spectra: Iterable[tuple[object,object]],
                      allowed_rows: np.ndarray, tolerance_ppm: float=10.) -> dict[str,float]:
        if not len(allowed_rows): return {}
        tol=target_mass*tolerance_ppm/1e6
        rows=allowed_rows[np.abs(self.masses[allowed_rows]-target_mass)<=tol]
        scores: dict[str,float]={}
        for mz,intensity in query_spectra:
            values=entropy_search(np.asarray(mz,np.float32),np.asarray(intensity,np.float32),rows,self.offsets,self.mz,self.intensity,
                                  clean_offsets=self.clean_offsets,clean_mz=self.clean_mz,clean_p=self.clean_intensity)
            for row,value in zip(rows,values,strict=True):
                identity=str(self.identities[row]); scores[identity]=max(scores.get(identity,0.),float(value))
        return scores

    def analogue_scores(self, *, target_mass: float, query_spectra: Iterable[tuple[object,object]],
                        allowed_rows: np.ndarray, window_da: float=200., neighbours: int=80) -> list[tuple[str,float]]:
        rows=allowed_rows[np.abs(self.masses[allowed_rows]-target_mass)<=window_da]
        # One richest representative per identity after exclusions.
        if self.identity_codes is None or self.unique_identities is None:
            unique, inverse=np.unique(self.identities,return_inverse=True)
            codes=np.asarray(inverse,dtype=np.int32)
        else:
            unique=self.unique_identities; codes=self.identity_codes
        if not len(rows): return []
        row_codes=codes[rows]; width=self.offsets[rows+1]-self.offsets[rows]
        # Matches the previous dict semantics: maximal peak count, then the
        # earliest allowed row as the deterministic tiebreaker.
        ordered=np.lexsort((rows,-width,row_codes))
        sorted_rows=rows[ordered]; sorted_codes=row_codes[ordered]
        keep=np.r_[True,sorted_codes[1:]!=sorted_codes[:-1]]
        rep_rows=sorted_rows[keep]; rep_ids=unique[sorted_codes[keep]]
        shifts=target_mass-self.masses[rep_rows]; best=np.zeros(len(rep_rows),np.float32)
        for mz,intensity in query_spectra:
            best=np.maximum(best,entropy_search(np.asarray(mz,np.float32),np.asarray(intensity,np.float32),rep_rows,self.offsets,self.mz,self.intensity,shifts,
                                                clean_offsets=self.clean_offsets,clean_mz=self.clean_mz,clean_p=self.clean_intensity))
        scores=[(str(identity),float(value)) for identity,value in zip(rep_ids,best,strict=True)]
        return sorted(scores,key=lambda x:(-x[1],x[0]))[:neighbours]


def load_reference_library(*, train_path: Path, row_metadata_path: Path) -> ReferenceLibrary:
    """Load spectrum arrays and audited identities in identical row order."""
    import pyarrow.parquet as pq
    table=pq.read_table(train_path,columns=["precursor_mz","adduct","ms2_mzs","ms2_normalized_intensities"])
    meta=pq.read_table(row_metadata_path,columns=["identity","source","content_hash"])
    if table.num_rows != meta.num_rows: raise RuntimeError("Reference/audit row counts differ")
    precursor=np.asarray(table.column("precursor_mz").to_numpy(),dtype=float); adduct=np.asarray(table.column("adduct").to_pylist(),dtype=object)
    masses=np.full(len(precursor),np.nan)
    for i,(mz,label) in enumerate(zip(precursor,adduct,strict=True)):
        try: masses[i]=neutral_mass_from_precursor_mz(mz,label)
        except (AdductError,TypeError,ValueError): pass
    mzcol=table.column("ms2_mzs").combine_chunks(); icol=table.column("ms2_normalized_intensities").combine_chunks()
    identities=np.asarray(meta.column("identity").to_pylist(),dtype=object)
    unique_identities,identity_codes=np.unique(identities,return_inverse=True)
    offsets=mzcol.offsets.to_numpy().astype(np.int64)
    mz=mzcol.values.to_numpy(zero_copy_only=False).astype(np.float32)
    intensity=icol.values.to_numpy(zero_copy_only=False).astype(np.float32)
    cleaned=clean_reference_library(offsets,mz,intensity)
    return ReferenceLibrary(
        identities=identities,
        sources=np.asarray(meta.column("source").to_pylist(),dtype=object),
        content_hashes=np.asarray(meta.column("content_hash").to_pylist(),dtype=object),
        masses=masses,
        offsets=offsets,mz=mz,intensity=intensity,
        identity_codes=identity_codes.astype(np.int32),
        unique_identities=unique_identities,
        clean_offsets=None if cleaned is None else cleaned[0],
        clean_mz=None if cleaned is None else cleaned[1],
        clean_intensity=None if cleaned is None else cleaned[2],
    )
