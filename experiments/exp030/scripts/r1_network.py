"""EXP030 Part C: the N-1c network pieces R1 needs, shared by training (assemble_strata.py) and the R1 notebook stage. Uses the audited refactor (n1c_audited.py).

  n1c_half(L0, test, mols, lam, fp)   N-1c on the molecules `mols` only (the network inside one twin-free half; the whole test in the notebook): L1, edges, stats
  nbr_for(cands_by_mol, L0, E, fp)    the N-1c neighbour score of every candidate (the list's and the outside candidates): sum over linked molecules b of
                                      w^4 * sum_j p_j Tanimoto(c, L0[b][j]) over b's top 5 (p ~ 1/rank), the same formula the cell applies to the 25
"""
from __future__ import annotations

import numpy as np

import n1c_audited as NA


def n1c_half(L0: dict, te, mols: list, lam: float, fp):
    L = {m: L0[m] for m in mols}
    SP = NA.spectra(te[te.molecule_id.astype(str).isin(set(mols))], L)
    K, E = NA.edges(SP, 0.6)
    order = list(mols)
    out, nch, nt1 = NA.rerank(order, {m: ";".join(L[m]) for m in order}, L, E, lam, fp)
    L1 = {m: [x for x in s.split(";") if x] for m, s in zip(order, out)}
    return L1, E, {"molecules": len(mols), "with_spectra": len(K), "with_neighbors": len(E), "edges": sum(len(v) for v in E.values()) // 2, "changed": nch, "top1_changed": nt1}


def edges_only(L0: dict, te, mols: list):
    L = {m: L0[m] for m in mols}
    SP = NA.spectra(te[te.molecule_id.astype(str).isin(set(mols))], L)
    return NA.edges(SP, 0.6)[1]


def nbr_for(cands_by_mol: dict, L0: dict, E: dict, fp) -> dict:
    from rdkit import DataStructs
    res = {}
    for m, cands in cands_by_mol.items():
        nb_ = E.get(m, [])
        d = {}
        for c in cands:
            fi = fp(c)
            v = 0.0
            if fi is not None:
                for b, w in nb_:
                    lb = L0.get(b, [])[:5]
                    p = 1 / np.arange(1, len(lb) + 1)
                    p = p / p.sum() if len(lb) else p
                    v += w ** 4 * sum(pp * DataStructs.TanimotoSimilarity(fi, fp(j)) for j, pp in zip(lb, p) if fp(j) is not None)
            d[c] = v
        res[m] = d
    return res
