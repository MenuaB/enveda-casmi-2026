"""Pinned v2 spectral-cleaning and entropy-similarity primitives."""
from __future__ import annotations

import numpy as np

try:  # The model environment pins Numba; unit-test environments may not.
    from numba import njit, prange
    _HAVE_NUMBA = True
except ImportError:  # pragma: no cover - exercised only in the lightweight env
    _HAVE_NUMBA = False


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


if _HAVE_NUMBA:
    @njit(cache=True, fastmath=True)
    def _entropy_numba(qmz, qp, cmz, cp, tolerance):
        i=j=0; n=len(qmz); m=len(cmz); sa=sb=0.0
        for x in range(n):
            if qp[x]>0: sa-=qp[x]*np.log(qp[x])
        for x in range(m):
            if cp[x]>0: sb-=cp[x]*np.log(cp[x])
        buf=np.empty(n+m,np.float64); b=0
        while i<n and j<m:
            d=qmz[i]-cmz[j]
            if d < -tolerance: buf[b]=qp[i]; i+=1
            elif d > tolerance: buf[b]=cp[j]; j+=1
            else: buf[b]=qp[i]+cp[j]; i+=1; j+=1
            b+=1
        while i<n: buf[b]=qp[i]; i+=1; b+=1
        while j<m: buf[b]=cp[j]; j+=1; b+=1
        total=0.0
        for x in range(b): total+=buf[x]
        if total<=0.: return 0.
        sab=0.0
        for x in range(b):
            v=buf[x]/total
            if v>0: sab-=v*np.log(v)
        return 1.-(2.*sab-sa-sb)/np.log(4.)

    @njit(cache=True, fastmath=True)
    def _clean_numba(mz, intensity):
        n=len(mz)
        if n==0: return np.empty(0,np.float32),np.empty(0,np.float32)
        maximum=0.
        for i in range(n):
            if intensity[i]>maximum: maximum=intensity[i]
        if maximum<=0.: return np.empty(0,np.float32),np.empty(0,np.float32)
        threshold=.002*maximum; count=0
        for i in range(n):
            if intensity[i]>=threshold: count+=1
        index=np.empty(count,np.int64); j=0
        for i in range(n):
            if intensity[i]>=threshold: index[j]=i; j+=1
        if count>256:
            values=np.empty(count,np.float32)
            for i in range(count): values[i]=intensity[index[i]]
            top=np.argsort(values)[count-256:]; keep=np.empty(256,np.int64)
            for i in range(256): keep[i]=index[top[i]]
            index=keep; count=256
        cm=np.empty(count,np.float32); cp=np.empty(count,np.float32); total=0.
        for i in range(count): cm[i]=mz[index[i]]; cp[i]=intensity[index[i]]; total+=cp[i]
        order=np.argsort(cm); sm=np.empty(count,np.float32); sp=np.empty(count,np.float32)
        for i in range(count): sm[i]=cm[order[i]]; sp[i]=cp[order[i]]/total
        entropy=0.
        for i in range(count):
            if sp[i]>0: entropy-=sp[i]*np.log(sp[i])
        if entropy<3.:
            power=.25+.25*entropy; total=0.
            for i in range(count): sp[i]=sp[i]**power; total+=sp[i]
            for i in range(count): sp[i]/=total
        return sm,sp

    @njit(cache=True, fastmath=True, parallel=True)
    def _search_numba(qmz, qp, rows, offsets, all_mz, all_intensity, shifts):
        result=np.zeros(len(rows),np.float32)
        for i in prange(len(rows)):
            start=offsets[rows[i]]; end=offsets[rows[i]+1]
            cm,cp=_clean_numba(all_mz[start:end],all_intensity[start:end])
            if len(cm)==0: continue
            score=_entropy_numba(qmz,qp,cm,cp,.01)
            shift=shifts[i]
            if shift <= -.001 or shift >= .001:
                shifted=cm+shift; alternate=_entropy_numba(qmz,qp,shifted,cp,.01)
                if alternate>score: score=alternate
            result[i]=score
        return result

    @njit(cache=True)
    def _clean_library_numba(offsets, all_mz, all_intensity):
        """Clean each reference once into a compact concatenated cache."""
        out_mz=np.empty(len(all_mz),np.float32); out_p=np.empty(len(all_intensity),np.float32)
        out_offsets=np.empty(len(offsets),np.int64); out_offsets[0]=0; cursor=0
        for row in range(len(offsets)-1):
            cm,cp=_clean_numba(all_mz[offsets[row]:offsets[row+1]],all_intensity[offsets[row]:offsets[row+1]])
            for j in range(len(cm)):
                out_mz[cursor+j]=cm[j]; out_p[cursor+j]=cp[j]
            cursor+=len(cm); out_offsets[row+1]=cursor
        return out_offsets,out_mz[:cursor],out_p[:cursor]

    @njit(cache=True, fastmath=True, parallel=True)
    def _search_clean_numba(qmz, qp, rows, offsets, all_mz, all_p, shifts):
        result=np.zeros(len(rows),np.float32)
        for i in prange(len(rows)):
            start=offsets[rows[i]]; end=offsets[rows[i]+1]
            if start==end: continue
            score=_entropy_numba(qmz,qp,all_mz[start:end],all_p[start:end],.01)
            shift=shifts[i]
            if shift <= -.001 or shift >= .001:
                alternate=_entropy_numba(qmz,qp,all_mz[start:end]+shift,all_p[start:end],.01)
                if alternate>score: score=alternate
            result[i]=score
        return result


def clean_reference_library(offsets: np.ndarray, all_mz: np.ndarray, all_intensity: np.ndarray) -> tuple[np.ndarray,np.ndarray,np.ndarray] | None:
    """Return the exact Numba-cleaned reference cache when acceleration exists."""
    if not _HAVE_NUMBA:
        return None
    return _clean_library_numba(np.asarray(offsets,np.int64),np.asarray(all_mz,np.float32),np.asarray(all_intensity,np.float32))


def entropy_search(query_mz: np.ndarray, query_p: np.ndarray, rows: np.ndarray, offsets: np.ndarray,
                   all_mz: np.ndarray, all_intensity: np.ndarray, shifts: np.ndarray | None=None,
                   clean_offsets: np.ndarray | None=None, clean_mz: np.ndarray | None=None,
                   clean_p: np.ndarray | None=None) -> np.ndarray:
    """Score many raw library rows with the pinned entropy primitive.

    The accelerated branch only replaces Python-loop dispatch; it retains the
    same floor, top-256, intensity entropy weighting, 0.01 Da tolerance, and
    direct-or-shifted comparison as the public v2 primitive.
    """
    rows=np.asarray(rows,dtype=np.int64); shifts=np.zeros(len(rows),np.float32) if shifts is None else np.asarray(shifts,np.float32)
    qm,qp=clean(query_mz,query_p)
    if not len(qm): return np.zeros(len(rows),np.float32)
    if clean_offsets is not None and clean_mz is not None and clean_p is not None:
        if _HAVE_NUMBA:
            return _search_clean_numba(qm,qp,rows,np.asarray(clean_offsets,np.int64),np.asarray(clean_mz,np.float32),np.asarray(clean_p,np.float32),shifts)
        result=np.zeros(len(rows),np.float32)
        for i,row in enumerate(rows):
            start,end=int(clean_offsets[row]),int(clean_offsets[row+1])
            if end>start: result[i]=entropy_similarity(qm,qp,clean_mz[start:end],clean_p[start:end],shift=float(shifts[i]))
        return result
    if _HAVE_NUMBA:
        return _search_numba(qm,qp,rows,np.asarray(offsets,np.int64),np.asarray(all_mz,np.float32),np.asarray(all_intensity,np.float32),shifts)
    result=np.zeros(len(rows),np.float32)
    for i,row in enumerate(rows):
        start,end=int(offsets[row]),int(offsets[row+1]); cm,cp=clean(all_mz[start:end],all_intensity[start:end])
        if len(cm): result[i]=entropy_similarity(qm,qp,cm,cp,shift=float(shifts[i]))
    return result
