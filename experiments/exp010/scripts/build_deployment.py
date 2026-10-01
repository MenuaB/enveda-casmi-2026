"""Build the one permitted private C notebook from frozen G and fitted C bytes."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE_EXP = ROOT / "experiments/exp010"
EXP = Path(os.environ.get("EXP010_STATE_ROOT", str(BASE_EXP)))
PRIVATE = Path(os.environ.get("EXP010_PRIVATE_ROOT", "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010"))
PARENT = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/notebooks/g/exp009_g.ipynb")
MODEL_DATASET = os.environ.get("EXP010_MODEL_DATASET", "menoobedrosian/exp010-c-ranker")
KERNEL = os.environ.get("EXP010_KERNEL", "menoobedrosian/exp010-c-evidence-ranker")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"expected exactly one deployment insertion point: {old[:80]!r}")
    return text.replace(old, new)


def source_cell(path: Path, target: str) -> dict[str, object]:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": (f"%%writefile {target}\n" + path.read_text()).splitlines(keepends=True)}


def main() -> None:
    spec = json.loads((BASE_EXP / "config.json").read_text())
    assessment = json.loads((PRIVATE / "evaluation/assessment.json").read_text())
    if assessment["decision"]["action"] != "submit_C_after_deployment_parity":
        raise RuntimeError("frozen confirmation vetoed C deployment")
    fit = json.loads((EXP / "manifests/fit.json").read_text())
    model_path = Path(fit["model"]["path"])
    if digest(model_path) != fit["model"]["sha256"]:
        raise RuntimeError("fitted ranker hash mismatch")
    if digest(PARENT) != spec["baseline"]["g_notebook_sha256"]:
        raise RuntimeError("frozen G notebook hash mismatch")
    notebook = copy.deepcopy(json.loads(PARENT.read_text()))
    engine_index = next(index for index, cell in enumerate(notebook["cells"])
                        if "exp009_scores, glacier_diagnostics = exp009_glacier.rerank(" in "".join(cell["source"]))
    notebook["cells"][engine_index:engine_index] = [
        source_cell(BASE_EXP / "casmi_exp010/scoring.py", "exp010_ordering.py"),
        source_cell(BASE_EXP / "casmi_exp010/glacier_evidence.py", "exp010_evidence.py"),
        source_cell(BASE_EXP / "casmi_exp010/deployment.py", "exp010_deployment.py"),
    ]
    engine_index += 3
    engine = "".join(notebook["cells"][engine_index]["source"])
    evidence_call = """    import exp010_evidence, exp010_deployment, xgboost as xgb
    _, exp010_evidence_rows, exp010_evidence_diagnostics = exp010_evidence.rerank_with_evidence(
        recs, adaptive, POOL, find('glacier_msg_best.ckpt'), exp009_glacier,
        shortlist_k=32, batch_size=32)
    exp010_model_paths = glob.glob('/kaggle/input/**/ranker.json', recursive=True)
    assert len(exp010_model_paths) == 1, exp010_model_paths
    exp010_model = xgb.XGBRanker()
    exp010_model.load_model(exp010_model_paths[0])
    exp010_c_scores, exp010_c_diagnostics = exp010_deployment.c_scores(
        recs, adaptive, exp009_scores, s_pv, s_ours, exp010_evidence_rows,
        POOL, exp010_model, {trees})
""".format(trees=int(fit["selected_trees"]))
    engine = replace_once(engine, "    assert set(fixed) == set(adaptive) == set(s_pv) == set(s_ours)\n",
                          evidence_call + "    assert set(fixed) == set(adaptive) == set(s_pv) == set(s_ours)\n")
    engine = replace_once(engine, "    subs = make_submissions(mols, recs,\n",
                          "    diagnostics['exp010_evidence'] = exp010_evidence_diagnostics\n"
                          "    diagnostics['exp010_c'] = exp010_c_diagnostics\n"
                          "    subs = make_submissions(mols, recs,\n")
    engine = replace_once(engine, '{"exp009": exp009_scores, "adaptive": adaptive,',
                          '{"exp010_c": exp010_c_scores, "exp009": exp009_scores, "adaptive": adaptive,')
    notebook["cells"][engine_index]["source"] = engine.splitlines(keepends=True)
    run_index = next(index for index, cell in enumerate(notebook["cells"])
                     if "subs['exp009'].to_csv('submission.csv', index=False)" in "".join(cell["source"]))
    run = "".join(notebook["cells"][run_index]["source"])
    run = replace_once(run, "subs['exp009'].to_csv('submission.csv', index=False)",
                       "subs['exp010_c'].to_csv('submission.csv', index=False)\nsubs['exp009'].to_csv('submission_g_control.csv', index=False)")
    notebook["cells"][run_index]["source"] = run.splitlines(keepends=True)
    receipt_index = next(index for index, cell in enumerate(notebook["cells"])
                         if "exp009_receipt.json" in "".join(cell["source"]))
    dev_noop = bool(assessment["decision"]["development_no_op"])
    receipt = f"""import hashlib, json
assert set(subs['exp010_c'].molecule_id) == set(pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id)
visible_changed = int((subs['exp010_c'].smiles != subs['exp009'].smiles).sum())
assert not ({dev_noop!r} and visible_changed == 0), 'frozen C no-op stop'
blend_diagnostics['exp010_visible_changed_rows'] = visible_changed
json.dump({{'arm': 'C', 'rows': len(subs['exp010_c']), 'submission_sha256': hashlib.sha256(open('submission.csv','rb').read()).hexdigest(), 'g_submission_id': {spec['baseline']['g_submission_id']}, 'model_sha256': {fit['model']['sha256']!r}, 'selected_trees': {int(fit['selected_trees'])}, 'source_sha256': {digest(PARENT)!r}, 'diagnostics': blend_diagnostics}}, open('exp010_receipt.json','w'), indent=2)
"""
    notebook["cells"][receipt_index]["source"] = receipt.splitlines(keepends=True)
    notebook["cells"][0]["source"] = ["# EXP010 C\n", "Frozen EXP009 G plus the one selected C candidate scorer.\n"]
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
    folder = PRIVATE / "notebooks/c"
    folder.mkdir(parents=True, exist_ok=True)
    notebook_path = folder / "exp010_c.ipynb"
    notebook_path.write_text(json.dumps(notebook, indent=1) + "\n")
    metadata = json.loads(PARENT.with_name("kernel-metadata.json").read_text())
    metadata.update(id=KERNEL, title="EXP010 C correction v1 evidence ranker",
                    code_file=notebook_path.name, is_private=True)
    metadata["dataset_sources"] = list(dict.fromkeys(metadata["dataset_sources"] + [MODEL_DATASET]))
    metadata.pop("id_no", None)
    (folder / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    result = {"arm": "C", "notebook": str(notebook_path), "notebook_sha256": digest(notebook_path),
              "kernel": metadata["id"], "model_sha256": fit["model"]["sha256"],
              "selected_trees": fit["selected_trees"], "parent_g_sha256": digest(PARENT),
              "assessment_sha256": digest(PRIVATE / "evaluation/assessment.json")}
    assets = PRIVATE / "deployment_assets/c_ranker"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "ranker.json").write_bytes(model_path.read_bytes())
    (assets / "dataset-metadata.json").write_text(json.dumps({
        "title": "EXP010 C correction v1 ranker", "id": MODEL_DATASET,
        "licenses": [{"name": "other"}]}, indent=2) + "\n")
    result["model_dataset"] = MODEL_DATASET
    (EXP / "manifests/c_notebook.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
