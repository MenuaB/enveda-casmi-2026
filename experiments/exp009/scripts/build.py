"""Build EXP009 notebooks from the exact scored EXP008 champion bytes."""

from __future__ import annotations

import argparse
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


def build(
    arm: str,
    checkpoint_name: str,
    checkpoint_sha256: str,
    checkpoint_dataset: str | None = None,
) -> dict:
    arm = arm.upper()
    if arm not in {"G", "T"}:
        raise ValueError(f"unknown experimental arm: {arm}")
    if digest(PARENT) != PARENT_SHA:
        raise RuntimeError("EXP008 champion notebook bytes changed")
    notebook = json.loads(PARENT.read_text())
    notebook["cells"][0]["source"] = [
        f"# EXP009 {arm}\n",
        "Exact EXP008 .341 champion plus frozen MassSpecGym GLACIER spectrum evidence.\n",
        "Source/model provenance and comparison contract are recorded in the repository EXP009 manifests.\n",
    ]
    install = "".join(notebook["cells"][4]["source"])
    install += r'''
# EXP009 pinned offline runtime
import tarfile
wheel_roots = sorted(glob.glob('/kaggle/input/**/wheels', recursive=True))
assert len(wheel_roots) == 1, wheel_roots
wanted = ('dgl-2.1.0-', 'LinSATNet-',
          'pytorch_lightning-', 'lightning_utilities-', 'torchmetrics-', 'omegaconf-',
          'antlr4_python3_runtime-', 'pathos-', 'multiprocess-', 'dill-', 'pox-', 'ppft-', 'torchdata-')
wheels = []
for prefix in wanted:
    match = [p for p in glob.glob(wheel_roots[0] + '/*.whl') if os.path.basename(p).startswith(prefix)]
    assert len(match) == 1, (prefix, match)
    wheels.append(match[0])
subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--quiet'] + wheels)
# DGL 2.1 core graph operations are torch-version agnostic, but its unused
# GraphBolt extension is named for the torch minor version it was built with.
for graphbolt_init in glob.glob('/usr/local/lib/python*/dist-packages/dgl/graphbolt/__init__.py'):
    text = open(graphbolt_init).read()
    assert '\nload_graphbolt()\n' in text
    open(graphbolt_init, 'w').write(text.replace('\nload_graphbolt()\n', '\n# GraphBolt is unused by GLACIER.\n', 1))
for dgl_init in glob.glob('/usr/local/lib/python*/dist-packages/dgl/__init__.py'):
    text = open(dgl_init).read()
    text = text.replace('if backend_name == "pytorch":\n    from . import distributed\n',
                        '# distributed/GraphBolt unused by GLACIER\n')
    open(dgl_init, 'w').write(text)
for loader_init in glob.glob('/usr/local/lib/python*/dist-packages/dgl/dataloading/__init__.py'):
    text = open(loader_init).read()
    text = text.replace('    from .dataloader import *\n', '')
    text = text.replace('    from .dist_dataloader import *\n', '')
    open(loader_init, 'w').write(text)
# GLACIER only needs reductions from torch_scatter. Native torch reductions
# avoid loading a binary extension compiled for a different torch minor.
open('/kaggle/working/torch_scatter.py', 'w').write(r"""import torch
def _index(index, src, dim):
    if dim < 0: dim += src.dim()
    while index.dim() < src.dim(): index = index.unsqueeze(-1)
    return index.expand_as(src), dim
def scatter(src, index, dim=-1, out=None, dim_size=None, reduce='sum'):
    index, dim = _index(index, src, dim)
    if dim_size is None: dim_size = int(index.max()) + 1 if index.numel() else 0
    shape = list(src.shape); shape[dim] = dim_size
    if out is None:
        if reduce in ('min', 'amin'): out = torch.full(shape, torch.inf, dtype=src.dtype, device=src.device)
        else: out = torch.zeros(shape, dtype=src.dtype, device=src.device)
    name = {'sum':'sum', 'add':'sum', 'max':'amax', 'min':'amin', 'mean':'mean'}.get(reduce, reduce)
    out = out.scatter_reduce(dim, index, src, reduce=name, include_self=True)
    if name == 'amin': out = torch.where(torch.isinf(out), torch.zeros_like(out), out)
    return out
def scatter_max(src, index, dim=-1, out=None, dim_size=None):
    value = scatter(src, index, dim, out, dim_size, 'max')
    return value, torch.full(value.shape, -1, dtype=torch.long, device=value.device)
def scatter_min(src, index, dim=-1, out=None, dim_size=None):
    value = scatter(src, index, dim, out, dim_size, 'min')
    return value, torch.full(value.shape, -1, dtype=torch.long, device=value.device)
""")
open('/kaggle/working/pygmtools.py', 'w').write(r"""import torch
def sinkhorn(scores, n1=None, n2=None, tau=1., backend='pytorch', max_iter=20, **_):
    x = scores / tau
    r, c = x.shape[-2:]
    ri = torch.arange(r, device=x.device)[None,:,None]
    ci = torch.arange(c, device=x.device)[None,None,:]
    if n1 is None: n1 = torch.full((x.shape[0],), r, device=x.device)
    if n2 is None: n2 = torch.full((x.shape[0],), c, device=x.device)
    valid = (ri < n1[:,None,None]) & (ci < n2[:,None,None])
    x = x.masked_fill(~valid, -torch.inf)
    for _ in range(max_iter):
        x = (x - torch.logsumexp(x, -1, keepdim=True)).masked_fill(~valid, -torch.inf)
        x = (x - torch.logsumexp(x, -2, keepdim=True)).masked_fill(~valid, -torch.inf)
    return x.exp().masked_fill(~valid, 0)
""")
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
assert tuple(map(int, torch.__version__.split('+')[0].split('.')[:2])) >= (2, 6), torch.__version__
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
        f"        recs, adaptive, POOL, find({checkpoint_name!r}), shortlist_k=32, batch_size=32, workers=0)" ,
    )
    engine = replace_once(
        engine,
        'subs = make_submissions(mols, recs,\n                            {"adaptive": adaptive, "w088_control": fixed,',
        'subs = make_submissions(mols, recs,\n                            {"exp009": exp009_scores, "adaptive": adaptive, "w088_control": fixed,',
    )
    engine = replace_once(
        engine,
        'diagnostics["changed_submission_rows"] = int(',
        'diagnostics["glacier"] = glacier_diagnostics\n    diagnostics["changed_submission_rows"] = int(\n'
        '        (subs["exp009"].smiles != subs["adaptive"].smiles).sum())\n'
        '    diagnostics["changed_submission_top1"] = int(\n'
        '        (subs["exp009"].smiles.str.split(";").str[0] !=\n'
        '         subs["adaptive"].smiles.str.split(";").str[0]).sum())\n'
        '    diagnostics["legacy_control_changed_rows"] = int(',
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
        dataset_sources=list(dict.fromkeys(
            metadata["dataset_sources"]
            + [RUNTIME_DATASET]
            + ([checkpoint_dataset] if checkpoint_dataset else [])
        )),
    )
    metadata.pop("id_no", None)
    (folder / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return {
        "arm": arm, "notebook": str(path), "notebook_sha256": digest(path),
        "kernel": metadata["id"], "checkpoint_name": checkpoint_name,
        "checkpoint_sha256": checkpoint_sha256, "parent_sha256": PARENT_SHA,
        "checkpoint_dataset": checkpoint_dataset or RUNTIME_DATASET,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=("g", "t"), default="g")
    parser.add_argument("--checkpoint-name", default="glacier_msg_best.ckpt")
    parser.add_argument(
        "--checkpoint-sha256",
        default="5a47cecca707d3abd5a49c7dbac99d100aa2a586d5d4f848f1e8e35140d7db11",
    )
    parser.add_argument("--checkpoint-dataset")
    args = parser.parse_args()
    manifest = build(
        args.arm,
        args.checkpoint_name,
        args.checkpoint_sha256,
        args.checkpoint_dataset,
    )
    path = EXP / "manifests" / f"{args.arm}_notebook.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))
