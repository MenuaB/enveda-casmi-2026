"""Explicit neutral-mass conversions for the protocol's audited ion forms.

These conversions are for release auditing and the mass-only baseline.  They
intentionally support only the ten forms named in ``EXPERIMENT_001.md``;
unknown strings are reported rather than guessed from punctuation.
"""

from __future__ import annotations

from dataclasses import dataclass
import math


# Monoisotopic neutral atomic masses (Da) and electron mass.  Proton mass is
# the conventional ionic mass used by MS software; ion additions/subtractions
# below explicitly account for charge rather than treating symbols as charges.
ELECTRON_MASS = 0.000548579909065
HYDROGEN_MASS = 1.00782503223
CARBON_MASS = 12.0
NITROGEN_MASS = 14.00307400443
OXYGEN_MASS = 15.99491461957
SODIUM_MASS = 22.9897692820
POTASSIUM_MASS = 38.9637064864
CHLORINE_MASS = 34.968852682
PROTON_MASS = 1.007276466621

WATER_MASS = 2 * HYDROGEN_MASS + OXYGEN_MASS
AMMONIUM_CATION_MASS = NITROGEN_MASS + 4 * HYDROGEN_MASS - ELECTRON_MASS
SODIUM_CATION_MASS = SODIUM_MASS - ELECTRON_MASS
POTASSIUM_CATION_MASS = POTASSIUM_MASS - ELECTRON_MASS
CHLORIDE_ANION_MASS = CHLORINE_MASS + ELECTRON_MASS
FORMIC_ACID_MASS = CARBON_MASS + 2 * HYDROGEN_MASS + 2 * OXYGEN_MASS


class AdductError(ValueError):
    """An ion form or mass value is not supported by this explicit table."""


@dataclass(frozen=True)
class AdductSpec:
    """One fully specified ion conversion.

    ``signed_mass_delta_da`` is added to ``molecule_count * neutral_mass``
    before division by ``abs(charge)``.
    """

    label: str
    molecule_count: int
    charge: int
    signed_mass_delta_da: float

    def __post_init__(self) -> None:
        if not self.label:
            raise AdductError("Adduct labels must not be empty.")
        if self.molecule_count <= 0:
            raise AdductError("molecule_count must be positive.")
        if self.charge == 0:
            raise AdductError("Adduct charge must be nonzero.")
        if not math.isfinite(self.signed_mass_delta_da):
            raise AdductError("Adduct mass delta must be finite.")

    @property
    def absolute_charge(self) -> int:
        return abs(self.charge)

    def precursor_mz(self, neutral_mass: float) -> float:
        """Convert a neutral monoisotopic mass to precursor m/z."""

        neutral = _positive_finite(neutral_mass, field_name="neutral_mass")
        mz = (self.molecule_count * neutral + self.signed_mass_delta_da) / self.absolute_charge
        if mz <= 0:
            raise AdductError(
                f"{self.label} produces nonpositive m/z for neutral mass {neutral_mass!r}."
            )
        return mz

    def neutral_mass(self, precursor_mz: float) -> float:
        """Recover neutral monoisotopic mass from precursor m/z."""

        mz = _positive_finite(precursor_mz, field_name="precursor_mz")
        neutral = (mz * self.absolute_charge - self.signed_mass_delta_da) / self.molecule_count
        if neutral <= 0:
            raise AdductError(
                f"{self.label} produces nonpositive neutral mass for m/z {precursor_mz!r}."
            )
        return neutral


# Keep this tuple ordered for deterministic reporting and round-trip tests.
REQUIRED_ADDUCTS: tuple[AdductSpec, ...] = (
    AdductSpec("[M+H]+", 1, +1, PROTON_MASS),
    AdductSpec("[M+NH4]+", 1, +1, AMMONIUM_CATION_MASS),
    AdductSpec("[M-H2O+H]+", 1, +1, -WATER_MASS + PROTON_MASS),
    AdductSpec("[M-2H2O+H]+", 1, +1, -2 * WATER_MASS + PROTON_MASS),
    AdductSpec("[M+Na]+", 1, +1, SODIUM_CATION_MASS),
    AdductSpec("[M+K]+", 1, +1, POTASSIUM_CATION_MASS),
    AdductSpec("[M-H]-", 1, -1, -PROTON_MASS),
    AdductSpec("[M-H2O-H]-", 1, -1, -WATER_MASS - PROTON_MASS),
    AdductSpec("[M+CH2O2-H]-", 1, -1, FORMIC_ACID_MASS - PROTON_MASS),
    AdductSpec("[M+Cl]-", 1, -1, CHLORIDE_ANION_MASS),
)
ADDUCTS = {spec.label: spec for spec in REQUIRED_ADDUCTS}


def _positive_finite(value: object, *, field_name: str) -> float:
    if isinstance(value, bool):
        raise AdductError(f"{field_name} must be a positive finite number.")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise AdductError(f"{field_name} must be a positive finite number.") from exc
    if not math.isfinite(numeric) or numeric <= 0:
        raise AdductError(f"{field_name} must be a positive finite number.")
    return numeric


def get_adduct(label: object) -> AdductSpec:
    """Return a protocol-supported ion form without attempting a generic parse."""

    if not isinstance(label, str):
        raise AdductError(f"Adduct label must be a string, got {type(label).__name__}.")
    spec = ADDUCTS.get(label.strip())
    if spec is None:
        supported = ", ".join(ADDUCTS)
        raise AdductError(f"Unsupported adduct {label!r}; supported forms: {supported}.")
    return spec


def precursor_mz_from_neutral_mass(neutral_mass: float, adduct: object) -> float:
    """Return precursor m/z under one explicitly listed ion convention."""

    return get_adduct(adduct).precursor_mz(neutral_mass)


def neutral_mass_from_precursor_mz(precursor_mz: float, adduct: object) -> float:
    """Return neutral monoisotopic mass under one explicitly listed ion convention."""

    return get_adduct(adduct).neutral_mass(precursor_mz)


def signed_ppm_error(observed: float, expected: float) -> float:
    """Return signed ``(observed - expected) / expected * 1e6`` error."""

    observed_mass = _positive_finite(observed, field_name="observed")
    expected_mass = _positive_finite(expected, field_name="expected")
    return (observed_mass - expected_mass) / expected_mass * 1_000_000.0
