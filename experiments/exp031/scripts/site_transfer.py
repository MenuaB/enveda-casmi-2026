"""EXP031: site-aware transfer of an analogue's MEASURED spectrum onto a candidate (our own rule, no training, CPU).

The tier's "parent-spectrum evidence" compares the query with a parent's measured spectrum by modified cosine: a parent peak may match shifted or unshifted, so
two candidates that carry the same group at different positions of the same parent get the same evidence. This module makes the evidence site-aware:

  1. the analogue A (known structure, measured [M+H]+ spectrum) is cut into fragments: the connected atom sets left by removing up to K bonds;
  2. each measured peak of A is annotated with the fragments whose mass (plus a proton, plus or minus hydrogens up to the number of cuts) matches it;
  3. a candidate c that contains A (c = A plus groups) or is contained in A (c = A minus groups) maps A's atoms onto its own, so each fragment has a mass in c;
     a peak annotated with fragment F is predicted for c at  mz + (mass of F in c - mass of F in A);
  4. the candidate's score is the cosine of the query spectrum with that predicted spectrum.

For two candidates that differ only in the position of one group the predicted spectra differ only in the peaks of fragments that hold one position and not
the other: the published idea of ModiFinder (site likelihood from shifted peaks), written here as a forward prediction so that it can enter a list re-sort.
Nothing here reads a label; the functions take structures and peak lists only."""
from __future__ import annotations

import bisect
import itertools
import math

from rdkit import Chem

PROTON, HYDROGEN = 1.007276466, 1.00782503207
_PT = Chem.GetPeriodicTable()


def atom_mass(a) -> float:
    """Monoisotopic mass of a heavy atom with its hydrogens."""
    return _PT.GetMostCommonIsotopeMass(a.GetAtomicNum()) + a.GetTotalNumHs() * HYDROGEN


def fragments(mol, max_cuts: int = 3, max_sets: int = 60000):
    """Connected atom sets of `mol` after removing up to `max_cuts` bonds: {atom bitmask: fewest cuts that give it}. The whole molecule has 0 cuts.
    The number of bond sets is capped (large molecules get fewer cuts)."""
    n = mol.GetNumAtoms()
    adj = [0] * n
    bonds = []
    for b in mol.GetBonds():
        i, j = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        adj[i] |= 1 << j
        adj[j] |= 1 << i
        bonds.append((i, j))
    full = (1 << n) - 1
    out = {full: 0}
    nb = len(bonds)
    while max_cuts > 1 and sum(math.comb(nb, k) for k in range(1, max_cuts + 1)) > max_sets:
        max_cuts -= 1

    def comp(start, a):
        seen, front = 0, 1 << start
        while front:
            seen |= front
            nxt = 0
            f = front
            while f:
                low = f & -f
                nxt |= a[low.bit_length() - 1]
                f ^= low
            front = nxt & ~seen
        return seen

    for k in range(1, max_cuts + 1):
        for cut in itertools.combinations(range(nb), k):
            a = adj[:]
            for c in cut:
                i, j = bonds[c]
                a[i] &= ~(1 << j)
                a[j] &= ~(1 << i)
            done = 0
            for c in cut:
                for s in bonds[c]:
                    if done >> s & 1:
                        continue
                    m = comp(s, a)
                    done |= m
                    if m != full and (m not in out or out[m] > k):
                        out[m] = k
    return out


class Analogue:
    """A known structure with its fragment table (sorted by mass) for peak annotation."""

    def __init__(self, smiles: str, max_cuts: int = 3):
        self.mol = Chem.MolFromSmiles(smiles)
        assert self.mol is not None, smiles
        self.n = self.mol.GetNumAtoms()
        self.am = [atom_mass(a) for a in self.mol.GetAtoms()]
        fr = fragments(self.mol, max_cuts)
        rows = []
        for mask, cuts in fr.items():
            if mask.bit_count() < 2 and self.n > 2:
                continue
            m, f = 0.0, mask
            while f:
                low = f & -f
                m += self.am[low.bit_length() - 1]
                f ^= low
            rows.append((m, cuts, mask))
        rows.sort()
        self.fmass = [r[0] for r in rows]
        self.frows = rows
        self.mass = sum(self.am)

    def annotate(self, mz: float, tol_da: float = 0.005, tol_ppm: float = 10.0):
        """Fragments that explain a measured [M+H]+ peak: mass + proton + j hydrogens, |j| <= cuts. Only the matches with the fewest cuts are kept."""
        tol = tol_da + tol_ppm * 1e-6 * mz
        best, hits = 99, []
        for j in range(-3, 4):
            target = mz - PROTON - j * HYDROGEN
            lo = bisect.bisect_left(self.fmass, target - tol)
            hi = bisect.bisect_right(self.fmass, target + tol)
            for m, cuts, mask in self.frows[lo:hi]:
                if abs(j) > cuts:
                    continue
                if cuts < best:
                    best, hits = cuts, [mask]
                elif cuts == best:
                    hits.append(mask)
        return hits


def mappings(analogue: Analogue, cand, max_matches: int = 24):
    """How the analogue's atoms sit in the candidate. Returns a list of mappings, each (kind, amap, groups):
      'add'  the candidate contains the analogue: amap[a] = candidate atom of analogue atom a; groups = [(mass of an added group, bitmask of the analogue atoms
             it is attached to)]
      'del'  the analogue contains the candidate: amap[a] = candidate atom or -1 (removed); groups = [(bitmask of a removed group's analogue atoms,)]
    An empty list: neither contains the other (no transfer)."""
    A = analogue.mol
    out = []
    if cand.GetNumAtoms() >= A.GetNumAtoms():
        for match in cand.GetSubstructMatches(A, uniquify=True, maxMatches=max_matches):
            inside = set(match)
            back = {c: a for a, c in enumerate(match)}
            extra = [x.GetIdx() for x in cand.GetAtoms() if x.GetIdx() not in inside]
            seen, groups = set(), []
            for s in extra:
                if s in seen:
                    continue
                stack, mass, att = [s], 0.0, 0
                seen.add(s)
                while stack:
                    u = stack.pop()
                    ua = cand.GetAtomWithIdx(u)
                    mass += atom_mass(ua)
                    for nb in ua.GetNeighbors():
                        v = nb.GetIdx()
                        if v in inside:
                            att |= 1 << back[v]
                        elif v not in seen:
                            seen.add(v)
                            stack.append(v)
                groups.append((mass, att))
            out.append(("add", list(match), groups))
    else:
        for match in A.GetSubstructMatches(cand, uniquify=True, maxMatches=max_matches):
            amap = [-1] * A.GetNumAtoms()
            for c, a in enumerate(match):
                amap[a] = c
            gone = [a for a in range(A.GetNumAtoms()) if amap[a] < 0]
            seen, groups = set(), []
            for s in gone:
                if s in seen:
                    continue
                stack, mask = [s], 0
                seen.add(s)
                while stack:
                    u = stack.pop()
                    mask |= 1 << u
                    for nb in A.GetAtomWithIdx(u).GetNeighbors():
                        v = nb.GetIdx()
                        if amap[v] < 0 and v not in seen:
                            seen.add(v)
                            stack.append(v)
                groups.append((mask,))
            out.append(("del", amap, groups))
    return out


def shift_of(analogue: Analogue, cmass, mapping, mask: int):
    """Mass of analogue fragment `mask` in the candidate minus its mass in the analogue; None when the fragment has no counterpart (it holds part of a
    removed group, or an added group hangs on atoms inside and outside it)."""
    kind, amap, groups = mapping
    d, f = 0.0, mask
    while f:
        low = f & -f
        a = low.bit_length() - 1
        f ^= low
        if amap[a] >= 0:
            d += cmass[amap[a]] - analogue.am[a]
        else:
            d -= analogue.am[a]
    if kind == "add":
        for gm, att in groups:
            inter = att & mask
            if inter == att:
                d += gm
            elif inter:
                return None
    else:
        for (gmask,) in groups:
            inter = gmask & mask
            if inter and inter != gmask:
                return None
    return d


def predict(analogue: Analogue, peaks, annots, cand, mapping, delta_total: float):
    """Predicted peak list of the candidate from the analogue's measured peaks. A peak without annotation is placed half unshifted, half shifted by the
    whole mass difference (site-blind, as a modified cosine would allow)."""
    cmass = [atom_mass(a) for a in cand.GetAtoms()]
    out = []
    for (mz, inten), masks in zip(peaks, annots):
        if not masks:
            out.append((mz, inten * 0.5))
            out.append((mz + delta_total, inten * 0.5))
            continue
        w = inten / len(masks)
        for m in masks:
            s = shift_of(analogue, cmass, mapping, m)
            if s is not None:
                out.append((mz + s, w))
    return out


def merge_peaks(peaks, tol: float = 0.005):
    peaks = sorted(p for p in peaks if p[1] > 0)
    out = []
    for mz, i in peaks:
        if out and mz - out[-1][0] <= tol:
            m0, i0 = out[-1]
            out[-1] = ((m0 * i0 + mz * i) / (i0 + i), i0 + i)
        else:
            out.append((mz, i))
    return out


def cosine(q, p, tol_da: float = 0.01, tol_ppm: float = 10.0, power: float = 0.5):
    """Greedy cosine of two peak lists (intensity ** power), one-to-one matching inside the tolerance."""
    if not q or not p:
        return 0.0
    qa = [(mz, i ** power) for mz, i in q]
    pa = [(mz, i ** power) for mz, i in p]
    nq = math.sqrt(sum(i * i for _, i in qa))
    np_ = math.sqrt(sum(i * i for _, i in pa))
    if nq == 0 or np_ == 0:
        return 0.0
    qm = [x[0] for x in qa]
    pairs = []
    for k, (mz, i) in enumerate(pa):
        tol = tol_da + tol_ppm * 1e-6 * mz
        lo, hi = bisect.bisect_left(qm, mz - tol), bisect.bisect_right(qm, mz + tol)
        for j in range(lo, hi):
            pairs.append((i * qa[j][1], k, j))
    pairs.sort(reverse=True)
    uq, up, s = set(), set(), 0.0
    for v, k, j in pairs:
        if k in up or j in uq:
            continue
        up.add(k)
        uq.add(j)
        s += v
    return s / (nq * np_)


def clean(mzs, intens, precursor_mz=None, top: int = 60, min_rel: float = 0.005):
    """Peak list as (mz, intensity) sorted by mz: the strongest `top` peaks above `min_rel` of the base peak; peaks above the precursor are dropped."""
    pk = [(float(m), float(i)) for m, i in zip(mzs, intens) if i > 0 and (precursor_mz is None or m <= precursor_mz + 0.5)]
    if not pk:
        return []
    base = max(i for _, i in pk)
    pk = sorted((p for p in pk if p[1] >= min_rel * base), key=lambda p: -p[1])[:top]
    return sorted(pk)


def score_candidates(analogue: Analogue, a_peaks, q_peaks, cand_smiles, max_matches: int = 24):
    """Site-aware transfer score of each candidate: [(score or None, number of site-informative peaks)]. None = no mapping onto the analogue.
    The score of a candidate is the best one over its mappings (a symmetric analogue maps in several equivalent ways)."""
    annots = [analogue.annotate(mz) for mz, _ in a_peaks]
    res = []
    for smi in cand_smiles:
        c = Chem.MolFromSmiles(smi) if smi else None
        if c is None:
            res.append((None, 0))
            continue
        delta = sum(atom_mass(a) for a in c.GetAtoms()) - analogue.mass
        best = None
        for mp in mappings(analogue, c, max_matches):
            pred = merge_peaks(predict(analogue, a_peaks, annots, c, mp, delta))
            s = cosine(q_peaks, pred)
            if best is None or s > best:
                best = s
        res.append((best, sum(1 for a in annots if a)))
    return res
