"""Pinned v2 spectral-cleaning and entropy-similarity primitives."""
from __future__ import annotations

import numpy as np


def clean(mz: object, intensity: object, *, floor: float = .002, topk: int = 256,
          power: float = 1., entropy_weighting: bool = True) -> tuple[np.ndarray, np.ndarray]:
    mz=np.asarray(mz,np.float32); intensity=np.nan_to_num(np.asarray(intensity,np.float32),nan=0.,posinf=0.,neginf=0.)
    if not len(mz) or intensity.max(initial=0.) <= 0.: return np.empty(0,np.float32),np.empty(0,np.float32)
    keep=intensity >= floor*intensity.max(); mz,intensity=mz[keep],intensity[keep]
    if len(mz)>topk:
        take=np.argpartition(intensity,-topk)[-topk:]; mz,intensity=mz[take],intensity[take]
    order=np.argsort(mz,kind="mergesort"); mz=mz[order]; p=np.power(intensity[order],power,dtype=np.float32)
    p/=p.sum()
    if entropy_weighting:
        ent=float(-(p[p>0]*np.log(p[p>0])).sum())
        if ent<3.:
            p=np.power(p,.25+.25*ent,dtype=np.float32); p/=p.sum()
    return mz,p


def entropy_similarity(query_mz: np.ndarray, query_p: np.ndarray, candidate_mz: np.ndarray,
                       candidate_p: np.ndarray, *, tolerance: float=.01, shift: float=0.) -> float:
    """Entropy similarity, retaining the v2 direct-or-mass-shifted comparison."""
    def one(cm: np.ndarray) -> float:
        i=j=0; merged=[]
        while i<len(query_mz) and j<len(cm):
            d=float(query_mz[i]-cm[j])
            if d < -tolerance: merged.append(float(query_p[i])); i+=1
            elif d > tolerance: merged.append(float(candidate_p[j])); j+=1
            else: merged.append(float(query_p[i]+candidate_p[j])); i+=1; j+=1
        merged.extend(float(x) for x in query_p[i:]); merged.extend(float(x) for x in candidate_p[j:])
        values=np.asarray(merged,np.float64); total=values.sum()
        if total<=0.: return 0.
        sa=-float((query_p[query_p>0]*np.log(query_p[query_p>0])).sum()); sb=-float((candidate_p[candidate_p>0]*np.log(candidate_p[candidate_p>0])).sum())
        values/=total; sab=-float((values[values>0]*np.log(values[values>0])).sum())
        return float(1.-(2.*sab-sa-sb)/np.log(4.))
    direct=one(candidate_mz)
    return max(direct,one(candidate_mz+shift)) if abs(shift)>=.001 else direct
