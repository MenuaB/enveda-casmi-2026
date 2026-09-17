"""Pinned lightweight v2 fragmentation evidence, with explicit RDKit dependency."""
from __future__ import annotations

import itertools
import numpy as np

AMU={"C":12.,"H":1.00782503207,"N":14.0030740048,"O":15.9949146196,"P":30.97376163,"S":31.972071,"F":18.99840322,"Cl":34.96885268,"Br":78.9183371,"I":126.904473,"Na":22.9897692809,"K":38.96370668,"Si":27.9769265325,"B":11.0093054,"Se":79.9165213}
H=AMU["H"]; PROTON=H-.00054857990

def fragment_masses(smiles: str, *, max_breaks: int=2, max_bonds: int=34) -> np.ndarray:
    from rdkit import Chem
    molecule=Chem.MolFromSmiles(smiles)
    if molecule is None: return np.zeros(0)
    weights=np.asarray([AMU.get(a.GetSymbol(),0.)+a.GetTotalNumHs()*H for a in molecule.GetAtoms()])
    if not len(weights) or (weights==0).any(): return np.zeros(0)
    bonds=[(b.GetBeginAtomIdx(),b.GetEndAtomIdx()) for b in molecule.GetBonds()]
    if len(bonds)>max_bonds or not bonds: return np.asarray([weights.sum()])
    result={float(weights.sum())}
    for nbreak in range(1,max_breaks+1):
        for dropped in itertools.combinations(range(len(bonds)),nbreak):
            adjacency=[[] for _ in weights]
            for i,(a,b) in enumerate(bonds):
                if i not in dropped: adjacency[a].append(b); adjacency[b].append(a)
            seen=set()
            for start in range(len(weights)):
                if start in seen: continue
                stack=[start]; seen.add(start); component=[]
                while stack:
                    u=stack.pop(); component.append(u)
                    for v in adjacency[u]:
                        if v not in seen: seen.add(v); stack.append(v)
                result.add(float(weights[component].sum()))
    return np.asarray(sorted(result))

def explain_score(masses: np.ndarray, mz: np.ndarray, intensity: np.ndarray, *, mode: float, tolerance: float=.01) -> float:
    if not len(masses) or not len(mz): return 0.
    ions=np.sort(np.concatenate([masses+dh*H+(PROTON if mode>0 else -PROTON) for dh in (-2,-1,0,1,2)]))
    weights=np.sqrt(np.asarray(intensity,float)); total=weights.sum()
    if total<=0.: return 0.
    ix=np.searchsorted(ions,mz); ok=np.zeros(len(mz),bool)
    for delta in (-1,0):
        j=np.clip(ix+delta,0,len(ions)-1); ok|=np.abs(ions[j]-mz)<=tolerance
    return float(weights[ok].sum()/total)
