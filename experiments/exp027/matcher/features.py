"""EXP027 Part M: featurisation shared by training, evaluation and the Kaggle stage (numpy in, numpy out; RDKit for candidates only).

Spectrum side  : per spectrum the 64 most intense peaks (sorted by m/z) -> (mz, neutral loss to the neutral-mass-implied precursor, sqrt intensity); one meta vector per spectrum
                 (adduct id, polarity, instrument id, collision energy, precursor m/z, neutral mass).
Candidate side : atom / bond tensors of the SMILES (<= MAX_ATOMS heavy atoms), element-count formula vector, Morgan-count hashed to 2048, exact mass.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from casmi_harness.adducts import neutral_from_mz, parse  # noqa: E402

MAX_PEAKS, MAX_SPEC, MAX_ATOMS, FP_BITS = 64, 8, 96, 2048
ADDUCTS = ["[M+H]+", "[M+Na]+", "[M+K]+", "[M+NH4]+", "[M]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M+2H]2+", "[2M+H]+", "[2M+Na]+",
           "[M-H]-", "[M+Cl]-", "[M+CH2O2-H]-", "[M+C2H4O2-H]-", "[M-H2O-H]-", "[2M-H]-", "[M]-"]
ADDUCT_ID = {a: i + 1 for i, a in enumerate(ADDUCTS)}          # 0 = other / unknown
INSTRUMENTS = ["timsTOF", "Orbitrap", "QTOF", "QqQ", "IonTrap", "other"]
INSTRUMENT_ID = {a: i + 1 for i, a in enumerate(INSTRUMENTS)}  # 0 = unknown
ELEMENTS = ["C", "H", "N", "O", "P", "S", "F", "Cl", "Br", "I", "Na", "K", "B", "Si", "Se", "As", "Li", "Mg", "Ca", "Fe"]  # + one slot for the rest
E_ID = {e: i for i, e in enumerate(ELEMENTS)}
HYB = {"SP": 1, "SP2": 2, "SP3": 3}
BOND = {1.0: 1, 2.0: 2, 3.0: 3, 1.5: 4}
MASS = {"C": 12.0, "H": 1.00782503207, "N": 14.0030740048, "O": 15.99491461956, "P": 30.97376163, "S": 31.972071, "F": 18.99840322, "Cl": 34.96885268,
        "Br": 78.9183376, "I": 126.904473, "Na": 22.98976928, "K": 38.96370649, "B": 11.0093054, "Si": 27.9769265, "Se": 79.9165218, "As": 74.9215965,
        "Li": 7.01600455, "Mg": 23.9850417, "Ca": 39.9625912, "Fe": 55.9349375}


def spectrum_arrays(mz, inten, precursor_mz, adduct, polarity, instrument, ce_ev):
    """-> (peaks (MAX_PEAKS, 4) float32 [mz/1000, loss/1000, sqrt(rel intensity), valid], meta (8,) float32) or None for an empty spectrum."""
    mz = np.asarray(mz, dtype=np.float64)
    it = np.asarray(inten, dtype=np.float64)
    keep = np.isfinite(mz) & np.isfinite(it) & (mz > 0) & (it > 0)
    mz, it = mz[keep], it[keep]
    if len(mz) == 0:
        return None
    if len(mz) > MAX_PEAKS:
        top = np.argpartition(it, -MAX_PEAKS)[-MAX_PEAKS:]
        mz, it = mz[top], it[top]
    o = np.argsort(mz)
    mz, it = mz[o], it[o]
    neutral = neutral_from_mz(float(precursor_mz), adduct) if adduct else None
    anchor = float(precursor_mz)
    peaks = np.zeros((MAX_PEAKS, 4), np.float32)
    n = len(mz)
    peaks[:n, 0] = mz / 1000.0
    peaks[:n, 1] = (anchor - mz) / 1000.0
    peaks[:n, 2] = np.sqrt(it / it.max())
    peaks[:n, 3] = 1.0
    ce = float(ce_ev) if ce_ev is not None and np.isfinite(ce_ev) else 0.0
    meta = np.array([ADDUCT_ID.get(adduct, 0), 1.0 if polarity in (1, "positive") else 0.0, INSTRUMENT_ID.get(instrument, 0), ce / 100.0,
                     1.0 if (ce_ev is not None and np.isfinite(ce_ev)) else 0.0, float(precursor_mz) / 1000.0,
                     (neutral if neutral else 0.0) / 1000.0, 1.0 if neutral else 0.0], np.float32)
    return peaks, meta


def formula_vector(mol):
    """Element counts incl. implicit Hs (len(ELEMENTS)+1), exact monoisotopic mass."""
    counts = np.zeros(len(ELEMENTS) + 1, np.float32)
    mass = 0.0
    from rdkit import Chem
    mh = Chem.AddHs(mol)
    for a in mh.GetAtoms():
        sym = a.GetSymbol()
        counts[E_ID.get(sym, len(ELEMENTS))] += 1
        mass += MASS.get(sym, 0.0)
    return counts, float(mass)


def candidate_arrays(smiles):
    """-> dict(atom (A,6) int16 [Z, degree, charge+2, nH, aromatic*2+ring, hybridization], edge (E,2) int16, bond (E,3) int8 [type, conj, ring], formula (21,) f32, mass f8,
    fp_idx (K,) int32, fp_cnt (K,) f32) or None when the SMILES does not parse or has more than MAX_ATOMS heavy atoms."""
    from rdkit import Chem
    from rdkit.Chem import rdFingerprintGenerator
    mol = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) else None
    if mol is None or mol.GetNumAtoms() == 0 or mol.GetNumAtoms() > MAX_ATOMS:
        return None
    atoms = np.zeros((mol.GetNumAtoms(), 6), np.int16)
    for a in mol.GetAtoms():
        atoms[a.GetIdx()] = (min(a.GetAtomicNum(), 99), min(a.GetDegree(), 6), int(np.clip(a.GetFormalCharge(), -2, 2)) + 2, min(a.GetTotalNumHs(), 4),
                             int(a.GetIsAromatic()) * 2 + int(a.IsInRing()), HYB.get(str(a.GetHybridization()), 0))
    edges, bonds = [], []
    for b in mol.GetBonds():
        i, j = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        f = (BOND.get(float(b.GetBondTypeAsDouble()), 0), int(b.GetIsConjugated()), int(b.IsInRing()))
        edges += [(i, j), (j, i)]
        bonds += [f, f]
    counts, mass = formula_vector(mol)
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2)
    fp = gen.GetSparseCountFingerprint(mol).GetNonzeroElements()
    idx = np.fromiter((k % FP_BITS for k in fp), dtype=np.int64, count=len(fp))
    cnt = np.fromiter(fp.values(), dtype=np.float32, count=len(fp))
    hashed = np.zeros(FP_BITS, np.float32)
    np.add.at(hashed, idx, cnt)
    nz = np.nonzero(hashed)[0]
    return {"atom": atoms, "edge": np.asarray(edges, np.int16).reshape(-1, 2), "bond": np.asarray(bonds, np.int8).reshape(-1, 3), "formula": counts, "mass": mass,
            "fp_idx": nz.astype(np.int32), "fp_cnt": np.log1p(hashed[nz]).astype(np.float32)}


def collate_candidates(items, device=None):
    """items: list of candidate_arrays dicts (None -> masked). -> padded tensors (numpy): atom (N, A, 6), amask (N, A), adj_index (E_tot,2) global ids, edge feats, graph ids,
    formula (N, 21), mass (N,), fp dense (N, FP_BITS), valid (N,)."""
    n = len(items)
    amax = max([it["atom"].shape[0] for it in items if it is not None] + [1])
    atom = np.zeros((n, amax, 6), np.int16)
    amask = np.zeros((n, amax), bool)
    formula = np.zeros((n, len(ELEMENTS) + 1), np.float32)
    mass = np.zeros(n, np.float64)
    fp = np.zeros((n, FP_BITS), np.float32)
    valid = np.zeros(n, bool)
    src, dst, bf = [], [], []
    for i, it in enumerate(items):
        if it is None:
            continue
        a = it["atom"].shape[0]
        atom[i, :a] = it["atom"]
        amask[i, :a] = True
        formula[i] = it["formula"]
        mass[i] = it["mass"]
        fp[i, it["fp_idx"]] = it["fp_cnt"]
        valid[i] = True
        if len(it["edge"]):
            src.append(it["edge"][:, 0].astype(np.int64) + i * amax)
            dst.append(it["edge"][:, 1].astype(np.int64) + i * amax)
            bf.append(it["bond"])
    return {"atom": atom, "amask": amask, "src": np.concatenate(src) if src else np.zeros(0, np.int64), "dst": np.concatenate(dst) if dst else np.zeros(0, np.int64),
            "bond": np.concatenate(bf).astype(np.int64) if bf else np.zeros((0, 3), np.int64), "formula": formula, "mass": mass, "fp": fp, "valid": valid}


def dreams_tensor(mz, inten, precursor_mz, n_peaks=60):
    """(n_peaks + 1, 2) float32 in DreaMS's input format: row 0 = (precursor m/z, 1.1), then the n_peaks most intense peaks sorted by m/z with intensity / max. Same logic as
    experiments/exp016/arm_b/judge.py::spectrum_tensor (peaks above m/z 1000 are dropped, as there)."""
    mz = np.asarray(mz, dtype=np.float32)
    inten = np.asarray(inten, dtype=np.float32)
    keep = np.isfinite(mz) & np.isfinite(inten) & (mz > 0) & (mz <= 1000) & (inten > 0)
    mz, inten = mz[keep], inten[keep]
    if len(mz) > n_peaks:
        take = np.argpartition(inten, -n_peaks)[-n_peaks:]
        mz, inten = mz[take], inten[take]
    order = np.argsort(mz)
    mz, inten = mz[order], inten[order]
    if len(inten):
        inten = inten / max(float(inten.max()), 1e-12)
    precursor_mz = float(precursor_mz)
    if not np.isfinite(precursor_mz) or precursor_mz <= 0:
        precursor_mz = float(mz.max()) if len(mz) else 1.0
    out = np.zeros((n_peaks + 1, 2), dtype=np.float32)
    out[0] = (min(precursor_mz, 1000.0), 1.1)
    out[1:1 + len(mz), 0] = mz
    out[1:1 + len(mz), 1] = inten
    return out
