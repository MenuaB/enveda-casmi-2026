"""EXP023 class-3 generation library (pure functions; embedded verbatim into the hidden-run notebook, hash checked).

Everything here is label-free: seeds come from R's lists, the engines' lists, engine 1's library analogues and the structure universe; a candidate is kept only if its
official identity (stereo stripped, RDKit tautomer canonical, InChIKey14) is not in the structure universe, not in R's final lists and not in the engines' lists (novelty filter).

Edit set v1.0 is `casmi_harness/edits.py` verbatim (EDITS_VERSION 1.0; tests assert equality); v1.1 (round 2 only) adds the entries in EDITS_V11.
Formula arithmetic: a target formula F is reached from a seed of formula F - delta_e by one forward edit e (reverse-edit index), or from any seed by an edit whose delta lands on F.
"""
from __future__ import annotations

import math
import re
import signal
import time

import numpy as np
from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize
from rdkit.Chem import rdChemReactions
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

RDLogger.DisableLog("rdApp.*")
GENLIB_VERSION = "1.0"
EDITS_VERSION = "1.0"

MONO = {"H": 1.00782503207, "C": 12.0, "N": 14.0030740048, "O": 15.99491461956, "F": 18.99840322, "P": 30.97376163, "S": 31.972071, "Cl": 34.96885268, "Br": 78.9183371,
        "I": 126.904473, "Na": 22.9897692809, "K": 38.96370668, "B": 11.0093054, "Si": 27.9769265325, "Se": 79.9165213, "As": 74.9215965, "Fe": 55.9349375, "Mg": 23.9850417, "Ca": 39.96259098,
        "Cu": 62.9295975, "Zn": 63.9291422, "Mn": 54.9380451, "Co": 58.933195, "Ni": 57.9353429, "Sn": 119.9021947, "Hg": 201.970643, "Pt": 194.964791, "Au": 196.966552, "Ag": 106.905093}
_FORMULA_RE = re.compile(r"([A-Z][a-z]?)(\d*)")

# ------------------------------------------------------------------------------------------------------------------------------- formulas


def parse_formula(formula: str) -> dict:
    """'C15H10O7' -> {'C': 15, 'H': 10, 'O': 7}; charges ('+', '-') and dots are not supported (neutral universe formulas only)."""
    out: dict = {}
    for el, n in _FORMULA_RE.findall(formula):
        out[el] = out.get(el, 0) + (int(n) if n else 1)
    return out


def hill(counts: dict) -> str:
    """Hill notation as RDKit's CalcMolFormula writes it for neutral molecules (C, H, then alphabetical; no C: alphabetical)."""
    counts = {e: n for e, n in counts.items() if n}
    if "C" in counts:
        order = ["C"] + (["H"] if "H" in counts else []) + sorted(e for e in counts if e not in ("C", "H"))
    else:
        order = (["H"] if "H" in counts else []) + sorted(e for e in counts if e != "H")
    return "".join(f"{e}{counts[e] if counts[e] != 1 else ''}" for e in order)


def formula_mass(counts: dict) -> float:
    return sum(MONO[e] * n for e, n in counts.items())


def shift_formula(counts: dict, delta: dict, sign: int = 1):
    """counts + sign * delta, or None when an element count goes negative."""
    out = dict(counts)
    for e, n in delta.items():
        out[e] = out.get(e, 0) + sign * n
        if out[e] < 0:
            return None
        if out[e] == 0:
            del out[e]
    return out


def mol_formula_counts(mol) -> dict:
    return parse_formula(CalcMolFormula(mol))


# ------------------------------------------------------------------------------------------------------------------------------- edits
_SUGAR_HEX = "[C;R]1[O;R][C;R]([CH2][OH])[C;R]([OH])[C;R]([OH])[C;R]1[OH]"
# name: (forward SMARTS, retro SMARTS, formula delta)   -- v1.0 = casmi_harness/edits.py verbatim
EDITS_V10 = {
    "hydroxylation": ("[#6;!H0:1]>>[#6:1]O", "[#6:1][OX2H1]>>[#6:1]", dict(O=1)),
    "O-methylation": ("[OX2H1:1]>>[O:1]C", "[OX2:1][CH3]>>[O:1]", dict(C=1, H=2)),
    "N-methylation": ("[NX3;H1,H2:1]>>[N:1]C", "[NX3:1][CH3]>>[N:1]", dict(C=1, H=2)),
    "C-methylation": ("[#6;!H0:1]>>[#6:1]C", "[#6:1][CH3]>>[#6:1]", dict(C=1, H=2)),
    "hexosylation": ("[OX2H1:1]>>[O:1]C1OC(CO)C(O)C(O)C1O", f"[OX2:1]{_SUGAR_HEX}>>[O:1]", dict(C=6, H=10, O=5)),
    "pentosylation": ("[OX2H1:1]>>[O:1]C1OCC(O)C(O)C1O", "[OX2:1][C;R]1[O;R][CH2;R][C;R]([OH])[C;R]([OH])[C;R]1[OH]>>[O:1]", dict(C=5, H=8, O=4)),
    "deoxyhexosylation": ("[OX2H1:1]>>[O:1]C1OC(C)C(O)C(O)C1O", "[OX2:1][C;R]1[O;R][C;R]([CH3])[C;R]([OH])[C;R]([OH])[C;R]1[OH]>>[O:1]", dict(C=6, H=10, O=4)),
    "acetylation": ("[OX2H1,NX3;H1,H2:1]>>[*:1]C(C)=O", "[O,N:1][CX3](=O)[CH3]>>[*:1]", dict(C=2, H=2, O=1)),
    "malonylation": ("[OX2H1:1]>>[O:1]C(=O)CC(=O)O", "[OX2:1]C(=O)[CH2]C(=O)[OH]>>[O:1]", dict(C=3, H=2, O=3)),
    "coumaroylation": ("[OX2H1:1]>>[O:1]C(=O)C=Cc1ccc(O)cc1", "[OX2:1]C(=O)[CH]=[CH]c1ccc([OH])cc1>>[O:1]", dict(C=9, H=6, O=2)),
    "galloylation": ("[OX2H1:1]>>[O:1]C(=O)c1cc(O)c(O)c(O)c1", "[OX2:1]C(=O)c1cc([OH])c([OH])c([OH])c1>>[O:1]", dict(C=7, H=4, O=4)),
    "O-prenylation": ("[OX2H1:1]>>[O:1]CC=C(C)C", "[OX2:1][CH2][CH]=C([CH3])[CH3]>>[O:1]", dict(C=5, H=8)),
    "C-prenylation": ("[c;!H0:1]>>[c:1]CC=C(C)C", "[c:1][CH2][CH]=C([CH3])[CH3]>>[c:1]", dict(C=5, H=8)),
    "sulfation": ("[OX2H1:1]>>[O:1]S(=O)(=O)O", "[OX2:1]S(=O)(=O)[OH]>>[O:1]", dict(S=1, O=3)),
    "dehydration": ("[CX4;!H0:1][CX4:2][OX2H1]>>[C:1]=[C:2]", "[C:1]=[C:2]>>[C:1][C:2]O", dict(O=-1, H=-2)),
    "dehydrogenation": ("[CX4;!H0:1][CX4;!H0:2]>>[C:1]=[C:2]", "[C:1]=[C:2]>>[C:1][C:2]", dict(H=-2)),
    "hydrogenation": ("[C:1]=[C:2]>>[C:1][C:2]", "[CX4;!H0:1][CX4;!H0:2]>>[C:1]=[C:2]", dict(H=2)),
    "lactonisation": ("([OX2H1:1].[CX3:2](=[O:3])[OX2H1])>>[O:1][C:2]=[O:3]", "[O;R:1]-[C;R:2]=[O:3]>>([OH:1].[C:2](=[O:3])O)", dict(O=-1, H=-2)),
}
# round-2 additions (v1.1): demethylation, deglycosylation, other acyl sugars, epoxidation, O-glucuronidation, caffeoyl/feruloyl esters
EDITS_V11 = {
    "O-demethylation": ("[OX2:1][CH3]>>[O:1]", "[OX2H1:1]>>[O:1]C", dict(C=-1, H=-2)),
    "deglycosylation": (f"[OX2:1]{_SUGAR_HEX}>>[O:1]", "[OX2H1:1]>>[O:1]C1OC(CO)C(O)C(O)C1O", dict(C=-6, H=-10, O=-5)),
    "epoxidation": ("[C;!$(C-[OH]):1]=[C:2]>>[C:1]1O[C:2]1", "[C:1]1O[C:2]1>>[C:1]=[C:2]", dict(O=1)),
    "glucuronidation": ("[OX2H1:1]>>[O:1]C1OC(C(=O)O)C(O)C(O)C1O", "[OX2:1][C;R]1[O;R][C;R]([CX3](=O)[OH])[C;R]([OH])[C;R]([OH])[C;R]1[OH]>>[O:1]", dict(C=6, H=8, O=6)),
    "caffeoylation": ("[OX2H1:1]>>[O:1]C(=O)C=Cc1ccc(O)c(O)c1", "[OX2:1]C(=O)[CH]=[CH]c1ccc([OH])c([OH])c1>>[O:1]", dict(C=9, H=6, O=3)),
    "feruloylation": ("[OX2H1:1]>>[O:1]C(=O)C=Cc1ccc(O)c(OC)c1", "[OX2:1]C(=O)[CH]=[CH]c1ccc([OH])c(OC)c1>>[O:1]", dict(C=10, H=8, O=3)),
}
EDITS = EDITS_V10

_RXN: dict = {}


def _rxn(smarts: str):
    r = _RXN.get(smarts)
    if r is None:
        r = rdChemReactions.ReactionFromSmarts(smarts)
        _RXN[smarts] = r
    return r


def apply_forward(mol, name: str, edits: dict | None = None, limit: int = 400) -> dict:
    """{product canonical stereo-free SMILES: 1} of one forward edit (single-fragment, sanitized products only)."""
    edits = edits or EDITS
    out: dict = {}
    try:
        for products in _rxn(edits[name][0]).RunReactants((mol,), maxProducts=limit):
            for p in products:
                try:
                    Chem.SanitizeMol(p)
                    s = Chem.MolToSmiles(p, isomericSmiles=False)
                except Exception:
                    continue
                if "." not in s:
                    out[s] = out.get(s, 0) + 1
    except Exception:
        pass
    return out


def delta_of(name: str, edits: dict | None = None) -> dict:
    return (edits or EDITS)[name][2]


# ------------------------------------------------------------------------------------------------------------------------------- sanity / identity
_TAUT = rdMolStandardize.TautomerEnumerator()
_GEM_DIOL = Chem.MolFromSmarts("[CX4]([OX2H1])[OX2H1]")
_ENOL_ON_SP2N = Chem.MolFromSmarts("[OX2H1][CX3]=[CX3]")
_PEROXIDE = Chem.MolFromSmarts("[OX2][OX2]")
_SMALL_RING_LACTONE = Chem.MolFromSmarts("[C;r3,r4](=O)[O;r3,r4]")
_NN = Chem.MolFromSmarts("[#7]~[#7]")
MAX_KEY_HEAVY = 100
MAX_KEY_NN = 2     # tautomer canonicalisation can run for hours on molecules with many N-N bonds (EXP021) and is not interruptible from Python: such molecules get no key and are dropped


class KeyTimeout(Exception):
    pass


def _alarm(signum, frame):
    raise KeyTimeout()


def official_key(smiles: str, timeout_s: int = 5):
    """Official identity: stereo strip -> RDKit tautomer canonicalisation -> InChIKey[:14]. None when unparseable or on timeout (a candidate without a key is dropped)."""
    mol = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) else None
    if mol is None:
        return None
    try:
        if mol.GetNumHeavyAtoms() > MAX_KEY_HEAVY or len(mol.GetSubstructMatches(_NN)) > MAX_KEY_NN:
            return None
        s = Chem.MolToSmiles(mol, isomericSmiles=False)
        mol = Chem.MolFromSmiles(s)
        if mol is None:
            return None
    except Exception:
        return None
    old = signal.signal(signal.SIGALRM, _alarm) if timeout_s else None
    if timeout_s:
        signal.alarm(timeout_s)
    try:
        m2 = _TAUT.Canonicalize(mol)
        return Chem.MolToInchiKey(m2)[:14] or None
    except (KeyTimeout, ValueError, RuntimeError, TypeError):
        return None
    finally:
        if timeout_s:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old)


def sane(mol, seed_mol=None) -> bool:
    """Basic structure sanity for generated candidates: one fragment, net charge unchanged from the seed, no gem-diol / peroxide / strained lactone."""
    try:
        if len(Chem.GetMolFrags(mol)) != 1:
            return False
        if seed_mol is not None and Chem.GetFormalCharge(mol) != Chem.GetFormalCharge(seed_mol):
            return False
        if mol.HasSubstructMatch(_GEM_DIOL) or mol.HasSubstructMatch(_PEROXIDE) or mol.HasSubstructMatch(_SMALL_RING_LACTONE):
            return False
        ri = mol.GetRingInfo()
        if seed_mol is not None:
            small = sum(1 for r in ri.AtomRings() if len(r) < 5)
            small0 = sum(1 for r in seed_mol.GetRingInfo().AtomRings() if len(r) < 5)
            if small > small0 + 1:     # epoxidation adds one 3-ring; nothing else may
                return False
        return True
    except Exception:
        return False


class KeySet:
    """Sorted fixed-width byte keys; `contains` is a vectorised searchsorted."""

    def __init__(self, sorted_keys: np.ndarray):
        self.keys = sorted_keys

    def contains(self, keys) -> np.ndarray:
        kb = np.array([k.encode() if isinstance(k, str) else k for k in keys], dtype="S14")
        if len(kb) == 0:
            return np.zeros(0, bool)
        pos = np.minimum(np.searchsorted(self.keys, kb), len(self.keys) - 1)
        return self.keys[pos] == kb


def novel_keys(keys, universe: KeySet, blocked: set) -> np.ndarray:
    """True where a key is valid, not in the universe and not in `blocked` (R's lists / engine lists). The only definition of novelty (unit-tested)."""
    in_u = universe.contains([k if k else "" for k in keys])
    return np.array([(k is not None) and (not iu) and (k not in blocked) for k, iu in zip(keys, in_u)], bool)


# ------------------------------------------------------------------------------------------------------------------------------- priors


NP_FLOOR = -3.0   # sanity floor on Ertl NP-likeness (the dev truths run from -2.7 [drug-like timsTOF] to +3; EXP015's NP-like queries are >= 0): it removes degenerate structures, not drug-like answers


def np_floor_mask(np_scores, floor: float = NP_FLOOR):
    """Boolean keep-mask: candidates whose NP-likeness is below the floor are dropped; a candidate without a score (NaN) is kept."""
    a = np.asarray(np_scores, np.float64)
    return ~(np.isfinite(a) & (a < floor))


def edit_log_prior(priors: dict, edit: str, n_sites: int) -> float:
    """log of (COCONUT edit prior / number of sites the edit had on this seed): sites of one edit on one seed are equally likely a priori."""
    return math.log(max(priors.get(edit, 1e-6), 1e-9)) - math.log(max(int(n_sites), 1))


def z(x) -> np.ndarray:
    x = np.asarray(x, np.float64)
    x = np.where(np.isfinite(x), x, np.nan)
    if np.isnan(x).all():
        return np.zeros(len(x))
    sd = np.nanstd(x)
    return np.nan_to_num((x - np.nanmean(x)) / (sd + 1e-9), nan=-10.0)


def combine_scores(parts: dict, weights: dict) -> np.ndarray:
    """z(Mirror) + w_g z(GLACIER) + w_f z(f.z) + w_p z(NP prior) + w_e log(edit prior); a missing part (all NaN / None) contributes 0, never a -10 fill-in.

    parts: name -> array over candidates (NaN where a candidate has no score); weights: name -> w ('mirror' is the unit anchor, default 1.0).
    The edit prior enters as its raw log (not z-scored), as in the plan."""
    n = len(next(iter(parts.values())))
    total = np.zeros(n)
    for name, arr in parts.items():
        w = weights.get(name, 0.0)
        if not w:
            continue
        a = np.asarray(arr, np.float64)
        if name == "edit":
            total += w * np.nan_to_num(a, nan=float(np.nanmin(a)) if np.isfinite(a).any() else 0.0)
            continue
        finite = np.isfinite(a)
        if finite.mean() < 0.5:        # forward evidence for under half of the pool is dropped, never mixed with fill-ins
            continue
        zz = z(a)
        zz[~finite] = float(np.nanmin(zz[finite]))
        total += w * zz
    return total


# ------------------------------------------------------------------------------------------------------------------------------- universe view
FLAG_NEUTRAL, FLAG_COCONUT, FLAG_PUBCHEM, FLAG_NP, FLAG_POOL, FLAG_TRAIN, FLAG_ELIG = 1, 2, 4, 8, 16, 32, 64
SEED_NP_MASK = FLAG_COCONUT | FLAG_NP | FLAG_POOL | FLAG_TRAIN        # NP databases + pipeline pool + train library = the "NP-first" seed source


class UniverseView:
    """Memory-mapped universe asset (exp020-universe-v1 layout): mass-sorted rows with fid / flags / pop / smiles.

    row_mask (optional bool array over all rows) hides rows from seed draws: the dev sets hide their own truth, its key twins and (C3-time) every post-cutoff structure.
    """

    def __init__(self, root, row_mask=None, formulas=None):
        from pathlib import Path
        root = Path(root)
        self.mass = np.load(root / "mass.npy", mmap_mode="r")
        self.fid = np.load(root / "fid.npy", mmap_mode="r")
        self.flags = np.load(root / "flags.npy", mmap_mode="r")
        self.pop = np.load(root / "pop.npy", mmap_mode="r")
        self.off = np.load(root / "smiles_off.npy", mmap_mode="r")
        self.bin = np.memmap(root / "smiles.bin", dtype="u1", mode="r")
        import json
        self.formulas = formulas if formulas is not None else json.loads((root / "formulas.json").read_text())
        self.row_mask = row_mask

    def smiles(self, rows) -> list:
        return [bytes(self.bin[self.off[r]:self.off[r + 1]]).decode("ascii") for r in rows]

    def rows_for_formula(self, counts: dict, kind: str = "np", tol_da: float = 0.0008) -> np.ndarray:
        """Absolute rows whose formula equals `counts` exactly, eligible (neutral, single fragment, known), of the requested seed kind:
        'np' = NP databases / pool / train, 'pubchem' = PubChem-only (not NP / pool / train), 'all' = both."""
        m = formula_mass(counts)
        a = int(np.searchsorted(self.mass, m - tol_da, "left"))
        b = int(np.searchsorted(self.mass, m + tol_da, "right"))
        if b <= a:
            return np.zeros(0, np.int64)
        fid = np.asarray(self.fid[a:b])
        want = hill(counts)
        hit = [i for i in np.unique(fid) if self.formulas[int(i)] == want]
        if not hit:
            return np.zeros(0, np.int64)
        sel = np.isin(fid, hit)
        fl = np.asarray(self.flags[a:b])
        sel &= (fl & FLAG_ELIG) > 0
        if kind == "np":
            sel &= (fl & SEED_NP_MASK) > 0
        elif kind == "npdb":                      # NP databases only (COCONUT 2026 / LOTUS / NPAtlas): EXP015's seed definition; the pool and the train library are excluded
            sel &= (fl & (FLAG_COCONUT | FLAG_NP)) > 0
        elif kind == "pubchem":
            sel &= (fl & SEED_NP_MASK) == 0
        rows = a + np.flatnonzero(sel)
        if self.row_mask is not None and len(rows):
            rows = rows[~np.asarray(self.row_mask[rows])]
        return rows.astype(np.int64)


# ------------------------------------------------------------------------------------------------------------------------------- generation
def forward_edit(mol, seed_counts: dict, name: str, targets: dict, edits: dict | None = None, limit: int = 400) -> dict:
    """One forward edit of one seed. Returns {product SMILES: product mol-free record} for sanitized, sane, single-fragment products whose formula is a target.

    targets: {Hill formula: counts}. The edit is skipped (cheaply) unless seed formula + delta is a target formula.
    """
    edits = edits or EDITS
    land = shift_formula(seed_counts, edits[name][2])
    if land is None or hill(land) not in targets:
        return {}
    want = hill(land)
    out: dict = {}
    try:
        for products in _rxn(edits[name][0]).RunReactants((mol,), maxProducts=limit):
            for p in products:
                try:
                    Chem.SanitizeMol(p)
                except Exception:
                    continue
                if not sane(p, mol):
                    continue
                try:
                    if hill(mol_formula_counts(p)) != want:
                        continue
                    s = Chem.MolToSmiles(p, isomericSmiles=False)
                except Exception:
                    continue
                if "." in s:
                    continue
                out[s] = want
    except Exception:
        pass
    return out


def expand_seeds(seeds: list, targets: dict, priors: dict, edits: dict | None = None, deadline: float | None = None, limit: int = 400) -> dict:
    """Apply every edit that lands on a target formula to every seed.

    seeds: [(smiles, tag, base_log_prior)] (base_log_prior 0 for first-stage seeds; the first edit's log prior for second-stage seeds).
    Returns {product SMILES: {'edit': name, 'lp': best edit log prior, 'tags': set(seed tags), 'seed': seed SMILES, 'formula': Hill}}.
    """
    edits = edits or EDITS
    out: dict = {}
    for smi, tag, base_lp in seeds:
        if deadline is not None and time.time() > deadline:
            break
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            continue
        try:
            counts = mol_formula_counts(mol)
        except Exception:
            continue
        for name in edits:
            products = forward_edit(mol, counts, name, targets, edits, limit)
            if not products:
                continue
            for s, f in products.items():
                lp = base_lp + edit_log_prior(priors, name, len(products))
                rec = out.get(s)
                if rec is None:
                    out[s] = {"edit": name, "lp": lp, "tags": {tag}, "seed": smi, "formula": f}
                else:
                    rec["tags"].add(tag)
                    if lp > rec["lp"]:
                        rec["lp"], rec["edit"], rec["seed"] = lp, name, smi
    return out


def reverse_seeds(U: UniverseView, hyps: list, edits: dict | None, kind: str, fz_fn, per_edit: int, pre_cap: int, tag: str, deadline: float | None = None) -> tuple:
    """Reverse-edit index: for every hypothesis formula F and edit e, universe structures of formula F - delta_e (kind 'np' | 'pubchem'), capped per (F, e) by
    z(f.z) + z(pop) over the `pre_cap` most popular. Returns ([(smiles, tag, 0.0)], stats)."""
    edits = edits or EDITS
    seeds, seen, stats = [], set(), {"pairs": 0, "rows": 0, "kept": 0}
    for hf, counts, _p in hyps:
        for name, (_fw, _rv, delta) in edits.items():
            if deadline is not None and time.time() > deadline:
                return seeds, stats
            g = shift_formula(counts, delta, -1)
            if g is None or sum(g.values()) == 0:
                continue
            rows = U.rows_for_formula(g, kind)
            stats["pairs"] += 1
            if not len(rows):
                continue
            stats["rows"] += int(len(rows))
            pop = np.asarray(U.pop[rows], np.float64)
            if len(rows) > pre_cap:
                keep = np.argsort(-pop, kind="stable")[:pre_cap]
                rows, pop = rows[keep], pop[keep]
            smis = U.smiles(rows)
            if len(rows) > per_edit:
                fz = np.asarray(fz_fn(smis), np.float64)
                score = z(fz) + z(pop)
                keep = np.argsort(-score, kind="stable")[:per_edit]
                smis = [smis[i] for i in keep]
            for s in smis:
                if s not in seen:
                    seen.add(s)
                    seeds.append((s, tag, 0.0))
            stats["kept"] += len(smis)
    return seeds, stats


def novelty_pass(order_smiles: list, universe: KeySet, blocked: set, n_target: int, max_tries: int, timeout_s: int = 5, chunk: int = 64) -> tuple:
    """Walk candidates in prefilter order, compute official keys, keep the first n_target distinct novel identities.
    Returns (kept [(smiles, key)], stats). A candidate whose key cannot be computed is dropped; two SMILES with one key keep the first."""
    kept, seen, tried, nokey, in_universe, blocked_n, dup = [], set(), 0, 0, 0, 0, 0
    for i in range(0, min(len(order_smiles), max_tries), chunk):
        batch = order_smiles[i:min(i + chunk, max_tries)]
        keys = [official_key(s, timeout_s) for s in batch]
        tried += len(batch)
        in_u = universe.contains([k or "" for k in keys])
        for s, k, iu in zip(batch, keys, in_u):
            if k is None:
                nokey += 1
            elif iu:
                in_universe += 1
            elif k in blocked:
                blocked_n += 1
            elif k in seen:
                dup += 1
            else:
                seen.add(k)
                kept.append((s, k))
        if len(kept) >= n_target:
            kept = kept[:n_target]
            break
    return kept, {"tried": tried, "no_key": nokey, "in_universe": in_universe, "blocked": blocked_n, "duplicate": dup, "kept": len(kept)}


# ------------------------------------------------------------------------------------------------------------------------------- genetic search (V4)
# Formula-constrained local moves: a retro edit removes a biosynthetic substituent at one site, a forward edit of equal formula delta puts it back at another site (or as an equal-delta
# relative: O-/C-/N-methyl, O-/C-prenyl), so every child has the parent's formula by construction. Crossover recombines BRICS fragments of two parents and keeps formula-matching children.
RELOCATABLE = ("hydroxylation", "O-methylation", "N-methylation", "C-methylation", "acetylation", "hexosylation", "pentosylation", "deoxyhexosylation", "malonylation", "coumaroylation",
               "galloylation", "O-prenylation", "C-prenylation", "sulfation", "dehydrogenation")


def retro_parents(mol, name: str, edits: dict | None = None, limit: int = 30) -> dict:
    """{parent SMILES: parent mol} of one retro edit (single-fragment, sanitized)."""
    edits = edits or EDITS
    out: dict = {}
    try:
        for products in _rxn(edits[name][1]).RunReactants((mol,), maxProducts=limit):
            for p in products:
                try:
                    Chem.SanitizeMol(p)
                    s = Chem.MolToSmiles(p, isomericSmiles=False)
                except Exception:
                    continue
                if "." not in s and s not in out:
                    out[s] = Chem.MolFromSmiles(s)
    except Exception:
        pass
    return {s: m for s, m in out.items() if m is not None}


def mutate(smiles: str, targets: dict, priors: dict, rng, edits: dict | None = None, max_children: int = 12, parents_per_edit: int = 3, deadline: float | None = None) -> dict:
    """Relocation moves of one individual. Returns {child SMILES: record} (records as expand_seeds: edit label, log prior, tags, seed)."""
    edits = edits or EDITS
    mol = Chem.MolFromSmiles(smiles)
    out: dict = {}
    if mol is None:
        return out
    names = [n for n in RELOCATABLE if n in edits]
    rng.shuffle(names)
    for e in names:
        if len(out) >= max_children or (deadline is not None and time.time() > deadline):
            break
        parents = retro_parents(mol, e, edits)
        if not parents:
            continue
        keys = list(parents)
        rng.shuffle(keys)
        same_delta = [n for n in edits if edits[n][2] == edits[e][2]]
        for pk in keys[:parents_per_edit]:
            pm = parents[pk]
            pc = mol_formula_counts(pm)
            for n in same_delta:
                prod = forward_edit(pm, pc, n, targets, edits, 40)
                for s in prod:
                    if s != smiles and s not in out:
                        out[s] = {"edit": f"GA:{e}>{n}", "lp": 0.0, "tags": {"GA"}, "seed": smiles, "formula": prod[s]}
    return out


def crossover(smiles_a: str, smiles_b: str, targets: dict, rng, max_children: int = 6, max_tries: int = 400) -> dict:
    """BRICS recombination of two parents; children must have a target formula, be sane and single-fragment."""
    from rdkit.Chem import BRICS
    out: dict = {}
    ma, mb = Chem.MolFromSmiles(smiles_a), Chem.MolFromSmiles(smiles_b)
    if ma is None or mb is None:
        return out
    try:
        frags = sorted(BRICS.BRICSDecompose(ma) | BRICS.BRICSDecompose(mb))
        mols = [Chem.MolFromSmiles(f) for f in frags]
        mols = [m for m in mols if m is not None]
        if len(mols) < 2:
            return out
        tries = 0
        for child in BRICS.BRICSBuild(mols, maxDepth=1, scrambleReagents=True):
            tries += 1
            if tries > max_tries or len(out) >= max_children:
                break
            try:
                Chem.SanitizeMol(child)
                if hill(mol_formula_counts(child)) not in targets or not sane(child):
                    continue
                s = Chem.MolToSmiles(child, isomericSmiles=False)
            except Exception:
                continue
            if "." not in s and s not in (smiles_a, smiles_b):
                out[s] = {"edit": "GA:crossover", "lp": 0.0, "tags": {"GAX"}, "seed": smiles_a, "formula": hill(mol_formula_counts(child))}
    except Exception:
        pass
    return out
