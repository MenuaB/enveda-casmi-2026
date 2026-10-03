from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp012"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")
SOURCE = PRIVATE / "sources/wangpenghua/casmi26-v29-fusion-pop-glmh.ipynb"
DEPLOYED = PRIVATE / "deployment/v29/exp012_v29_public_reproduction.ipynb"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def notebook_code(path: Path) -> str:
    notebook = json.loads(path.read_text())
    return "\n".join(
        "".join(cell.get("source", "")) if isinstance(cell.get("source", ""), list) else cell.get("source", "")
        for cell in notebook["cells"] if cell["cell_type"] == "code"
    )


def test_pinned_source_and_built_notebook_match_manifests() -> None:
    selection = json.loads((EXP / "manifests/source_selection.json").read_text())
    build = json.loads((EXP / "manifests/deployment_build.json").read_text())
    assert digest(SOURCE) == selection["sources"]["primary"]["source_sha256"]
    assert digest(DEPLOYED) == build["notebook_sha256"]


def test_smoke_fingerprint_and_truncation_are_absent() -> None:
    code = notebook_code(DEPLOYED)
    for forbidden in ("SMOKE_N", "KAGGLE_IS_COMPETITION_RERUN", "654e030e4173780e945252b4a5adf70b"):
        assert forbidden not in code
    assert "EXP012 full-input mode" in code
    assert "VALIDATION_MODE = False" in code
    notebook_text = DEPLOYED.read_text()
    assert "runs only 12 molecules" not in notebook_text
    assert "runs a 12-molecule smoke test" not in notebook_text


def test_scientific_contract_is_present_verbatim() -> None:
    code = notebook_code(DEPLOYED)
    contract = json.loads((EXP / "manifests/semantic_contract.json").read_text())
    assert contract["scientific_change"] is False
    assert all(snippet in code for snippet in contract["required_source_snippets"].values())
    assert "s.get('adduct') == '[M+H]+'" in code


def test_paths_are_declared_and_worker_cap_is_eight() -> None:
    code = notebook_code(DEPLOYED)
    assert "DATASET_ROOTS" in code
    assert "_EXPECTED_ASSETS" in code
    assert "EXP012 verified mounted assets" in code
    assert "expected exactly one mounted" in code
    assert "workers=min(8, os.cpu_count() or 1)" in code
    assert "glob.glob('/kaggle/input/**/rdkit-*.whl'" not in code
    assert "sort_values(['molecule_id', 'spectrum_id'], kind='mergesort')" in code
    assert "os.symlink(str(_source_comp / 'train.parquet')" in code


def test_receipt_requires_complete_frozen_asset_payload() -> None:
    code = notebook_code(DEPLOYED)
    runtime = json.loads((EXP / "manifests/asset_runtime.json").read_text())
    assert len(runtime["files"]) == 216
    assert sum(int(item["bytes"]) for item in runtime["files"]) == 15_370_477_622
    assert "'assets': {'files': len(EXP012_ASSET_FILES)" in code


def _health_function():
    code = notebook_code(DEPLOYED)
    tree = ast.parse(code)
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_require_forward_health")
    module = ast.Module(body=[function], type_ignores=[])
    namespace = {"os": os, "json": json, "EXP012_STAGE_RECEIPTS": {}}
    exec(compile(ast.fix_missing_locations(module), "<health-gate>", "exec"), namespace)
    return namespace["_require_forward_health"]


def test_exit_zero_all_null_simulator_is_rejected(tmp_path: Path) -> None:
    meta = tmp_path / "stage.json.meta.json"
    meta.write_text(json.dumps({"status": "ok", "errors": [], "n_mols_covered": 1, "n_mols_scored": 1}))
    health = _health_function()
    with pytest.raises(RuntimeError, match="all-null"):
        health("simulator", str(meta), {"m1": {"CCO": None}}, [{"cands": ["CCO"]}])


def test_completion_metadata_shortfall_is_rejected(tmp_path: Path) -> None:
    meta = tmp_path / "stage.json.meta.json"
    meta.write_text(json.dumps({"status": "ok", "errors": [], "n_jobs": 2, "n_done": 1,
                                "n_mols_covered": 1, "n_mols_scored": 1}))
    health = _health_function()
    with pytest.raises(RuntimeError, match="incomplete work"):
        health("simulator", str(meta), {"m1": {"CCO": 0.5}}, [{"cands": ["CCO"]}])


def test_final_validator_checks_raw_and_normalized_duplicates() -> None:
    code = notebook_code(DEPLOYED)
    assert "len(set(_smiles)) != len(_smiles)" in code
    assert "len(set(_keys)) != len(_keys)" in code
    assert "MolFromSmiles" in code
    assert "list(_final.molecule_id) != _expected" in code
