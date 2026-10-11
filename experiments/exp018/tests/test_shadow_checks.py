"""Unit tests for the SHADOW leakage checker, including the deliberate-overlap case (the checker must fail when it should)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shadow_checks as C  # noqa: E402


def test_clean_sets_pass():
    r = C.check_overlaps({"A", "B"}, {"train": {"C", "D"}, "msg": {"E"}})
    assert r["passed"] and r["overlaps"] == {"train": 0, "msg": 0}


def test_deliberate_overlap_fails():
    r = C.check_overlaps({"A", "B"}, {"train": {"B", "D"}, "msg": {"E"}})
    assert not r["passed"] and r["overlaps"]["train"] == 1 and r["examples"]["train"] == ["B"]


def _frames(n=3):
    test = pd.DataFrame({
        "molecule_id": [f"m_{i}" for i in range(n)], "spectrum_id": [f"s_{i}" for i in range(n)],
        "ms2_mzs": [[100.0, 200.0]] * n, "ms2_normalized_intensities": [[1.0, 0.5]] * n})
    vis = test.assign(molecule_id=[f"v_{i}" for i in range(n)], spectrum_id=[f"vs_{i}" for i in range(n)])
    return test, pd.DataFrame({"molecule_id": test.molecule_id, "smiles": "CCO"}), vis, pd.DataFrame({"molecule_id": vis.molecule_id, "smiles": "CCO"})


def test_format_ok_and_label_column_caught():
    test, sample, vis, vsample = _frames()
    assert C.check_format(test, sample, vis, vsample)["passed"]
    leaky = test.assign(smiles="CCO")
    leaky_vis = vis
    r = C.check_format(leaky, sample, leaky_vis, vsample)
    assert not r["passed"] and any("label columns" in p for p in r["problems"])


def test_id_collision_caught():
    test, sample, vis, vsample = _frames()
    vis = vis.assign(molecule_id=test.molecule_id.values)
    r = C.check_format(test, sample, vis, vsample)
    assert not r["passed"] and any("molecule_id collides" in p for p in r["problems"])


def test_halves_share_scaffold_caught():
    ok = pd.DataFrame({"half": ["S1", "S2"], "scaffold": ["a", "b"]})
    bad = pd.DataFrame({"half": ["S1", "S2"], "scaffold": ["a", "a"]})
    assert C.check_halves(ok)["passed"] and not C.check_halves(bad)["passed"]
