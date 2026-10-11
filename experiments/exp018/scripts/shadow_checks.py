"""EXP018 A1: leakage and format checks for SHADOW v1.

`check_overlaps` is pure (sets in, verdicts out) so a deliberate-overlap test can prove it fails when it should.
`run` loads the real SHADOW directory and the real identity sets and returns a JSON-able report.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

LABEL_COLUMNS = {"truth_key", "truth_smiles", "key", "smiles", "formula", "mass"}


def check_overlaps(truth_keys: set, forbidden: dict) -> dict:
    """For each named forbidden set, the SHADOW truth keys that appear in it. Passing means every overlap is empty."""
    found = {name: sorted(truth_keys & keys) for name, keys in forbidden.items()}
    return {"passed": all(not v for v in found.values()),
            "overlaps": {name: len(v) for name, v in found.items()},
            "examples": {name: v[:3] for name, v in found.items() if v}}


def check_format(test: pd.DataFrame, sample: pd.DataFrame, visible: pd.DataFrame, visible_sample: pd.DataFrame) -> dict:
    problems = []
    if list(test.columns) != list(visible.columns):
        problems.append(f"columns differ: {list(test.columns)}")
    for c in visible.columns:
        if c in test.columns and str(test[c].dtype) != str(visible[c].dtype):
            problems.append(f"dtype of {c}: {test[c].dtype} vs {visible[c].dtype}")
    if list(sample.columns) != list(visible_sample.columns):
        problems.append("sample_submission columns differ")
    if sample.molecule_id.tolist() != list(dict.fromkeys(test.molecule_id)):
        problems.append("sample_submission order/ids differ from first-appearance order of test molecule_id")
    if set(test.molecule_id) & set(visible.molecule_id):
        problems.append("molecule_id collides with the visible test")
    if set(test.spectrum_id) & set(visible.spectrum_id):
        problems.append("spectrum_id collides with the visible test")
    if test.spectrum_id.duplicated().any():
        problems.append("duplicate spectrum_id")
    lens_ok = (test.ms2_mzs.map(len) == test.ms2_normalized_intensities.map(len)).all()
    if not lens_ok:
        problems.append("ms2_mzs / intensities length mismatch")
    if not np.allclose(test.ms2_normalized_intensities.map(max), 1.0):
        problems.append("intensities not max-normalised")
    if LABEL_COLUMNS & set(test.columns):
        problems.append(f"label columns present in test.parquet: {LABEL_COLUMNS & set(test.columns)}")
    return {"passed": not problems, "problems": problems}


def check_halves(strata: pd.DataFrame) -> dict:
    """S1/S2 must be a partition and share no scaffold group."""
    problems = []
    if set(strata.half) != {"S1", "S2"}:
        problems.append(f"halves are {set(strata.half)}")
    by_half = {h: set(strata[strata.half == h].scaffold.dropna()) - {""} for h in ("S1", "S2")}
    shared = by_half["S1"] & by_half["S2"]
    if shared:
        problems.append(f"{len(shared)} scaffolds appear in both halves")
    return {"passed": not problems, "problems": problems, "sizes": strata.half.value_counts().to_dict()}


def run(shadow_dir: Path, forbidden: dict, mirror_keys: set, visible_dir: Path) -> dict:
    test = pd.read_parquet(shadow_dir / "test.parquet")
    sample = pd.read_csv(shadow_dir / "sample_submission.csv")
    labels = pd.read_parquet(shadow_dir / "labels.parquet")
    strata = pd.read_parquet(shadow_dir / "strata.parquet")
    visible = pd.read_parquet(visible_dir / "test.parquet")
    visible_sample = pd.read_csv(visible_dir / "sample_submission.csv")
    truth = set(labels.truth_key)
    report = {
        "format": check_format(test, sample, visible, visible_sample),
        "identity_overlap": check_overlaps(truth, forbidden),
        "halves": check_halves(strata),
        "molecules": int(len(labels)),
        "labels_keys_unique": bool(labels.truth_key.is_unique),
        "every_molecule_has_spectra": bool(set(labels.molecule_id) == set(test.molecule_id)),
        "mirror_seen": int(strata.mirror_seen.sum()),
        "mirror_clean": int((~strata.mirror_seen).sum()),
        "mirror_flag_matches_subset": bool(
            (labels.set_index("molecule_id").truth_key.isin(mirror_keys)
             == strata.set_index("molecule_id").mirror_seen.reindex(labels.molecule_id)).all()),
    }
    report["passed"] = bool(report["format"]["passed"] and report["identity_overlap"]["passed"] and report["halves"]["passed"]
                            and report["labels_keys_unique"] and report["every_molecule_has_spectra"]
                            and report["mirror_flag_matches_subset"])
    return report


if __name__ == "__main__":
    import sys
    sys.exit("run via run_leakage_checks.py")
