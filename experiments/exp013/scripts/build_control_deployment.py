"""Build a packaging-only P-control twin from the validated EXP013 notebook."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp013"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
SOURCE_DEPLOY = PRIVATE / "deployment/exhaustive"
CONTROL_DEPLOY = PRIVATE / "deployment/control"

ALIAS_CELL = r'''
# Kaggle code submissions only accept an output named submission.csv. Preserve
# both frozen products, then expose P-control under that required filename.
import shutil as _exp013_control_shutil
_exp013_control_shutil.copyfile('submission.csv', 'submission_challenger.csv')
_exp013_control_shutil.copyfile('submission_parent_control.csv', 'submission.csv')
if sha256('submission.csv') != P_CONTROL_SHA256:
    raise RuntimeError('EXP013 P-control submission alias differs from frozen control')
if sha256('submission_challenger.csv') != _receipt['outputs']['E']['sha256']:
    raise RuntimeError('EXP013 challenger preservation failed during control aliasing')
_control_alias = {
    'status': 'ok',
    'scientific_notebook_sha256': '__SOURCE_SHA__',
    'submission_csv_arm': 'P-control',
    'submission_csv_sha256': sha256('submission.csv'),
    'challenger_preserved_sha256': sha256('submission_challenger.csv'),
    'parent_control_preserved_sha256': sha256('submission_parent_control.csv'),
}
json.dump(_control_alias, open('exp013_control_alias.json', 'w'), indent=2, sort_keys=True)
print('EXP013 control submission alias', _control_alias)
'''


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    source_manifest = json.loads((EXP / "manifests/deployment_build.json").read_text())
    source = Path(source_manifest["notebook"])
    source_sha = source_manifest["notebook_sha256"]
    if digest(source) != source_sha:
        raise RuntimeError("scientific deployment differs from its build manifest")
    notebook = json.loads(source.read_text())
    alias = ALIAS_CELL.replace("__SOURCE_SHA__", source_sha)
    ast.parse(alias)
    notebook["cells"].append(
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": alias,
        }
    )
    CONTROL_DEPLOY.mkdir(parents=True, exist_ok=True)
    notebook_path = CONTROL_DEPLOY / "exp013_parent_control.ipynb"
    notebook_path.write_text(json.dumps(notebook, indent=1) + "\n")

    metadata = json.loads((SOURCE_DEPLOY / "kernel-metadata.json").read_text())
    metadata.update(
        {
            "id": "menoobedrosian/exp013-contemporaneous-parent-control",
            "title": "EXP013 contemporaneous parent control",
            "code_file": notebook_path.name,
        }
    )
    metadata_path = CONTROL_DEPLOY / "kernel-metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
    result = {
        "scientific_notebook": str(source),
        "scientific_notebook_sha256": source_sha,
        "notebook": str(notebook_path),
        "notebook_sha256": digest(notebook_path),
        "metadata_sha256": digest(metadata_path),
        "change": "append-only output alias: frozen P-control becomes submission.csv",
    }
    (EXP / "manifests/deployment_control_build.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n"
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
