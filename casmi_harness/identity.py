"""Official identity: stereo-strip -> RDKit 2026.03.3 tautomer canonicalise -> InChIKey[:14].

Matches the host scorer (which canonicalises solutions after stereo stripping, discussion 744556).
Never use the shipped `inchikey14` column of train.parquet (disagrees for ~71k rows).
"""
from __future__ import annotations
import signal
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolDescriptors, Descriptors
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog("rdApp.*")
EXPECTED_RDKIT = "2026.03.3"
_taut = rdMolStandardize.TautomerEnumerator()


def require_official_rdkit():
    import rdkit
    if rdkit.__version__ != EXPECTED_RDKIT:
        raise RuntimeError(f"RDKit {rdkit.__version__} != official {EXPECTED_RDKIT}")


def strip_stereo_smiles(smiles: str) -> str | None:
    """Parse, drop all stereo, return non-isomeric canonical SMILES (what a stripped solution looks like)."""
    mol = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) else None
    if mol is None:
        return None
    return Chem.MolToSmiles(mol, isomericSmiles=False)


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def official_key(smiles: str, timeout_s: int = 0) -> str | None:
    """Official identity key of a SMILES (None if unparseable). Stereo-strip happens first."""
    s = strip_stereo_smiles(smiles)
    if s is None:
        return None
    return _key_from_stripped(s, timeout_s)


def _key_from_stripped(stripped: str, timeout_s: int = 0) -> str | None:
    mol = Chem.MolFromSmiles(stripped)
    if mol is None:
        return None
    if timeout_s:
        old = signal.signal(signal.SIGALRM, _alarm); signal.alarm(timeout_s)
    try:
        try:
            m2 = _taut.Canonicalize(mol)
            return Chem.MolToInchiKey(m2)[:14] or None
        except _Timeout:
            return None
        except (ValueError, RuntimeError, TypeError):
            return None
    finally:
        if timeout_s:
            signal.alarm(0); signal.signal(signal.SIGALRM, old)


def mol_props(smiles: str):
    """(formula, monoisotopic mass, n_fragments, formal_charge) of the SMILES as given."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    return (rdMolDescriptors.CalcMolFormula(mol), Descriptors.ExactMolWt(mol),
            len(Chem.GetMolFrags(mol)), Chem.GetFormalCharge(mol))


def murcko_generic_key(smiles: str) -> str | None:
    """Murcko generic scaffold (all atoms -> C, all bonds -> single) as canonical SMILES; '' for acyclic."""
    from rdkit.Chem.Scaffolds import MurckoScaffold
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    try:
        core = MurckoScaffold.GetScaffoldForMol(mol)
        if core.GetNumAtoms() == 0:
            return ""
        g = MurckoScaffold.MakeScaffoldGeneric(core)
        return Chem.MolToSmiles(g)
    except Exception:
        return None
