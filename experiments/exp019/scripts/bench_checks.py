"""EXP019 A1: leakage, stratum-consistency and format checks for BENCH v1.

`check_overlaps` is pure (sets in, verdicts out) so a deliberate-overlap test can prove it fails when it should. `run_bench_leakage.py` runs the
real checks against the real identity sets and writes the report. Exits non-zero when any check fails.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "exp018/scripts"))
import shadow_checks as S18  # noqa: E402

STRATA = ("LIB", "POOL", "PUBCHEM", "ABSENT")
check_overlaps = S18.check_overlaps
check_format = S18.check_format


def check_halves(strata: pd.DataFrame) -> dict:
    """T / C must partition the molecules and share no generic-scaffold group."""
    problems = []
    if set(strata.half) != {"T", "C"}:
        problems.append(f"halves are {set(strata.half)}")
    by_half = {h: set(strata[strata.half == h].scaffold.dropna()) - {""} for h in ("T", "C")}
    shared = by_half["T"] & by_half["C"]
    if shared:
        problems.append(f"{len(shared)} scaffolds appear in both halves")
    return {"passed": not problems, "problems": problems, "sizes": strata.half.value_counts().to_dict(),
            "by_stratum": {s: strata[strata.stratum == s].half.value_counts().to_dict() for s in STRATA}}


def check_strata(labels: pd.DataFrame, strata: pd.DataFrame, sets: dict) -> dict:
    """Recompute every molecule's stratum membership from the identity sets and compare with the recorded stratum."""
    m = labels[["molecule_id", "truth_key"]].merge(strata.drop(columns=["truth_key"], errors="ignore"), on="molecule_id", validate="one_to_one")
    key = m.truth_key
    problems = []
    lib = m.stratum == "LIB"
    if not key[lib].isin(sets["train_official"]).all():
        problems.append("LIB molecule whose truth is not in train")
    for name in ("POOL", "PUBCHEM", "ABSENT"):
        s = m.stratum == name
        for forbidden in ("train_official", "train_shipped", "train_pool"):
            n = int(key[s].isin(sets[forbidden]).sum())
            if n:
                problems.append(f"{name}: {n} truths in {forbidden}")
    pool = m.stratum == "POOL"
    if not (m.in_pipeline_pool[pool]).all():
        problems.append("POOL molecule outside the pipeline pool")
    for name in ("PUBCHEM", "ABSENT"):
        s = m.stratum == name
        if m.in_pipeline_pool[s].any() or m.np_db_member[s].any():
            problems.append(f"{name}: truth in the pipeline pool or an NP database")
    if not m.in_pubchem[m.stratum == "PUBCHEM"].all():
        problems.append("PUBCHEM molecule not in PubChem")
    if m.in_pubchem[m.stratum == "ABSENT"].any():
        problems.append("ABSENT molecule found in PubChem")
    return {"passed": not problems, "problems": problems, "counts": m.stratum.value_counts().to_dict()}
