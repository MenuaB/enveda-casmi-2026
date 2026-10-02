from __future__ import annotations

import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_011")


def test_packaged_shared_modules_are_byte_identical_when_built():
    notebook = PRIVATE / "notebooks/m/exp011_m.ipynb"
    if not notebook.exists():
        return
    value = json.loads(notebook.read_text())
    cells = {"".join(cell.get("source", [])).split("\n", 1)[0]: "".join(cell.get("source", [])).split("\n", 1)[1]
             for cell in value["cells"] if cell.get("cell_type") == "code" and "".join(cell.get("source", [])).startswith("%%writefile ")}
    assert cells["%%writefile exp011_scoring.py"] == (EXP / "casmi_exp011/scoring.py").read_text()
    assert cells["%%writefile exp011_mist_runtime.py"] == (EXP / "casmi_exp011/mist_runtime.py").read_text()


def test_packaged_notebook_is_dynamic_offline_private_and_uses_frozen_limits():
    notebook = PRIVATE / "notebooks/m/exp011_m.ipynb"
    metadata = PRIVATE / "notebooks/m/kernel-metadata.json"
    if not notebook.exists():
        return
    text = notebook.read_text()
    values = json.loads(metadata.read_text())
    assert values["is_private"] is True and values["enable_internet"] is False
    assert "candidate_prefix=256, max_formula_groups=16, max_views=4" in text
    assert "mist-16b44380*/src/mist/models/__init__.py" in text
    assert "mist_archives" not in text
    assert "reciprocal" not in text or "exp011_scoring.py" in text
    assert "test.parquet" in text and "sample_submission.csv" in text and "molecule_id" in text
    assert "answer_formula" not in text and "target_smiles" not in text
