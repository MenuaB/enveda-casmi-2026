"""Build EXP009 notebooks from the exact scored EXP008 champion bytes."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp009"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")
PARENT = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_008/notebooks/public/exp008_public.ipynb")
PARENT_SHA = "2c0634b7578da648beb75af4073242442d441d03ccc4dbbf3c4ef7b84e1b5063"
RUNTIME_DATASET = "menoobedrosian/exp009-glacier-msg-runtime"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f"expected one occurrence, found {text.count(old)}: {old[:120]}")
    return text.replace(old, new)


def source_cell(path: Path, target: str, replacements: tuple[tuple[str, str], ...] = ()) -> dict:
    source = path.read_text()
    for old, new in replacements:
        source = replace_once(source, old, new)
    return {
        "cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
        "source": (f"%%writefile {target}\n" + source).splitlines(keepends=True),
    }


def build(arm: str, checkpoint_name: str, checkpoint_sha256: str) -> dict:
    if digest(PARENT) != PARENT_SHA:
        raise RuntimeError("EXP008 champion notebook bytes changed")
    notebook = json.loads(PARENT.read_text())
    notebook["cells"][0]["source"] = [
        f"# EXP009 {arm}\n",
        "Exact EXP008 .341 champion plus frozen MassSpecGym GLACIER spectrum evidence.\n",
        "Source/model provenance and comparison contract are recorded in the repository EXP009 manifests.\n",
    ]
    install = "".join(notebook["cells"][4]["source"])
    install += '''
# EXP009 pinned offline runtime
import tarfile
wheel_roots = sorted(glob.glob('/kaggle/input/**/wheels', recursive=True))
assert len(wheel_roots) == 1, wheel_roots
wanted = ('dgl-2.5.0+', 'torch_scatter-', 'torch_sparse-', 'LinSATNet-', 'pygmtools-',
          'pytorch_lightning-', 'lightning_utilities-', 'torchmetrics-', 'omegaconf-',
          'antlr4_python3_runtime-', 'pathos-', 'multiprocess-', 'dill-', 'pox-', 'ppft-', 'torchdata-')
wheels = []
for prefix in wanted:
    match = [p for p in glob.glob(wheel_roots[0] + '/*.whl') if os.path.basename(p).startswith(prefix)]
    assert len(match) == 1, (prefix, match)
    wheels.append(match[0])
subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--quiet'] + wheels)
source_roots = glob.glob('/kaggle/input/**/ms-pred-*/src', recursive=True)
if not source_roots:
    ms_archive = sorted(glob.glob('/kaggle/input/**/ms-pred.tar.gz', recursive=True))
    assert len(ms_archive) == 1, ms_archive
    with tarfile.open(ms_archive[0]) as archive:
        archive.extractall('/kaggle/working/ms-pred')
    source_roots = glob.glob('/kaggle/working/ms-pred/*/src')
assert len(source_roots) == 1, source_roots
sys.path.insert(0, source_roots[0])
import torch
assert torch.__version__.startswith('2.6.'), torch.__version__
'''
    notebook["cells"][4]["source"] = install.splitlines(keepends=True)

    engine = "".join(notebook["cells"][10]["source"])
    engine = replace_once(
        engine,
        "mode=float(np.mean(modes)), modes=modes, adducts=list(sub.adduct.astype(str).values),",
        "mode=float(np.mean(modes)), modes=modes, adducts=list(sub.adduct.astype(str).values),\n"
        "                       precursors=list(sub.precursor_mz.astype(float).values),\n"
        "                       instruments=list(sub.instrument_type.astype(str).values),",
    )
    engine = replace_once(engine, 'for a_, b_ in r.pop("specs"):', 'for a_, b_ in r["specs"]:')
    engine = replace_once(
        engine,
        "adaptive, weights = adaptive_blend_scores(s_pv, s_ours, recs)",
        "adaptive, weights = adaptive_blend_scores(s_pv, s_ours, recs)\n"
        "    import glacier_runtime as exp009_glacier\n"
        f"    exp009_scores, glacier_diagnostics = exp009_glacier.rerank(\n"
        f"        recs, adaptive, POOL, find({checkpoint_name!r}), shortlist_k=64, batch_size=32, workers=6)" ,
    )
    engine = replace_once(
        engine,
        'subs = make_submissions(mols, recs,\n                            {"adaptive": adaptive, "w088_control": fixed,',
        'subs = make_submissions(mols, recs,\n                            {"exp009": exp009_scores, "adaptive": adaptive, "w088_control": fixed,',
    )
    engine = replace_once(
        engine,
        'diagnostics["changed_submission_rows"] = int(',
        'diagnostics["glacier"] = glacier_diagnostics\n    diagnostics["changed_submission_rows"] = int(',
    )
    notebook["cells"][10]["source"] = engine.splitlines(keepends=True)

    scoring = source_cell(EXP / "casmi_exp009/scoring.py", "exp009_scoring.py")
    runtime = source_cell(
        EXP / "casmi_exp009/glacier_runtime.py", "glacier_runtime.py",
        (("from .scoring import", "from exp009_scoring import"),),
    )
    notebook["cells"][12:12] = [scoring, runtime]
    run_index = 14
    run = "".join(notebook["cells"][run_index]["source"])
    run = replace_once(run, "subs['adaptive'].to_csv('submission.csv', index=False)",
                       "subs['exp009'].to_csv('submission.csv', index=False)\nsubs['adaptive'].to_csv('submission_b_control.csv', index=False)")
    notebook["cells"][run_index]["source"] = run.splitlines(keepends=True)
    receipt_index = len(notebook["cells"]) - 1
    receipt = f"""import hashlib, json\nassert set(subs['exp009'].molecule_id) == set(pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id)\njson.dump({{'arm': {arm!r}, 'rows': len(subs['exp009']), 'submission_sha256': hashlib.sha256(open('submission.csv','rb').read()).hexdigest(), 'checkpoint_sha256': {checkpoint_sha256!r}, 'source_sha256': '9051b3296186fba56c76b977e2d63ba4bb4d049c3cc7e6cdd98c8e7417645a1e', 'diagnostics': blend_diagnostics}}, open('exp009_receipt.json','w'), indent=2)\n"""
    notebook["cells"][receipt_index]["source"] = receipt.splitlines(keepends=True)
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            cell["outputs"] = []
            cell["execution_count"] = None

    folder = PRIVATE / "notebooks" / arm.lower()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"exp009_{arm.lower()}.ipynb"
    path.write_text(json.dumps(notebook, indent=1) + "\n")
    metadata = json.loads(PARENT.with_name("kernel-metadata.json").read_text())
    metadata.update(
        id=f"menoobedrosian/exp009-{arm.lower()}-glacier",
        title=f"EXP009 {arm} GLACIER",
        code_file=path.name,
        is_private=True,
        dataset_sources=list(dict.fromkeys(metadata["dataset_sources"] + [RUNTIME_DATASET])),
    )
    metadata.pop("id_no", None)
    (folder / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return {
        "arm": arm, "notebook": str(path), "notebook_sha256": digest(path),
        "kernel": metadata["id"], "checkpoint_name": checkpoint_name,
        "checkpoint_sha256": checkpoint_sha256, "parent_sha256": PARENT_SHA,
    }


if __name__ == "__main__":
    manifest = build("G", "glacier_msg_best.ckpt", "5a47cecca707d3abd5a49c7dbac99d100aa2a586d5d4f848f1e8e35140d7db11")
    path = EXP / "manifests/g_notebook.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))
