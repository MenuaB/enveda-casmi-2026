"""Unit tests for the library-independent visible-fixture guard (EXP017 Step 0)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pandas as pd

from experiments.exp014 import fastpath as fp

FIXTURE_DIR = Path(
    "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/inputs/full/competition"
)
EXPECTED = {
    "source_test_sha256": "2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0",
    "source_sample_sha256": "34c45718efeb03b9d130c7f1ed5a1a72f92c8818479a49d5feef08b5a9f18e04",
    "content_sha256": "9a7502056c82d06356a7f39a8b3b02aeee279a6984a32313ed4c327bc2108e35",
    "molecule_ids_sha256": "3fb6612fa6af13dfbaba24fe05f705b86627ec3451a17130ef53a44d5328a04c",
}
CLEAN_ENV: dict[str, str] = {"PATH": "/usr/bin"}


def _canonical(directory: Path = FIXTURE_DIR) -> tuple[pd.DataFrame, list[str]]:
    source = pd.read_parquet(directory / "test.parquet")
    frame = source.sort_values(["molecule_id", "spectrum_id"], kind="mergesort").reset_index(drop=True)
    ids = list(pd.read_csv(directory / "sample_submission.csv").molecule_id)
    return frame, ids


def test_expected_constants_match_the_visible_fixture():
    frame, ids = _canonical()
    got = fp.observe(FIXTURE_DIR / "test.parquet", FIXTURE_DIR / "sample_submission.csv", frame, ids)
    assert got == EXPECTED


def test_serialised_byte_hash_depends_on_the_writer_but_the_fingerprint_does_not():
    """The EXP014 failure: re-serialised parquet bytes vary, decoded content does not."""
    frame, _ = _canonical()
    with tempfile.TemporaryDirectory() as directory:
        hashes = set()
        for name, options in {
            "a": {},
            "b": {"compression": "zstd"},
            "d": {"row_group_size": 97},
        }.items():
            path = Path(directory) / f"{name}.parquet"
            frame.to_parquet(path, index=False, **options)
            hashes.add(fp.file_sha256(path))
            reread = pd.read_parquet(path)
            assert fp.content_sha256(reread) == EXPECTED["content_sha256"]
        assert len(hashes) == 3, "writer options should change parquet bytes"


def test_content_hash_ignores_source_row_order_and_detects_any_change():
    frame, _ = _canonical()
    assert fp.content_sha256(frame.sample(frac=1.0, random_state=7)) == EXPECTED["content_sha256"]
    edited = frame.copy()
    edited.loc[0, "precursor_mz"] = edited.loc[0, "precursor_mz"] + 1e-6
    assert fp.content_sha256(edited) != EXPECTED["content_sha256"]
    peaks = frame.copy()
    values = list(peaks.loc[0, "ms2_mzs"])
    values[0] += 1e-6
    peaks.at[0, "ms2_mzs"] = values
    assert fp.content_sha256(peaks) != EXPECTED["content_sha256"]
    assert fp.content_sha256(frame.iloc[1:]) != EXPECTED["content_sha256"]


def _observed(**overrides: str) -> dict[str, str]:
    return {**EXPECTED, **overrides}


def test_guard_fixture_is_fast():
    decision = fp.decide_fast_commit(CLEAN_ENV, _observed(), EXPECTED)
    assert decision["fast"] and all(decision["checks"].values())


def test_guard_rerun_env_var_is_full_even_for_the_fixture():
    for value in ("1", "", "true"):
        decision = fp.decide_fast_commit({**CLEAN_ENV, fp.RERUN_ENV: value}, _observed(), EXPECTED)
        assert not decision["fast"] and decision["rerun_env_present"]


def test_guard_force_full_is_full():
    assert not fp.decide_fast_commit({**CLEAN_ENV, fp.FORCE_FULL_ENV: "1"}, _observed(), EXPECTED)["fast"]
    assert fp.decide_fast_commit({**CLEAN_ENV, fp.FORCE_FULL_ENV: "0"}, _observed(), EXPECTED)["fast"]


def test_guard_altered_fixture_is_full():
    altered = _observed(source_test_sha256="x", source_sample_sha256="y", content_sha256="z")
    assert not fp.decide_fast_commit(CLEAN_ENV, altered, EXPECTED)["fast"]
    assert not fp.decide_fast_commit(CLEAN_ENV, _observed(molecule_ids_sha256="renamed"), EXPECTED)["fast"]
    # Identity needs the IDs plus bytes-or-content; either alone is not enough.
    assert not fp.decide_fast_commit(
        CLEAN_ENV, _observed(molecule_ids_sha256="renamed", source_test_sha256="x"), EXPECTED
    )["fast"]


def test_guard_reencoded_identical_fixture_is_still_fast():
    """A different file encoding (raw bytes differ) with identical decoded rows matches."""
    decision = fp.decide_fast_commit(CLEAN_ENV, _observed(source_test_sha256="other-encoder"), EXPECTED)
    assert decision["fast"] and decision["checks"] == {
        "molecule_ids": True, "source_bytes": False, "content": True,
    }


def test_guard_checks_the_real_process_environment_shape():
    original = os.environ.get(fp.RERUN_ENV)
    try:
        os.environ.pop(fp.RERUN_ENV, None)
        assert fp.decide_fast_commit(os.environ, _observed(), EXPECTED)["fast"]
        os.environ[fp.RERUN_ENV] = "1"
        assert not fp.decide_fast_commit(os.environ, _observed(), EXPECTED)["fast"]
    finally:
        if original is None:
            os.environ.pop(fp.RERUN_ENV, None)
        else:
            os.environ[fp.RERUN_ENV] = original


def test_observation_failures_fail_closed_to_the_full_path():
    """Hidden data with unexpected cells must never crash the guard; it just goes full."""
    frame = pd.DataFrame({"molecule_id": ["a"], "spectrum_id": ["s"], "odd": [{"unsupported": 1}]})
    got = fp.observe(FIXTURE_DIR / "does-not-exist.parquet", FIXTURE_DIR / "sample_submission.csv", frame, ["a"])
    assert got["source_test_sha256"].startswith("error:")
    assert got["content_sha256"].startswith("error:")
    assert got["source_sample_sha256"] == EXPECTED["source_sample_sha256"]
    assert not fp.decide_fast_commit(CLEAN_ENV, got, EXPECTED)["fast"]
    missing_column = pd.DataFrame({"molecule_id": ["a"]})
    assert fp.observe(FIXTURE_DIR / "test.parquet", FIXTURE_DIR / "sample_submission.csv", missing_column, ["a"])[
        "content_sha256"].startswith("error:")
