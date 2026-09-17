"""Read-only, source-aware public-reference spectra for EXP002 evidence."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np

from casmi_exp001.adducts import AdductError, neutral_mass_from_precursor_mz
from .spectral import clean, entropy_similarity


@dataclass(frozen=True)
class ReferenceLibrary:
    identities: np.ndarray
    sources: np.ndarray
    content_hashes: np.ndarray
    masses: np.ndarray
    offsets: np.ndarray
    mz: np.ndarray
    intensity: np.ndarray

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
        prepared=[clean(mz,it) for mz,it in query_spectra]
        for row in rows:
            start,end=int(self.offsets[row]),int(self.offsets[row+1]); cm,cp=clean(self.mz[start:end],self.intensity[start:end])
            if not len(cm): continue
            value=max((entropy_similarity(qm,qp,cm,cp) for qm,qp in prepared if len(qm)),default=0.)
            identity=str(self.identities[row]); scores[identity]=max(scores.get(identity,0.),value)
        return scores

    def analogue_scores(self, *, target_mass: float, query_spectra: Iterable[tuple[object,object]],
                        allowed_rows: np.ndarray, window_da: float=200., neighbours: int=80) -> list[tuple[str,float]]:
        rows=allowed_rows[np.abs(self.masses[allowed_rows]-target_mass)<=window_da]
        # One richest representative per identity after exclusions.
        reps: dict[str,int]={}
        for row in rows:
            identity=str(self.identities[row]); old=reps.get(identity)
            if old is None or self.offsets[row+1]-self.offsets[row] > self.offsets[old+1]-self.offsets[old]: reps[identity]=int(row)
        prepared=[clean(mz,it) for mz,it in query_spectra]; scores=[]
        for identity,row in reps.items():
            start,end=int(self.offsets[row]),int(self.offsets[row+1]); cm,cp=clean(self.mz[start:end],self.intensity[start:end])
            if not len(cm): continue
            shift=target_mass-float(self.masses[row]); value=max((entropy_similarity(qm,qp,cm,cp,shift=shift) for qm,qp in prepared if len(qm)),default=0.)
            scores.append((identity,value))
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
    return ReferenceLibrary(
        identities=np.asarray(meta.column("identity").to_pylist(),dtype=object),
        sources=np.asarray(meta.column("source").to_pylist(),dtype=object),
        content_hashes=np.asarray(meta.column("content_hash").to_pylist(),dtype=object),
        masses=masses,
        offsets=mzcol.offsets.to_numpy().astype(np.int64),
        mz=mzcol.values.to_numpy(zero_copy_only=False).astype(np.float32),
        intensity=icol.values.to_numpy(zero_copy_only=False).astype(np.float32),
    )
