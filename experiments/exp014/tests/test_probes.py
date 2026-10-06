from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import pandas as pd

from experiments.exp014.exp014_probe import (
    CLASSES,
    PLACEHOLDER,
    PLACEHOLDERS,
    candidate_class,
    complement_list,
    make_probe_lists,
    masked_positions,
    should_fast_commit,
    validate_probe_values,
)


SCORER = Path(
    "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/"
    "official_scorer/casmi-mean-reciprocal-rank.ipynb"
)
SCORER_SHA = "3ae26d3b9664679ac4c93d356b353a90499ceb0af8162923cb5c9cee75318a25"


def official_scorer():
    assert hashlib.sha256(SCORER.read_bytes()).hexdigest() == SCORER_SHA
    notebook = json.loads(SCORER.read_text())
    source = "\n".join("".join(cell.get("source", [])) for cell in notebook["cells"] if cell["cell_type"] == "code")
    namespace = {"__name__": "exp014_official_scorer"}
    exec(compile(source, str(SCORER), "exec"), namespace)
    namespace["install_dependencies"]()
    return namespace["score"]


def frame(rows: list[list[str]]) -> pd.DataFrame:
    return pd.DataFrame({"molecule_id": [f"m{i}" for i in range(len(rows))], "smiles": [";".join(row) for row in rows]})


def test_candidate_classes_are_disjoint_and_exhaustive():
    train, generated, pubchem, pool = {"T"}, {"G", "BOTH"}, {"P", "BOTH"}, {"O", "BOTH"}
    got = [candidate_class(key, train, generated, pubchem, pool) for key in ("T", "G", "P", "O", "X", "BOTH")]
    assert got == ["TRAIN", "GEN", "PUBCHEM", "OTHER", "OTHER", "OTHER"]
    assert set(got).issubset(CLASSES)


def test_mask_positions_preserve_rank_and_trim():
    assert masked_positions(["c1ccccc1", "CCc1ccccc1", "COc1ccccc1"], [False, True, False]) == [PLACEHOLDER, "CCc1ccccc1"]
    assert masked_positions(["c1ccccc1"], [False]) == [PLACEHOLDER]


def test_official_scorer_partition_top1_gate_and_xenon():
    score = official_scorer()
    base = [
        ["c1ccccc1", "CCc1ccccc1", "COc1ccccc1", "CCOc1ccccc1"],
        ["CCN(CC)CC", "CCOC(=O)C", "CC(=O)Nc1ccccc1"],
        ["O=C(O)c1ccccc1", "NCCc1ccccc1", "Clc1ccccc1"],
        ["Brc1ccccc1", "Fc1ccccc1", "Ic1ccccc1"],
        ["C1CCC(CC1)O", "CCS(=O)(=O)C"],
        ["C1CCCCC1", "CCP(=O)(C)C"],
    ]
    classes = [
        ["OTHER", "TRAIN", "PUBCHEM", "GEN"],
        ["PUBCHEM", "OTHER", "TRAIN"],
        ["GEN", "OTHER", "PUBCHEM"],
        ["OTHER", "OTHER", "OTHER"],
        ["TRAIN", "OTHER"],
        ["PUBCHEM", "GEN"],
    ]
    answers = ["CCc1ccccc1", "CCN(CC)CC", "Clc1ccccc1", "N#N", "C1CCC(CC1)O", "CCP(=O)(C)C"]
    solution = pd.DataFrame({"molecule_id": [f"m{i}" for i in range(len(base))], "smiles": answers})
    probes = {name: [] for name in ("A-TRAIN", "B-PUBCHEM", "C-GEN", "D-TOP1", "E-LIBGATE")}
    other, weak = [], []
    for i, (values, labels) in enumerate(zip(base, classes)):
        made = make_probe_lists(values, labels, 0.95 if i % 2 == 0 else 0.4)
        for name in probes:
            probes[name].append(made[name])
        other.append(masked_positions(values, (label == "OTHER" for label in labels)))
        weak.append(complement_list(values, [i % 2 == 0] * len(values)))
    full = score(solution, frame(base), "molecule_id")
    values = {name: score(solution, frame(rows), "molecule_id") for name, rows in probes.items()}
    other_score = score(solution, frame(other), "molecule_id")
    weak_score = score(solution, frame(weak), "molecule_id")
    assert math.isclose(
        values["A-TRAIN"] + values["B-PUBCHEM"] + values["C-GEN"] + other_score,
        full,
        rel_tol=0.0,
        abs_tol=1e-15,
    )
    assert values["D-TOP1"] == sum(a == row[0] for a, row in zip(answers, base)) / len(base)
    assert math.isclose(values["E-LIBGATE"] + weak_score, full, rel_tol=0.0, abs_tol=1e-15)
    for i in range(len(base)):
        one_solution = solution.iloc[[i]].reset_index(drop=True)
        one_base = frame([base[i]])
        one_base["molecule_id"] = one_solution.molecule_id
        class_total = 0.0
        for rows in (probes["A-TRAIN"], probes["B-PUBCHEM"], probes["C-GEN"], other):
            one = frame([rows[i]])
            one["molecule_id"] = one_solution.molecule_id
            class_total += score(one_solution, one, "molecule_id")
        assert class_total == score(one_solution, one_base, "molecule_id")
    fillers = frame([[PLACEHOLDERS[i]] for i in range(len(base))])
    assert score(solution, fillers, "molecule_id") == 0.0


def test_xenon_is_valid_but_duplicate_real_identities_are_not():
    from rdkit import Chem
    from rdkit.Chem.MolStandardize import rdMolStandardize

    taut = rdMolStandardize.TautomerEnumerator()

    def key(value: str):
        mol = Chem.MolFromSmiles(value)
        return Chem.MolToInchiKey(taut.Canonicalize(mol))[:14] if mol is not None else None

    filler_keys = [key(value) for value in PLACEHOLDERS]
    assert len(filler_keys) == len(set(filler_keys)) == 24
    assert validate_probe_values(["C", "CC", "CCO"], key)["placeholders"] == 3
    try:
        validate_probe_values(["CCO", "OCC"], key)
    except ValueError as error:
        assert "duplicate identity" in str(error)
    else:
        raise AssertionError("duplicate real identities were accepted")


def test_fast_path_guard_requires_exact_fixture_and_no_force_override():
    expected_test, expected_ids = "test", "ids"
    assert should_fast_commit(False, "test", "ids", expected_test, expected_ids)
    assert not should_fast_commit(True, "test", "ids", expected_test, expected_ids)
    assert not should_fast_commit(False, "altered", "ids", expected_test, expected_ids)
    assert not should_fast_commit(False, "test", "renamed", expected_test, expected_ids)
