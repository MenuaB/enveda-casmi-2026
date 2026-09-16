"""Official-compatible molecular identity normalization.

The public CASMI evaluation page specifies RDKit tautomer canonicalization
(pinned at 2026.03.3) followed by comparison of the first InChIKey block.
No salt stripping, charge neutralization, or other cleanup is performed here.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from functools import lru_cache
import re
from typing import Any


OFFICIAL_RDKIT_VERSION = "2026.03.3"
# This is a rule descriptor, not a statement about the installed RDKit build.
NORMALIZER_VERSION = "rdkit-tautomer-canonicalize-to-inchikey14; official-pin=2026.03.3"
_INCHIKEY14_RE = re.compile(r"[A-Z]{14}\Z")


class NormalizationError(ValueError):
    """A structure cannot be converted into a scored molecular identity."""


class NormalizerUnavailableError(RuntimeError):
    """RDKit or its InChI support is unavailable in the active environment."""


class NormalizerVersionError(RuntimeError):
    """The active RDKit version differs from the official scorer pin."""


@dataclass(frozen=True)
class NormalizedIdentity:
    """Raw structure plus the immutable identity used for exact-match scoring."""

    raw_smiles: str
    canonical_tautomer_smiles: str
    inchikey14: str
    rdkit_version: str


def _rdkit_modules() -> tuple[Any, Any, Any]:
    """Import RDKit lazily so non-chemistry utilities remain importable."""

    try:
        from rdkit import Chem, rdBase
        from rdkit.Chem.MolStandardize import rdMolStandardize
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise NormalizerUnavailableError(
            "RDKit with MolStandardize and InChI support is required for identity scoring."
        ) from exc
    return Chem, rdBase, rdMolStandardize


def installed_rdkit_version() -> str:
    """Return the RDKit build used by this normalizer."""

    _, rd_base, _ = _rdkit_modules()
    return str(rd_base.rdkitVersion)


def normalizer_status() -> dict[str, object]:
    """Return manifest-ready runtime evidence without claiming scorer fidelity."""

    installed = installed_rdkit_version()
    return {
        "normalization_rule": "RDKit TautomerEnumerator.Canonicalize -> InChIKey14",
        "official_rdkit_version": OFFICIAL_RDKIT_VERSION,
        "installed_rdkit_version": installed,
        "official_version_match": installed == OFFICIAL_RDKIT_VERSION,
    }


def require_official_rdkit_version() -> None:
    """Fail closed when a scored run has not pinned the published scorer build."""

    installed = installed_rdkit_version()
    if installed != OFFICIAL_RDKIT_VERSION:
        raise NormalizerVersionError(
            f"Official scorer specifies RDKit {OFFICIAL_RDKIT_VERSION}; active version is {installed}."
        )


def is_scored_identity(value: object) -> bool:
    """Whether *value* has the expected first-InChIKey-block representation."""

    return isinstance(value, str) and _INCHIKEY14_RE.fullmatch(value) is not None


def validate_scored_identity(value: object, *, field_name: str = "identity") -> str:
    """Validate a normalized identity without silently changing it."""

    if not is_scored_identity(value):
        raise NormalizationError(
            f"{field_name} must be an uppercase 14-character InChIKey block, got {value!r}."
        )
    return value


def _validate_smiles_input(smiles: object) -> str:
    if not isinstance(smiles, str):
        raise NormalizationError(f"SMILES must be a string, got {type(smiles).__name__}.")
    # This removes accidental surrounding whitespace; it is not chemistry cleanup.
    value = smiles.strip()
    if not value:
        raise NormalizationError("SMILES must not be empty.")
    return value


@lru_cache(maxsize=250_000)
def _normalize_cached(smiles: str) -> NormalizedIdentity:
    chem, rd_base, rd_mol_standardize = _rdkit_modules()
    molecule = chem.MolFromSmiles(smiles)
    if molecule is None:
        raise NormalizationError(f"RDKit could not parse SMILES {smiles!r}.")
    try:
        # Deliberately do not call Cleanup(), FragmentParent(), or Uncharger().
        canonical_tautomer = rd_mol_standardize.TautomerEnumerator().Canonicalize(molecule)
    except Exception as exc:  # RDKit backend exceptions vary by version/build.
        raise NormalizationError(f"RDKit could not canonicalize tautomer for {smiles!r}.") from exc
    if canonical_tautomer is None:
        raise NormalizationError(f"RDKit could not canonicalize tautomer for {smiles!r}.")
    try:
        inchikey = chem.MolToInchiKey(canonical_tautomer)
    except Exception as exc:
        raise NormalizationError(f"RDKit could not generate an InChIKey for {smiles!r}.") from exc
    inchikey14 = inchikey.split("-", maxsplit=1)[0]
    validate_scored_identity(inchikey14, field_name="generated InChIKey14")
    return NormalizedIdentity(
        raw_smiles=smiles,
        canonical_tautomer_smiles=chem.MolToSmiles(
            canonical_tautomer, canonical=True, isomericSmiles=True
        ),
        inchikey14=inchikey14,
        rdkit_version=str(rd_base.rdkitVersion),
    )


def normalize_smiles(
    smiles: object, *, require_official_version: bool = False
) -> NormalizedIdentity:
    """Normalize one SMILES under the documented scoring convention.

    ``require_official_version=True`` is intended for scored experiment runs.
    The default remains useful for fixtures and schema/audit work, but it is not
    evidence of exact scorer fidelity if the installed RDKit build differs.
    """

    if require_official_version:
        require_official_rdkit_version()
    return _normalize_cached(_validate_smiles_input(smiles))


def normalize_identity(
    smiles: object, *, require_official_version: bool = False
) -> str:
    """Return only the molecule-level identity used by the exact-match scorer."""

    return normalize_smiles(
        smiles, require_official_version=require_official_version
    ).inchikey14


class NormalizationCache:
    """Small streaming cache for data audits that normalize repeated structures once.

    The cache is in-memory and intentionally stores only normalized identities,
    never raw data rows or peak arrays.  It complements the module cache by
    exposing hit/miss accounting to the streaming data layer.
    """

    def __init__(self, *, max_entries: int = 250_000, require_official_version: bool = False):
        if max_entries <= 0:
            raise ValueError("max_entries must be positive.")
        self.max_entries = max_entries
        self.require_official_version = require_official_version
        self._entries: OrderedDict[str, NormalizedIdentity] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def normalize(self, smiles: object) -> NormalizedIdentity:
        key = _validate_smiles_input(smiles)
        cached = self._entries.get(key)
        if cached is not None:
            self._entries.move_to_end(key)
            self.hits += 1
            return cached
        self.misses += 1
        value = normalize_smiles(
            key, require_official_version=self.require_official_version
        )
        self._entries[key] = value
        if len(self._entries) > self.max_entries:
            self._entries.popitem(last=False)
        return value

    def get(self, smiles: object) -> NormalizedIdentity:
        """Alias for callers that use cache-like ``get`` terminology."""

        return self.normalize(smiles)

    def identity(self, smiles: object) -> str:
        """Normalize one structure and return its InChIKey14 only."""

        return self.normalize(smiles).inchikey14

    def clear(self) -> None:
        self._entries.clear()
        self.hits = 0
        self.misses = 0

    @property
    def size(self) -> int:
        return len(self._entries)


def clear_normalization_cache() -> None:
    """Clear module-level cached chemistry results after an environment change."""

    _normalize_cached.cache_clear()
