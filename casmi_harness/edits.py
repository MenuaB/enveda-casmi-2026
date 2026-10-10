"""Versioned biosynthetic edit set (reaction SMARTS) for class-3 reachability. EDITS_VERSION bumps on any change.

Each edit is written in the forward direction (parent -> product). Retro (product -> parent) is the same SMARTS reversed
by swapping the two sides; we write both explicitly so each can be tested.
Stereochemistry is ignored throughout (keys are stereo-free).
"""
from __future__ import annotations
from rdkit import Chem
from rdkit.Chem import AllChem, rdChemReactions
EDITS_VERSION = "1.0"

# name: (forward SMARTS, retro SMARTS, formula delta as a dict)
_SUGAR_HEX = "[C;R]1[O;R][C;R]([CH2][OH])[C;R]([OH])[C;R]([OH])[C;R]1[OH]"
EDITS = {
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
_RXN = {}
def _rxn(smarts):
    r = _RXN.get(smarts)
    if r is None:
        r = rdChemReactions.ReactionFromSmarts(smarts); _RXN[smarts] = r
    return r

def _apply(mol, smarts, limit=400):
    out = {}
    try:
        for ps in _rxn(smarts).RunReactants((mol,), maxProducts=limit):
            for p in ps:
                try:
                    Chem.SanitizeMol(p)
                    s = Chem.MolToSmiles(p, isomericSmiles=False)
                    if "." not in s: out[s] = p
                except Exception:
                    pass
    except Exception:
        pass
    return out

def retro_parents(smiles: str, edits=None) -> dict:
    """{parent stripped smiles: edit name} one retro step."""
    mol = Chem.MolFromSmiles(smiles); res = {}
    if mol is None: return res
    for name, (fw, rv, _) in EDITS.items():
        if edits and name not in edits: continue
        for s in _apply(mol, rv): res.setdefault(s, name)
    return res

def forward_products(smiles: str, edits=None, limit=400) -> dict:
    mol = Chem.MolFromSmiles(smiles); res = {}
    if mol is None: return res
    for name, (fw, rv, _) in EDITS.items():
        if edits and name not in edits: continue
        for s in _apply(mol, fw, limit): res.setdefault(s, name)
    return res
