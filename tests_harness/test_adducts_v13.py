"""Harness v1.3 (EXP019): the host's ten adducts, matched numerically."""
import numpy as np
import pandas as pd

from casmi_harness.adducts import HOST_TEN, LEGACY_TEST_LIKE_V12, TEST_LIKE, host_name
from casmi_harness.spectra_flags import spectrum_flags


def test_ten_adducts_and_water_losses():
    assert TEST_LIKE == HOST_TEN and len(HOST_TEN) == 10 == len(set(HOST_TEN))
    assert "[M-2H2O+H]+" in TEST_LIKE and "[M-H2O-H]-" in TEST_LIKE
    assert "[M]+" not in TEST_LIKE and "[M+C2H4O2-H]-" not in TEST_LIKE
    assert "[M]+" in LEGACY_TEST_LIKE_V12  # the v1.2 guess is kept only for b2's feature layout


def test_numeric_matching_accepts_other_spellings():
    for h in HOST_TEN:
        assert host_name(h) == h
    assert host_name("[M-H4O2+H]+") == "[M-2H2O+H]+"      # Zenodo spelling of two water losses
    assert host_name("[M+FA-H]-") == "[M+CH2O2-H]-"        # abbreviations are normalised first
    assert host_name("[M]+") is None and host_name("[M+2H]2+") is None and host_name("[2M+H]+") is None
    assert host_name("M+H") is None and host_name(None) is None


def test_flags_waive_old_isf_for_the_two_water_loss_adducts():
    meta = pd.DataFrame({
        "adduct": ["[M-H4O2+H]+", "[M-H2O-H]-", "[M]+", "[M+H]+"],
        "adduct_alt": ["", "", "", ""], "flag_adduct_bad": [False] * 4, "flag_dup_conflict": [False] * 4,
        "flag_isf": [True, True, False, False], "official_key": ["A" * 14] * 4, "precursor_mz": [300.0] * 4})
    fl = spectrum_flags(meta, np.array([10, 10, 10, 10]))
    assert fl["query_ok"].tolist() == [True, True, False, True]
    assert list(fl["host_adduct"]) == ["[M-2H2O+H]+", "[M-H2O-H]-", None, "[M+H]+"]
