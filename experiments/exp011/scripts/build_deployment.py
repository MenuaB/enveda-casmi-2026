"""Build the one frozen private EXP011 M notebook and offline runtime asset."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp011"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_011")
PARENT = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/notebooks/g/exp009_g.ipynb")
SOURCE = PRIVATE / "deps/mist"
CHECKPOINT = PRIVATE / "models/mist_msg/mist_fp.ckpt"
PARENT_SHA = "c2706d05988cf063c47ecc1bef977ca58e8ec3a96a305cb6220e70d41d6484aa"
MODEL_SHA = "59562ea6b41fdef0202a69b4a30dedcbc6a4ae5bb13d91ccd229c0407a832e35"
SOURCE_COMMIT = "16b44380097c658f36a4e6043a63988f47abf9ce"
DATASET = "menoobedrosian/exp011-mist-msg-runtime"
KERNEL = "menoobedrosian/exp011-m-frozen-mist-isomer-ranking"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            value.update(block)
    return value.hexdigest()


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"expected one notebook insertion point, found {text.count(old)}: {old[:100]!r}")
    return text.replace(old, new)


def source_cell(path: Path, target: str) -> dict[str, object]:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": (f"%%writefile {target}\n" + path.read_text()).splitlines(keepends=True)}


def build_asset() -> dict[str, object]:
    if digest(CHECKPOINT) != MODEL_SHA:
        raise RuntimeError("MIST checkpoint hash mismatch")
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=SOURCE, text=True).strip() != SOURCE_COMMIT:
        raise RuntimeError("MIST source revision mismatch")
    folder = PRIVATE / "deployment_assets/mist_runtime"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / CHECKPOINT.name
    if target.exists() and digest(target) != MODEL_SHA:
        raise RuntimeError("stale packaged checkpoint has wrong hash")
    if not target.exists():
        try:
            os.link(CHECKPOINT, target)
        except OSError:
            shutil.copy2(CHECKPOINT, target)
    archive = folder / f"mist-{SOURCE_COMMIT[:8]}.tar.gz"
    if not archive.exists():
        with archive.open("wb") as output:
            subprocess.run(
                ["git", "archive", "--format=tar.gz", f"--prefix=mist-{SOURCE_COMMIT[:8]}/", SOURCE_COMMIT],
                cwd=SOURCE,
                check=True,
                stdout=output,
            )
    attribution = folder / "ATTRIBUTION.md"
    attribution.write_text(
        "# EXP011 frozen MIST runtime\n\n"
        "- `mist_fp.ckpt`: MassSpecGym MIST release, Zenodo record 11580401, CC-BY-4.0.\n"
        f"- `mist-{SOURCE_COMMIT[:8]}.tar.gz`: Janne98/mist revision `{SOURCE_COMMIT}`, MIT license retained in archive.\n"
        "- This private package is used for offline competition inference only.\n"
    )
    metadata = {"title": "EXP011 frozen MSG MIST runtime", "id": DATASET, "licenses": [{"name": "other"}]}
    (folder / "dataset-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return {"folder": str(folder), "checkpoint_sha256": digest(target), "source_archive": archive.name,
            "source_archive_sha256": digest(archive), "attribution_sha256": digest(attribution), "dataset": DATASET}


def main() -> None:
    asset = build_asset()
    if digest(PARENT) != PARENT_SHA:
        raise RuntimeError("frozen G parent notebook hash mismatch")
    notebook = json.loads(PARENT.read_text())
    notebook["cells"][0]["source"] = [
        "# EXP011 M\n",
        "Exact EXP009 G .357 champion plus frozen MassSpecGym MIST evidence within candidate-derived same-formula positions.\n",
        "MIST checkpoint: Zenodo 11580401 (CC-BY-4.0); source: Janne98/mist at 16b44380 (MIT).\n",
    ]
    engine_index = next(index for index, cell in enumerate(notebook["cells"])
                        if "exp009_scores, glacier_diagnostics = exp009_glacier.rerank(" in "".join(cell.get("source", [])))
    notebook["cells"][engine_index:engine_index] = [
        source_cell(EXP / "casmi_exp011/scoring.py", "exp011_scoring.py"),
        source_cell(EXP / "casmi_exp011/mist_runtime.py", "exp011_mist_runtime.py"),
    ]
    engine_index += 2
    engine = "".join(notebook["cells"][engine_index]["source"])
    insertion = """    import exp011_mist_runtime as exp011_mist
    # Kaggle expands uploaded tarballs inside the mounted private dataset.
    # Locate the pinned source by its package marker instead of assuming the
    # original archive remains present at runtime.
    mist_markers = glob.glob('/kaggle/input/**/mist-16b44380*/src/mist/models/__init__.py', recursive=True)
    assert len(mist_markers) == 1, mist_markers
    mist_source = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(mist_markers[0]))))
    exp011_scores, exp011_diagnostics, exp011_details = exp011_mist.rerank(
        recs, exp009_scores, POOL, find('mist_fp.ckpt'), '/kaggle/working/exp011_subformula_cache',
        source_root=mist_source, device='cuda:0', batch_size=32,
        candidate_prefix=256, max_formula_groups=16, max_views=4)
"""
    engine = replace_once(engine, "    assert set(fixed) == set(adaptive) == set(s_pv) == set(s_ours)\n",
                          insertion + "    assert set(exp011_scores) == set(exp009_scores) == set(fixed) == set(adaptive) == set(s_pv) == set(s_ours)\n")
    engine = replace_once(engine, "    subs = make_submissions(mols, recs,\n",
                          "    diagnostics['exp011_mist'] = exp011_diagnostics\n    subs = make_submissions(mols, recs,\n")
    engine = replace_once(engine, '{"exp009": exp009_scores, "adaptive": adaptive,',
                          '{"exp011": exp011_scores, "exp009": exp009_scores, "adaptive": adaptive,')
    notebook["cells"][engine_index]["source"] = engine.splitlines(keepends=True)
    run_index = next(index for index, cell in enumerate(notebook["cells"])
                     if "subs['exp009'].to_csv('submission.csv', index=False)" in "".join(cell.get("source", [])))
    run = "".join(notebook["cells"][run_index]["source"])
    run = replace_once(run, "subs['exp009'].to_csv('submission.csv', index=False)",
                       "subs['exp011'].to_csv('submission.csv', index=False)\nsubs['exp009'].to_csv('submission_g_control.csv', index=False)")
    notebook["cells"][run_index]["source"] = run.splitlines(keepends=True)
    receipt_index = next(index for index, cell in enumerate(notebook["cells"])
                         if "exp009_receipt.json" in "".join(cell.get("source", [])))
    receipt = f"""import hashlib, json
assert set(subs['exp011'].molecule_id) == set(pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id)
visible_changed = int((subs['exp011'].smiles != subs['exp009'].smiles).sum())
assert visible_changed > 0, 'EXP011 M is a no-op on the interface fixture'
blend_diagnostics['exp011_visible_changed_rows'] = visible_changed
json.dump({{'arm': 'M', 'rows': len(subs['exp011']), 'submission_sha256': hashlib.sha256(open('submission.csv','rb').read()).hexdigest(), 'g_control_sha256': hashlib.sha256(open('submission_g_control.csv','rb').read()).hexdigest(), 'g_submission_id': 56675553, 'model_sha256': {MODEL_SHA!r}, 'mist_source_commit': {SOURCE_COMMIT!r}, 'parent_g_sha256': {PARENT_SHA!r}, 'diagnostics': blend_diagnostics}}, open('exp011_receipt.json','w'), indent=2)
"""
    notebook["cells"][receipt_index]["source"] = receipt.splitlines(keepends=True)
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
    folder = PRIVATE / "notebooks/m"
    folder.mkdir(parents=True, exist_ok=True)
    notebook_path = folder / "exp011_m.ipynb"
    notebook_path.write_text(json.dumps(notebook, indent=1) + "\n")
    metadata = json.loads(PARENT.with_name("kernel-metadata.json").read_text())
    metadata.update(id=KERNEL, title="EXP011 M frozen MIST isomer ranking", code_file=notebook_path.name,
                    is_private=True, enable_internet=False, enable_gpu=True)
    metadata["dataset_sources"] = list(dict.fromkeys(metadata["dataset_sources"] + [DATASET]))
    metadata.pop("id_no", None)
    (folder / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    result = {"arm": "M", "notebook": str(notebook_path), "notebook_sha256": digest(notebook_path),
              "kernel": KERNEL, "parent_g_sha256": PARENT_SHA, "model_sha256": MODEL_SHA,
              "source_commit": SOURCE_COMMIT, "asset": asset, "offline": True, "private": True}
    (EXP / "manifests/m_notebook.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
