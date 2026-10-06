"""Pure EXP014 candidate classification, masking, and validation helpers."""

from __future__ import annotations

from collections import Counter
from typing import Callable, Iterable


PLACEHOLDERS = (
    "C", "CC", "CCC", "CCCC", "CCCCC", "CCCCCC", "CCCCCCC", "CCCCCCCC",
    "CCCCCCCCC", "CCCCCCCCCC", "O", "N", "CO", "CN", "CCO", "CCN", "OCCO",
    "CC(C)C", "CC(C)O", "C=C", "C#C", "CC=O", "OC=O", "NC=O",
)
PLACEHOLDER = PLACEHOLDERS[0]
CLASSES = ("TRAIN", "GEN", "PUBCHEM", "OTHER")
PROBES = ("A-TRAIN", "B-PUBCHEM", "C-GEN", "D-TOP1", "E-LIBGATE")


def candidate_class(
    key: str,
    train_keys: set[str],
    generated_keys: set[str],
    pubchem_keys: set[str],
    pool_keys: set[str],
) -> str:
    """Apply the preregistered disjoint class precedence."""
    if key in train_keys:
        return "TRAIN"
    if key in generated_keys and key not in pool_keys:
        return "GEN"
    if key in pubchem_keys and key not in pool_keys:
        return "PUBCHEM"
    return "OTHER"


def masked_positions(
    values: list[str],
    keep: Iterable[bool],
    score_key: Callable[[str], str | None] = lambda value: value,
) -> list[str]:
    """Preserve kept ranks, replace masked positions, and trim trailing masks."""
    flags = list(keep)
    if len(flags) != len(values):
        raise ValueError("mask and candidate lengths differ")
    reserved = {score_key(value) for value in values}
    placeholder_values = [value for value in PLACEHOLDERS if score_key(value) not in reserved]
    last = max((i for i, flag in enumerate(flags) if flag), default=-1)
    if last < 0:
        if not placeholder_values:
            raise ValueError("no noncolliding placeholder is available")
        return placeholder_values[:1]
    needed = sum(not flag for flag in flags[: last + 1])
    if needed > len(placeholder_values):
        raise ValueError(f"need {needed} distinct placeholders, have {len(placeholder_values)}")
    result, next_placeholder = [], 0
    for i, value in enumerate(values[: last + 1]):
        if flags[i]:
            result.append(value)
        else:
            result.append(placeholder_values[next_placeholder])
            next_placeholder += 1
    return result


def make_probe_lists(
    values: list[str], classes: list[str], lib_max: float,
    score_key: Callable[[str], str | None] = lambda value: value,
) -> dict[str, list[str]]:
    if not values or len(values) != len(classes):
        raise ValueError("candidate values/classes must be nonempty and aligned")
    if any(value not in CLASSES for value in classes):
        raise ValueError("unknown candidate class")
    return {
        "A-TRAIN": masked_positions(values, (value == "TRAIN" for value in classes), score_key),
        "B-PUBCHEM": masked_positions(values, (value == "PUBCHEM" for value in classes), score_key),
        "C-GEN": masked_positions(values, (value == "GEN" for value in classes), score_key),
        "D-TOP1": values[:1],
        "E-LIBGATE": values if float(lib_max) >= 0.9 else [PLACEHOLDER],
    }


def complement_list(
    values: list[str], keep: Iterable[bool],
    score_key: Callable[[str], str | None] = lambda value: value,
) -> list[str]:
    flags = list(keep)
    return masked_positions(values, (not flag for flag in flags), score_key)


def validate_probe_values(
    values: list[str], score_key: Callable[[str], str | None]
) -> dict[str, int]:
    if not 1 <= len(values) <= 25:
        raise ValueError(f"invalid guess count: {len(values)}")
    all_keys: list[str] = []
    real_keys: list[str] = []
    placeholders = 0
    for value in values:
        key = score_key(value)
        if key is None:
            raise ValueError(f"invalid SMILES: {value!r}")
        all_keys.append(key)
        if value in PLACEHOLDERS:
            placeholders += 1
        else:
            real_keys.append(key)
    if len(all_keys) != len(set(all_keys)):
        raise ValueError("duplicate identity in probe row")
    if len(real_keys) != len(set(real_keys)):
        raise ValueError("duplicate real identity in probe row")
    return {"guesses": len(values), "real": len(real_keys), "placeholders": placeholders}


def class_counts(classes_by_row: Iterable[list[str]]) -> dict[str, int]:
    counts = Counter(value for row in classes_by_row for value in row)
    if set(counts) - set(CLASSES):
        raise ValueError("unknown class in class count")
    return {name: int(counts.get(name, 0)) for name in CLASSES}


def should_fast_commit(
    rerun_env_present: bool,
    canonical_test_sha256: str,
    molecule_ids_sha256: str,
    expected_test_sha256: str,
    expected_ids_sha256: str,
) -> bool:
    return (
        not rerun_env_present
        and canonical_test_sha256 == expected_test_sha256
        and molecule_ids_sha256 == expected_ids_sha256
    )
