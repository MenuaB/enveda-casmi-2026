"""Build five EXP014 notebooks from the frozen EXP013 P-control package."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp014"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014")
SOURCE = Path(
    "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013/"
    "deployment/control/exp013_parent_control.ipynb"
)
SOURCE_METADATA = SOURCE.with_name("kernel-metadata.json")
ASSET = PRIVATE / "assets/exp014-probe-assets"
DEPLOY = PRIVATE / "deployment"
EXPECTED_SOURCE_SHA = "f15716d2a79df5ad4d54706507bb264f68a7c4721591893c556a00ca3632c293"
# Visible-fixture identity. The old guard hashed the notebook's own re-serialised
# parquet (22a25631...), which differs across pandas/pyarrow versions and never
# matched on Kaggle (2d6d0978...). These hash the mounted source bytes and the
# decoded content instead; see experiments/exp014/fastpath.py.
EXPECTED_FIXTURE = {
    "source_test_sha256": "2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0",
    "source_sample_sha256": "34c45718efeb03b9d130c7f1ed5a1a72f92c8818479a49d5feef08b5a9f18e04",
    "content_sha256": "9a7502056c82d06356a7f39a8b3b02aeee279a6984a32313ed4c327bc2108e35",
    "molecule_ids_sha256": "3fb6612fa6af13dfbaba24fe05f705b86627ec3451a17130ef53a44d5328a04c",
}
ASSET_SOURCE = "menoobedrosian/exp014-probe-assets"
PROBES = {
    "A-TRAIN": ("a-train", "EXP014 probe A TRAIN"),
    "B-PUBCHEM": ("b-pubchem", "EXP014 probe B PUBCHEM"),
    "C-GEN": ("c-gen", "EXP014 probe C GEN"),
    "D-TOP1": ("d-top1", "EXP014 probe D TOP1"),
    "E-LIBGATE": ("e-libgate", "EXP014 probe E LIBGATE"),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_cell(source: str) -> dict:
    ast.parse(source)
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": source}


def indent(source: str) -> str:
    return "if not EXP014_FAST_COMMIT:\n" + "".join(
        "    " + line if line.strip() else line for line in source.splitlines(keepends=True)
    )


def replace_once(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise RuntimeError(f"expected one source match, got {source.count(old)}: {old!r}")
    return source.replace(old, new)


def asset_inventory() -> tuple[dict, str]:
    manifest = ASSET / "ASSET_MANIFEST.json"
    if not manifest.is_file():
        raise RuntimeError(f"missing asset manifest: {manifest}")
    value = json.loads(manifest.read_text())
    for relative, expected in value["files"].items():
        path = ASSET / relative
        if not path.is_file() or path.stat().st_size != expected["bytes"] or digest(path) != expected["sha256"]:
            raise RuntimeError(f"asset mismatch: {path}")
    return value, digest(manifest)


def guard_cell(manifest_sha: str) -> str:
    fastpath_source = (EXP / "fastpath.py").read_text()
    ast.parse(fastpath_source)
    return f'''# EXP014 selected probe and quota-saving visible-fixture guard (library-independent).
EXP014_PROBE = "__PROBE__"
EXP014_EXPECTED_FIXTURE = {json.dumps(EXPECTED_FIXTURE, sort_keys=True)}
EXP014_ASSET_MANIFEST_SHA256 = "{manifest_sha}"
_exp014_asset_candidates = sorted(set(
    p.resolve() for p in _INPUT_ROOT.glob('**/exp014-probe-assets') if p.is_dir()
))
if len(_exp014_asset_candidates) != 1:
    raise RuntimeError(f'EXP014 expected one probe asset mount, found {{_exp014_asset_candidates}}')
EXP014_ASSET_ROOT = _exp014_asset_candidates[0]
_exp014_manifest_path = EXP014_ASSET_ROOT / 'ASSET_MANIFEST.json'
if sha256(_exp014_manifest_path) != EXP014_ASSET_MANIFEST_SHA256:
    raise RuntimeError('EXP014 asset manifest hash mismatch')
EXP014_ASSET_MANIFEST = json.loads(_exp014_manifest_path.read_text())
for _exp014_relative, _exp014_expected in EXP014_ASSET_MANIFEST['files'].items():
    _exp014_path = EXP014_ASSET_ROOT / _exp014_relative
    if (not _exp014_path.is_file() or _exp014_path.stat().st_size != _exp014_expected['bytes']
            or sha256(_exp014_path) != _exp014_expected['sha256']):
        raise RuntimeError(f'EXP014 asset mismatch: {{_exp014_path}}')
EXP014_TRAIN_KEYS_PATH = EXP014_ASSET_ROOT / 'train_keys.txt'
_exp014_test_sha = sha256(_canonical_comp / 'test.parquet')  # diagnostic only: library-dependent
_exp014_ids_sha = hashlib.sha256(
    json.dumps(EXP012_EXPECTED_IDS, separators=(',', ':')).encode()
).hexdigest()
_EXP014_FASTPATH_SOURCE = {fastpath_source!r}
_exp014_fp = {{}}
exec(compile(_EXP014_FASTPATH_SOURCE, 'exp014_fastpath.py', 'exec'), _exp014_fp)
_exp014_observed = _exp014_fp['observe'](
    _source_comp / 'test.parquet', _source_comp / 'sample_submission.csv', _te, EXP012_EXPECTED_IDS)
EXP014_DECISION = _exp014_fp['decide_fast_commit'](os.environ, _exp014_observed, EXP014_EXPECTED_FIXTURE)
EXP014_FAST_COMMIT = EXP014_DECISION['fast']
if EXP014_FAST_COMMIT:
    import shutil as _exp014_shutil
    _exp014_fixture = EXP014_ASSET_ROOT / f'probe_{{EXP014_PROBE}}.csv'
    if not _exp014_fixture.is_file():
        raise RuntimeError(f'EXP014 fast-path fixture is absent: {{_exp014_fixture}}')
    _exp014_shutil.copyfile(_exp014_fixture, 'submission.csv')
    _exp014_fast_receipt = {{
        'experiment': 'EXP014', 'status': 'ok', 'path': 'fast_commit',
        'selected_probe': EXP014_PROBE, 'canonical_test_sha256': _exp014_test_sha,
        'molecule_ids_sha256': _exp014_ids_sha, 'submission_sha256': sha256('submission.csv'),
        'asset_manifest_sha256': EXP014_ASSET_MANIFEST_SHA256, 'fast_path_decision': EXP014_DECISION,
    }}
    json.dump(_exp014_fast_receipt, open('exp014_probe_receipt.json', 'w'), indent=2, sort_keys=True)
    print('EXP014 fast commit complete', _exp014_fast_receipt)
else:
    print('EXP014 full path selected', {{
        'canonical_test_sha256': _exp014_test_sha, 'molecule_ids_sha256': _exp014_ids_sha,
        'decision': EXP014_DECISION}})
'''


EXECUTE = r'''
# Execute the five post-processing masks on the frozen P-control output.
import shutil as _exp014_shutil
_exp014_control = pd.read_csv('submission.csv')
_exp014_expected_ids = list(pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id)
if list(_exp014_control.columns) != ['molecule_id', 'smiles'] or list(_exp014_control.molecule_id) != _exp014_expected_ids:
    raise RuntimeError('EXP014 P-control schema/order mismatch')
_exp014_shutil.copyfile('submission.csv', 'submission_p_control.csv')
_exp014_unmasked_sha = sha256('submission_p_control.csv')
_exp014_train_keys = set(EXP014_TRAIN_KEYS_PATH.read_text().splitlines())
if len(_exp014_train_keys) != EXP014_ASSET_MANIFEST['train_key_count']:
    raise RuntimeError('EXP014 TRAIN key count differs from asset manifest')
_exp014_pool_keys = set(map(str, P.key))
_exp014_rows = {probe: [] for probe in PROBES}
_exp014_classes_by_row = []
_exp014_probe_stats = {probe: {'rows': 0, 'real_candidates': 0, 'placeholders': 0} for probe in PROBES}
_exp014_lib_protected = 0
for _exp014_row in _exp014_control.itertuples(index=False):
    _exp014_mid = str(_exp014_row.molecule_id)
    _exp014_values = [value for value in str(_exp014_row.smiles).split(';') if value]
    _exp014_keys = [chem.score_key(value) for value in _exp014_values]
    if any(value is None for value in _exp014_keys) or len(set(_exp014_keys)) != len(_exp014_keys):
        raise RuntimeError(f'EXP014 invalid or duplicate P-control candidates: {_exp014_mid}')
    _exp014_generated = set(EXP014_GENERATED_KEYS.get(_exp014_mid, ()))
    _exp014_pubchem = set(PC_P_RAW.get(_exp014_mid, {}).get('pc_keys', ()))
    _exp014_classes = [candidate_class(
        key, _exp014_train_keys, _exp014_generated, _exp014_pubchem, _exp014_pool_keys
    ) for key in _exp014_keys]
    if len(_exp014_classes) != len(_exp014_values) or any(value not in CLASSES for value in _exp014_classes):
        raise RuntimeError(f'EXP014 non-exhaustive class assignment: {_exp014_mid}')
    _exp014_classes_by_row.append(_exp014_classes)
    _exp014_base_key = _exp014_row.molecule_id if _exp014_row.molecule_id in BASE_RAW else _exp014_mid
    _exp014_lib_max = float(BASE_RAW[_exp014_base_key][2])
    _exp014_lib_protected += int(_exp014_lib_max >= 0.9)
    _exp014_lists = make_probe_lists(_exp014_values, _exp014_classes, _exp014_lib_max, chem.score_key)
    for _exp014_probe, _exp014_masked in _exp014_lists.items():
        _exp014_valid = validate_probe_values(_exp014_masked, chem.score_key)
        _exp014_rows[_exp014_probe].append((_exp014_row.molecule_id, ';'.join(_exp014_masked)))
        _exp014_probe_stats[_exp014_probe]['rows'] += 1
        _exp014_probe_stats[_exp014_probe]['real_candidates'] += _exp014_valid['real']
        _exp014_probe_stats[_exp014_probe]['placeholders'] += _exp014_valid['placeholders']
_exp014_class_counts = class_counts(_exp014_classes_by_row)
if sum(_exp014_class_counts.values()) != sum(len(row) for row in _exp014_classes_by_row):
    raise RuntimeError('EXP014 class counts are not exhaustive')
_exp014_output_hashes = {}
for _exp014_probe in PROBES:
    _exp014_frame = pd.DataFrame(_exp014_rows[_exp014_probe], columns=['molecule_id', 'smiles'])
    if list(_exp014_frame.molecule_id) != _exp014_expected_ids:
        raise RuntimeError(f'EXP014 {_exp014_probe} output order mismatch')
    _exp014_path = f'probe_{_exp014_probe}.csv'
    _exp014_frame.to_csv(_exp014_path, index=False)
    _exp014_output_hashes[_exp014_probe] = sha256(_exp014_path)
_exp014_shutil.copyfile(f'probe_{EXP014_PROBE}.csv', 'submission.csv')
_exp014_receipt = {
    'experiment': 'EXP014', 'status': 'ok', 'path': 'full', 'selected_probe': EXP014_PROBE,
    'input': {'canonical_test_sha256': _exp014_test_sha, 'molecule_ids_sha256': _exp014_ids_sha,
              'rows': len(_exp014_control)},
    'fast_path_decision': EXP014_DECISION,
    'unmasked_p_control_sha256': _exp014_unmasked_sha,
    'train_key_count': len(_exp014_train_keys), 'pool_key_count': len(_exp014_pool_keys),
    'candidate_class_counts': _exp014_class_counts, 'library_protected_rows': _exp014_lib_protected,
    'probe_stats': _exp014_probe_stats, 'probe_sha256': _exp014_output_hashes,
    'submission_sha256': sha256('submission.csv'),
    'asset_manifest_sha256': EXP014_ASSET_MANIFEST_SHA256,
}
json.dump(_exp014_receipt, open('exp014_probe_receipt.json', 'w'), indent=2, sort_keys=True)
print('EXP014 full probe receipt', json.dumps(_exp014_receipt, indent=2))
'''


def build_one(probe: str, asset_manifest_sha: str, module_source: str, deploy: Path) -> dict:
    slug, title = PROBES[probe]
    notebook = json.loads(SOURCE.read_text())
    base_cells = notebook["cells"]
    if len(base_cells) != 22:
        raise RuntimeError("unexpected EXP013 control notebook cell count")
    cell13 = "".join(base_cells[13]["source"])
    cell13 = replace_once(cell13, "BASE, n_err = {}, 0\n", "BASE, n_err = {}, 0\nEXP014_GENERATED_KEYS = {}\n")
    cell13 = replace_once(
        cell13,
        "    if POOLPOP_MU > 0 and len(scs) > 1:",
        "    EXP014_GENERATED_KEYS[str(mid)] = sorted({str(k) for k, pid in zip(keys, pids_) if int(pid) < 0})\n"
        "    if POOLPOP_MU > 0 and len(scs) > 1:",
    )
    ast.parse(cell13)
    base_cells[13]["source"] = cell13
    guard = guard_cell(asset_manifest_sha).replace("__PROBE__", probe)
    base_cells.insert(5, code_cell(guard))
    # Original code cells after uniform input preparation are the full path.
    for cell in base_cells[6:]:
        if cell["cell_type"] == "code":
            source = "".join(cell.get("source", []))
            cell["source"] = indent(source)
            ast.parse(cell["source"])
    execute = module_source + "\n" + EXECUTE
    base_cells.append(code_cell(indent(execute)))
    folder = deploy / slug
    folder.mkdir(parents=True, exist_ok=True)
    notebook_path = folder / "exp014_probe.ipynb"
    notebook_path.write_text(json.dumps(notebook, indent=1) + "\n")
    metadata = json.loads(SOURCE_METADATA.read_text())
    metadata["dataset_sources"] = list(metadata["dataset_sources"]) + [ASSET_SOURCE]
    metadata.update({"id": f"menoobedrosian/exp014-probe-{slug}", "title": title, "code_file": notebook_path.name})
    metadata_path = folder / "kernel-metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
    return {
        "probe": probe,
        "folder": str(folder),
        "kernel": metadata["id"],
        "notebook": str(notebook_path),
        "notebook_sha256": digest(notebook_path),
        "metadata_sha256": digest(metadata_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--probes", default=",".join(PROBES), help="comma-separated probe IDs")
    parser.add_argument("--deploy-dir", type=Path, default=DEPLOY)
    parser.add_argument("--manifest-name", default="deployment_build.json")
    args = parser.parse_args()
    probes = [name for name in args.probes.split(",") if name]
    if any(name not in PROBES for name in probes):
        raise RuntimeError(f"unknown probe in {probes}")
    if digest(SOURCE) != EXPECTED_SOURCE_SHA:
        raise RuntimeError("EXP013 P-control source hash changed")
    assets, manifest_sha = asset_inventory()
    module_path = EXP / "exp014_probe.py"
    module_source = module_path.read_text().replace("from __future__ import annotations\n", "")
    ast.parse(module_source)
    builds = [build_one(probe, manifest_sha, module_source, args.deploy_dir) for probe in probes]
    normalized = []
    for row in builds:
        text = Path(row["notebook"]).read_text().replace(f'EXP014_PROBE = \\"{row["probe"]}\\"', 'EXP014_PROBE = \\"__PROBE__\\"')
        normalized.append(hashlib.sha256(text.encode()).hexdigest())
    if len(set(normalized)) != 1:
        raise RuntimeError("packaged notebooks differ beyond EXP014_PROBE")
    result = {
        "experiment": "EXP014", "source_notebook": str(SOURCE),
        "source_notebook_sha256": EXPECTED_SOURCE_SHA,
        "probe_module_sha256": digest(module_path), "fastpath_module_sha256": digest(EXP / "fastpath.py"),
        "expected_fixture": EXPECTED_FIXTURE, "asset_manifest_sha256": manifest_sha,
        "asset_bytes": sum(value["bytes"] for value in assets["files"].values()),
        "normalized_notebook_sha256": normalized[0], "builds": builds,
    }
    (EXP / "manifests").mkdir(parents=True, exist_ok=True)
    (EXP / "manifests" / args.manifest_name).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
