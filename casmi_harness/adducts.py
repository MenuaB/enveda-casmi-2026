"""Adduct arithmetic from the adduct name. ion m/z = (n*M + delta) / |z|, M = neutral monoisotopic mass.

Names follow train.parquet ([M+CH2O2-H]-); Zenodo Enveda-180 spellings (FA, Hac) are normalised.
"""
from __future__ import annotations
import re
from functools import lru_cache
E = 0.00054857990946
_A = dict(H=1.00782503207, C=12.0, N=14.0030740048, O=15.99491461956, Na=22.98976928, K=38.96370649,
          Cl=34.96885268, F=18.99840322, S=31.97207100, P=30.97376163, Li=7.01600455)
_ABBR = {"FA": "CH2O2", "Hac": "C2H4O2", "HAc": "C2H4O2", "MeOH": "CH4O", "ACN": "C2H3N", "DMSO": "C2H6OS", "IsoProp": "C3H8O"}
_REGULAR_IONS = {"H", "Na", "K", "NH4", "Cl", "CH2O2", "C2H4O2", "FA", "Hac", "HAc", "2H", "H2O"}

def _formula_mass(f):
    tot = 0.0
    for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", f):
        if el not in _A: raise KeyError(el)
        tot += _A[el] * (int(n) if n else 1)
    return tot

def normalise(name: str) -> str:
    if not isinstance(name, str): return name
    for k, v in _ABBR.items():
        name = re.sub(rf"(?<![A-Za-z]){k}(?![a-z])", v, name)
    return name

@lru_cache(maxsize=None)
def parse(name: str):
    """-> (n_M, delta, charge) or None if unparseable."""
    nm = normalise(name)
    m = re.fullmatch(r"\[(\d*)M((?:[+-]\d*[A-Za-z][A-Za-z0-9]*)*)\](\d*)([+-])", nm or "")
    if not m: return None
    n = int(m.group(1) or 1); z = int(m.group(3) or 1) * (1 if m.group(4) == "+" else -1)
    delta = 0.0
    try:
        for sign, mult, f in re.findall(r"([+-])(\d*)([A-Za-z][A-Za-z0-9]*)", m.group(2)):
            delta += (1 if sign == "+" else -1) * int(mult or 1) * _formula_mass(f)
    except KeyError:
        return None
    delta -= z * E  # positive charge: lose electrons; negative charge: gain
    return (n, delta, z)

def is_regular(name: str) -> bool:
    """Plain protonation/deprotonation/cation/anion adducts of M or 2M (no neutral losses or gains)."""
    nm = normalise(name); p = parse(name)
    if p is None: return False
    body = re.fullmatch(r"\[\d*M((?:[+-]\d*[A-Za-z][A-Za-z0-9]*)*)\]\d*[+-]", nm).group(1)
    toks = re.findall(r"([+-])(\d*)([A-Za-z][A-Za-z0-9]*)", body)
    return all(f in _REGULAR_IONS and f != "H2O" for _, _, f in toks) and "[M]" not in nm or nm in ("[M]+", "[M]-")

# harness v1.2 and earlier (EXP015 decision D-004): a guess at the host's ten adducts. It had [M]+ and [M+C2H4O2-H]- where the host has
# [M-2H2O+H]+ and [M-H2O-H]-, so the two water-loss adducts were flagged as in-source fragments. Kept only so b2's frozen feature layout
# (META_ADDUCTS) does not change.
LEGACY_TEST_LIKE_V12 = ["[M+H]+", "[M-H]-", "[M+Na]+", "[M+CH2O2-H]-", "[M+NH4]+", "[M+Cl]-", "[M-H2O+H]+", "[M+K]+", "[M]+", "[M+C2H4O2-H]-"]

# harness v1.3 (EXP019): the host's ten test adducts, quoted by several public notebooks (docs/NOTEBOOK_SURVEY_20261006.md c11; a secondary
# source, not checked against the host page). Names are matched NUMERICALLY (host_name), so spellings such as Zenodo's [M-H4O2+H]+ count.
HOST_TEN = ["[M+H]+", "[M+NH4]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M+Na]+", "[M+K]+", "[M-H]-", "[M-H2O-H]-", "[M+CH2O2-H]-", "[M+Cl]-"]
TEST_LIKE = list(HOST_TEN)

def _signature(name):
    p = parse(name) if isinstance(name, str) else None
    return p

def host_name(name):
    """Canonical host adduct name for any spelling of one of the host's ten adducts (same M multiple, charge and mass shift), else None."""
    p = _signature(name)
    if p is None: return None
    for h in HOST_TEN:
        q = parse(h)
        if p[0] == q[0] and p[2] == q[2] and abs(p[1] - q[1]) < 1e-6: return h
    return None

def polarity(name):
    p = parse(name); return None if p is None else (1 if p[2] > 0 else -1)

def neutral_from_mz(mz, name):
    p = parse(name)
    if p is None: return None
    n, d, z = p; return (mz * abs(z) - d) / n

def mz_from_neutral(M, name):
    n, d, z = parse(name); return (n * M + d) / abs(z)

def ppm(obs, calc): return (obs - calc) / calc * 1e6

_COMMON = ["[M+H]+", "[M+Na]+", "[M+K]+", "[M+NH4]+", "[M]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M+2H]2+", "[2M+H]+", "[2M+Na]+",
           "[M-H]-", "[M+Cl]-", "[M+CH2O2-H]-", "[M+C2H4O2-H]-", "[M-H2O-H]-", "[2M-H]-", "[M]-"]

def best_adduct(mz, M, pol, tol=10.0):
    """Alternative-adduct rescue: common adducts of the same polarity within tol ppm of the structure mass; closest first."""
    out = []
    for name in _COMMON:
        n, d, z = parse(name)
        if (z > 0) != (pol > 0): continue
        e = ppm(mz, (n * M + d) / abs(z))
        if abs(e) <= tol: out.append((abs(e), name))
    return [n for _, n in sorted(out)]
