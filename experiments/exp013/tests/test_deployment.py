from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp013"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
PARENT = Path(
    "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/"
    "deployment/v29/exp012_v29_public_reproduction.ipynb"
)
NOTEBOOK = PRIVATE / "deployment/exhaustive/exp013_exhaustive_pubchem.ipynb"
CONTROL_NOTEBOOK = PRIVATE / "deployment/control/exp013_parent_control.ipynb"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code() -> str:
    notebook = json.loads(NOTEBOOK.read_text())
    return "\n".join(
        "".join(cell.get("source", []))
        if isinstance(cell.get("source", []), list)
        else cell.get("source", "")
        for cell in notebook["cells"]
        if cell["cell_type"] == "code"
    )


def test_exact_parent_and_built_notebook_manifest():
    assert sha(PARENT) == "1133d843ec5a598c69d07f4cdead7b79bb432ffd03e53acd200b72547ee0d145"
    manifest = json.loads((EXP / "manifests/deployment_build.json").read_text())
    assert manifest["parent_notebook_sha256"] == sha(PARENT)
    assert manifest["notebook_sha256"] == sha(NOTEBOOK)


def test_every_notebook_code_cell_compiles():
    notebook = json.loads(NOTEBOOK.read_text())
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] == "code":
            source = cell.get("source", "")
            source = "".join(source) if isinstance(source, list) else source
            ast.parse(source, filename=f"cell-{index}")


def test_frozen_science_and_exact_exhaustive_contract_are_present():
    source = code()
    for token in (
        "PC_N1 = 5000",
        "POP_LAM, POP_UNION = 0.25, 200",
        "LIB_TAU, REL_TH = 0.9, 600.0",
        "SLOTS_AGG, SLOTS_GENTLE = [2, 4, 6, 8, 10], [4, 8, 12, 16, 20]",
        "ALPHA, KRR = 0.6, 3.0",
        "E_row_cap': None",
        "submission_parent_control.csv",
        "score_exhaustive_window",
    ):
        assert token in source
    for forbidden in (
        "EXP013_TEST_FORCE_WEAK",
        "SMOKE_N",
        "KAGGLE_IS_COMPETITION_RERUN",
        "MIST",
    ):
        assert forbidden not in source


def test_packaged_runtime_is_gpu_private_and_keeps_parent_assets():
    metadata = json.loads(
        (PRIVATE / "deployment/exhaustive/kernel-metadata.json").read_text()
    )
    assert metadata["is_private"] is True
    assert metadata["enable_gpu"] is True
    assert metadata["enable_internet"] is False
    assert metadata["machine_shape"] == "NvidiaTeslaT4"
    assert len(metadata["dataset_sources"]) == 15
    assert "menoobedrosian/exp013-rdkit-2025-3-6-cp313" in metadata["dataset_sources"]
    assert metadata["competition_sources"] == [
        "enveda-CASMI26-molecule-id-mass-spectra"
    ]


def test_control_is_snapshotted_before_e_and_protected_afterward():
    source = code()
    snap = source.index("P_CONTROL_SHA256 = sha256")
    e_write = source.index('E_OUTPUT.to_csv("submission.csv"')
    invariant = source.index('sha256("submission_parent_control.csv") != P_CONTROL_SHA256')
    assert snap < e_write < invariant
    assert "if _lib_max >= LIB_TAU" in source
    assert "E_OUTPUT.at[_index, \"smiles\"] = _p_by_mid[str(_mid)]" in source


def test_parent_requests_precede_new_e_forward_requests():
    source = code()
    parent_ice = source.index("ICE_SCORES = ice_fuse.run_ice")
    p_snapshot = source.index("P_CONTROL_SHA256 = sha256")
    extra_ice = source.index("_extra_ice = ice_fuse.run_ice")
    assert parent_ice < p_snapshot < extra_ice


def test_python313_forward_dependency_keeps_pinned_rdkit_version():
    source = code()
    assert "EXP013_FORWARD_SITE_REPAIR = _prepare_exp013_forward_site()" in source
    assert "rdkit-2025.3.6-cp313-cp313-manylinux_2_28_x86_64.whl" in source
    assert "8bb52f5fc9f1a93817264dffc0ac8b20cea71091f9b8a253ebd288aeae26032f" in source
    assert "assert rdkit.__version__=='2025.03.6'" in source
    assert "'/kaggle/input/**/' + _name" in source
    assert "if sha256(_path) == _expected_sha" in source
    assert "_ice_pkg = os.path.dirname(find('casmi26-iceberg/**/ice_runner.py'))" in source
    assert "_exp013_glob.glob(os.path.join(ICE_PKG, 'wheels'" not in source
    assert "/kaggle/input/datasets/menoobedrosian" not in source


def test_interface_manifest_is_exact_16_plus_16_and_label_free():
    manifest = json.loads((EXP / "manifests/interface_inputs.json").read_text())
    assert len(manifest["regular"]) == 16
    assert len(manifest["stress"]) == 16
    assert not set(manifest["regular"]) & set(manifest["stress"])
    assert len(manifest["selected"]) == 32
    assert "label" not in json.dumps(manifest).lower()


def test_control_package_is_append_only_output_alias():
    manifest_path = EXP / "manifests/deployment_control_build.json"
    if not manifest_path.exists():
        return
    manifest = json.loads(manifest_path.read_text())
    assert manifest["scientific_notebook_sha256"] == sha(NOTEBOOK)
    assert manifest["notebook_sha256"] == sha(CONTROL_NOTEBOOK)
    scientific = json.loads(NOTEBOOK.read_text())
    control = json.loads(CONTROL_NOTEBOOK.read_text())
    assert control["metadata"] == scientific["metadata"]
    assert len(control["cells"]) == len(scientific["cells"]) + 1
    for index, cell in enumerate(scientific["cells"]):
        if index != 2:
            assert control["cells"][index] == cell
    setup = "".join(control["cells"][2]["source"])
    assert "mount_name = ('exp013-pinned-popularity-prior-v1'" in setup
    alias = "".join(control["cells"][-1]["source"])
    assert "copyfile('submission_parent_control.csv', 'submission.csv')" in alias
    assert "submission_csv_arm': 'P-control'" in alias
    metadata = json.loads((PRIVATE / "deployment/control/kernel-metadata.json").read_text())
    assert "menoobedrosian/exp013-pinned-popularity-prior-v1" in metadata["dataset_sources"]
    assert "dmitriigluzdov/casmi26-pubchem-popularity-prior" not in metadata["dataset_sources"]
