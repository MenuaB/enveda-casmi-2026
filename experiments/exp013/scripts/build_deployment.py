"""Build the frozen paired EXP013 notebook from exact EXP012 v4 bytes."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp013"
PRIVATE12 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")
PRIVATE13 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
PARENT = PRIVATE12 / "deployment/v29/exp012_v29_public_reproduction.ipynb"
PARENT_SHA256 = "1133d843ec5a598c69d07f4cdead7b79bb432ffd03e53acd200b72547ee0d145"
DEPLOY = PRIVATE13 / "deployment/exhaustive"
FORWARD_REPAIR_SOURCE = "menoobedrosian/exp013-rdkit-2025-3-6-cp313"
FORWARD_REPAIR_WHEEL = "rdkit-2025.3.6-cp313-cp313-manylinux_2_28_x86_64.whl"
FORWARD_REPAIR_SHA256 = "8bb52f5fc9f1a93817264dffc0ac8b20cea71091f9b8a253ebd288aeae26032f"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def cell_source(cell: dict) -> str:
    value = cell.get("source", "")
    return "".join(value) if isinstance(value, list) else value


def set_source(cell: dict, value: str) -> None:
    if cell["cell_type"] == "code":
        ast.parse(value)
        cell["outputs"] = []
        cell["execution_count"] = None
    cell["source"] = value


def replace_once(text: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"expected one match, got {count}: {old[:100]!r}")
    return text.replace(old, new)


def string_assignments(code: str) -> dict[str, str]:
    values = {}
    for node in ast.parse(code).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in {"CORE", "V17_PATCH", "RUNNER"}:
                values[target.id] = ast.literal_eval(node.value)
    if set(values) != {"CORE", "V17_PATCH", "RUNNER"}:
        raise RuntimeError(f"could not extract parent PubChem sources: {values.keys()}")
    return values


AFTER_BASE = r'''
# EXP013 freezes the unmodified parent inputs before either forward replay.
import copy as _copy
BASE_RAW = _copy.deepcopy(BASE)
PC_P_RAW = _copy.deepcopy(PC)
EXP013_WEAK_IDS = [str(m) for m in BASE if float(BASE[m][2]) < LIB_TAU]
json.dump(EXP013_WEAK_IDS, open('/kaggle/working/exp013_weak_ids.json', 'w'))
_exhaustive_out = '/kaggle/working/pc_lists_exhaustive.json'
_exhaustive_receipt = '/kaggle/working/exp013_exhaustive_receipt.json'
if EXP013_WEAK_IDS:
    _exhaustive_t0 = time.time()
    _rr = subprocess.run([
        sys.executable, '/kaggle/working/pc_exhaustive_runner.py', V3CODE, POOL_DIR, PC_DIR,
        os.path.join(COMP, 'test.parquet'), '/kaggle/working/pc_lists.json',
        '/kaggle/working/exp013_s0_cache.npz', '/kaggle/working/exp013_s0_cache.json',
        '/kaggle/working/exp013_weak_ids.json', _exhaustive_out, _exhaustive_receipt,
        '/kaggle/working', '8'], capture_output=True, text=True, timeout=4 * 3600)
    print(_rr.stdout[-5000:]); print(_rr.stderr[-5000:])
    if _rr.returncode != 0 or not os.path.exists(_exhaustive_out) or not os.path.exists(_exhaustive_receipt):
        raise RuntimeError(f'EXP013 exhaustive PubChem stage failed: returncode={_rr.returncode}')
    _pc_e_updates = json.load(open(_exhaustive_out))
    if set(_pc_e_updates) != set(EXP013_WEAK_IDS):
        raise RuntimeError('EXP013 exhaustive result does not cover every weak-library query')
    PC_E_RAW = _copy.deepcopy(PC_P_RAW)
    PC_E_RAW.update(_pc_e_updates)
    _exhaustive_summary = json.load(open(_exhaustive_receipt))
    _exhaustive_summary['elapsed_subprocess_s'] = round(time.time() - _exhaustive_t0, 3)
else:
    PC_E_RAW = _copy.deepcopy(PC_P_RAW)
    _exhaustive_summary = {
        'status': 'not_applicable_all_queries_protected', 'weak_queries': 0,
        'queries': 0, 'window_rows': 0, 'full_scored_rows': 0,
        'outside_s0_full_scored': 0, 'unsupported_full_fingerprint': 0,
        'unsupported_calibration': 0,
    }
    json.dump(_exhaustive_summary, open(_exhaustive_receipt, 'w'), indent=2, sort_keys=True)
PC = _copy.deepcopy(PC_P_RAW)
EXP012_STAGE_RECEIPTS['exp013_exhaustive_retrieval'] = _exhaustive_summary
print('EXP013 genuine weak-library queries', len(EXP013_WEAK_IDS), 'of', len(BASE))
'''


FORWARD_SITE_REPAIR = r'''
# Kaggle changed its base interpreter from CPython 3.12 to 3.13 after EXP012.
# Keep the forward models on the same isolated RDKit 2025.03.6 by selecting the
# ABI-compatible wheel; all other isolated dependencies remain the frozen asset.
import glob as _exp013_glob
import shutil as _exp013_shutil

def _prepare_exp013_forward_site():
    if sys.version_info[:2] != (3, 13):
        return {
            'status': 'not_required', 'python': '.'.join(map(str, sys.version_info[:2])),
            'rdkit': '2025.03.6', 'source': 'frozen casmi26-iceberg wheel set',
        }
    _name = '__FORWARD_WHEEL__'
    _expected_sha = '__FORWARD_SHA__'
    # Dataset mount prefixes are assigned by the notebook runtime and do not
    # include the API's ``datasets/<owner>`` resource path. Discover by the
    # immutable filename, then accept exactly one byte-identical wheel.
    _candidates = _exp013_glob.glob('/kaggle/input/**/' + _name, recursive=True)
    _matches = [_path for _path in _candidates if sha256(_path) == _expected_sha]
    if len(_matches) != 1:
        raise RuntimeError(
            'EXP013 CPython 3.13 forward RDKit wheel mismatch: '
            f'candidates={_candidates}, hash_matches={_matches}'
        )
    _ice_pkg = os.path.dirname(find('casmi26-iceberg/**/ice_runner.py'))
    _site = '/kaggle/working/ice_site'
    _temp = os.path.join(_site, '.wheels')
    _exp013_shutil.rmtree(_site, ignore_errors=True)
    os.makedirs(_temp, exist_ok=True)
    _original = sorted(
        _exp013_glob.glob(os.path.join(_ice_pkg, 'wheels', '*.whl.ice'))
        + _exp013_glob.glob(os.path.join(_ice_pkg, 'wheels', '*.whl'))
    )
    _install = []
    for _source in _original:
        if os.path.basename(_source).startswith('rdkit-'):
            continue
        _target = os.path.join(
            _temp, os.path.basename(_source)[:-4]
            if _source.endswith('.ice') else os.path.basename(_source),
        )
        _exp013_shutil.copyfile(_source, _target)
        _install.append(_target)
    _target = os.path.join(_temp, _name)
    _exp013_shutil.copyfile(_matches[0], _target)
    _install.append(_target)
    _command = [
        sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps',
        '--no-compile', '--disable-pip-version-check', '--upgrade', '--target', _site,
    ] + _install
    _result = subprocess.run(_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if _result.returncode:
        raise RuntimeError('EXP013 forward site repair failed: ' + _result.stdout[-2000:])
    _exp013_shutil.rmtree(_temp, ignore_errors=True)
    # Both frozen runners key their shared-site reuse on these original names.
    open(os.path.join(_site, '.ice_site_ok'), 'w').write(
        '\n'.join(os.path.basename(_path) for _path in _original)
    )
    _probe = subprocess.run(
        [sys.executable, '-c',
         f"import sys;sys.path.insert(0,{_site!r});import rdkit;"
         "assert rdkit.__version__=='2025.03.6';print(rdkit.__version__)"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    if _probe.returncode or _probe.stdout.strip() != '2025.03.6':
        raise RuntimeError('EXP013 forward RDKit probe failed: ' + _probe.stdout[-2000:])
    return {
        'status': 'ok', 'python': '.'.join(map(str, sys.version_info[:2])),
        'rdkit': '2025.03.6', 'wheel': _name, 'wheel_sha256': _expected_sha,
        'source': '__FORWARD_SOURCE__',
    }

EXP013_FORWARD_SITE_REPAIR = _prepare_exp013_forward_site()
print('EXP013 forward dependency', EXP013_FORWARD_SITE_REPAIR)
'''


FINAL_VALIDATION = r'''
# EXP013 validates both immutable outputs and the exhaustive enumeration receipt.
from rdkit import Chem as _ValidateChem
_expected = list(pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id)

def _validate_output(path):
    frame = pd.read_csv(path)
    if list(frame.columns) != ['molecule_id', 'smiles'] or list(frame.molecule_id) != _expected:
        raise RuntimeError(f'{path}: schema or molecule IDs differ from interface contract')
    invalid, raw_dupes, identity_dupes, lengths = [], [], [], []
    for row in frame.itertuples(index=False):
        smiles = [x for x in str(row.smiles).split(';') if x]
        lengths.append(len(smiles))
        if not 1 <= len(smiles) <= 25:
            raise RuntimeError(f'{path}: invalid output length for {row.molecule_id}: {len(smiles)}')
        if len(set(smiles)) != len(smiles):
            raw_dupes.append(str(row.molecule_id))
        keys = []
        for value in smiles:
            mol = _ValidateChem.MolFromSmiles(value)
            if mol is None:
                invalid.append((str(row.molecule_id), value))
                continue
            keys.append(chem.score_key(value) or value)
        if len(set(keys)) != len(keys):
            identity_dupes.append(str(row.molecule_id))
    if invalid or raw_dupes or identity_dupes:
        raise RuntimeError(
            f'{path}: invalid structures invalid={invalid[:3]} raw_dupes={raw_dupes[:3]} '
            f'identity_dupes={identity_dupes[:3]}')
    return frame, lengths

_p_final, _p_lengths = _validate_output('submission_parent_control.csv')
_e_final, _e_lengths = _validate_output('submission.csv')
if sha256('submission_parent_control.csv') != P_CONTROL_SHA256:
    raise RuntimeError('P-control changed after E replay')
_protected_set = set(_protected)
for p_row, e_row in zip(_p_final.itertuples(index=False), _e_final.itertuples(index=False)):
    if str(p_row.molecule_id) in _protected_set and p_row.smiles != e_row.smiles:
        raise RuntimeError(f'protected output differs for {p_row.molecule_id}')

_retrieval_added = 0
_retrieval_changed_lists = 0
for _mid in EXP013_WEAK_IDS:
    _pkeys = PC_P_RAW.get(str(_mid), {}).get('pc_keys', [])
    _ekeys = PC_E_RAW.get(str(_mid), {}).get('pc_keys', [])
    _retrieval_added += len(set(_ekeys) - set(_pkeys))
    _retrieval_changed_lists += int(_pkeys != _ekeys)

_receipt = {
    'experiment': 'EXP013',
    'arms': ['P-control', 'E'],
    'parent_notebook_sha256': '__PARENT_SHA__',
    'full_input_mode': True,
    'test_only_routing_override': False,
    'input': {
        'molecules': len(EXP012_EXPECTED_IDS), 'spectra': len(_te),
        'source_order_canonicalized': EXP012_INPUT_ORDER_CHANGED,
        'canonical_test_sha256': sha256(os.path.join(COMP, 'test.parquet')),
        'molecule_ids_sha256': hashlib.sha256(
            json.dumps(EXP012_EXPECTED_IDS, separators=(',', ':')).encode()).hexdigest(),
    },
    'stages': EXP012_STAGE_RECEIPTS,
    'retrieval': {
        'weak_queries': len(EXP013_WEAK_IDS),
        'protected_queries': len(_protected),
        'changed_external_top25_lists': _retrieval_changed_lists,
        'new_external_top25_identities': _retrieval_added,
        'gate_switches': EXP013_GATE_SWITCHES,
        'enumeration': _exhaustive_summary,
    },
    'outputs': {
        'P-control': {
            'rows': len(_p_final), 'min_identities': min(_p_lengths),
            'max_identities': max(_p_lengths), 'sha256': sha256('submission_parent_control.csv'),
        },
        'E': {
            'rows': len(_e_final), 'min_identities': min(_e_lengths),
            'max_identities': max(_e_lengths), 'sha256': sha256('submission.csv'),
            'changed_rows_vs_P': EXP013_CHANGED_ROWS, 'changed_top1_vs_P': EXP013_CHANGED_TOP1,
        },
    },
    'scientific_constants': {
        'top_n': TOPN, 'pubchem_pass1': 5000, 'popularity_weight': POP_LAM,
        'popularity_union': POP_UNION, 'pool_popularity_weight': POOLPOP_MU,
        'library_gate': LIB_TAU, 'relative_gate': REL_TH,
        'slots_aggressive': SLOTS_AGG, 'slots_gentle': SLOTS_GENTLE,
        'fusion_alpha': ALPHA, 'fusion_k': KRR, 'iceberg_weight': ICE_LAM,
        'glacier_weight': GL_LAM, 'iceberg_budget_s': ICE_BUDGET,
        'glacier_budget_s': GL_BUDGET, 'glacier_hplus_only': True,
        'mass_window_ppm': 10.0, 'E_row_cap': None,
        'E_normalization': 'P S0 full-score mean/std', 'E_tie': 'global row ascending',
    },
    'runtime': {
        'main_rdkit': rdkit.__version__,
        'gpu': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        'elapsed_s': round(time.time() - T0, 3),
    },
    'assets': {
        'files': len(EXP012_ASSET_FILES),
        'bytes': sum(row['bytes'] for row in EXP012_ASSET_FILES),
        'manifest_sha256': hashlib.sha256(
            json.dumps(EXP012_ASSET_FILES, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
    },
}
json.dump(_receipt, open('exp013_receipt.json', 'w'), indent=2, sort_keys=True)
print('EXP013 validated receipt', json.dumps(_receipt, indent=2)[:8000])
'''


def main() -> None:
    if digest(PARENT) != PARENT_SHA256:
        raise RuntimeError("exact EXP012 v4 parent notebook changed")
    notebook = json.loads(PARENT.read_text())
    cells = notebook["cells"]

    # The parent worker remains byte-equivalent in its P outputs. Diagnostic
    # arrays are returned only to a private cache for E's later exact replay.
    values = string_assignments(cell_source(cells[8]))
    patch = values["V17_PATCH"]
    patch = replace_once(
        patch,
        "diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0, fz_top=None)",
        "diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0, fz_top=None, _s0_idx=np.empty(0, np.int32), _s0_fz=np.empty(0, np.float64), _partial_scores=np.empty(0, np.float32))",
    )
    patch = replace_once(
        patch,
        "sc1[~ok] = -np.inf\n    n1 = min(PC_N1, int(ok.sum()))",
        "sc1[~ok] = -np.inf\n    diag['_partial_scores'] = sc1.astype(np.float32)\n    n1 = min(PC_N1, int(ok.sum()))",
    )
    patch = replace_once(
        patch,
        "fz = np.asarray(fz, np.float64); idx = np.asarray(idx)\n    keyc = {}",
        "fz = np.asarray(fz, np.float64); idx = np.asarray(idx)\n    diag['_s0_idx'] = idx.astype(np.int32)\n    diag['_s0_fz'] = fz.copy()\n    keyc = {}",
    )
    runtime_dir = EXP / "runtime"
    retrieval_source = (EXP / "casmi_exp013/retrieval.py").read_text()
    c8 = "\n".join(
        [
            f"V17_PATCH = {patch!r}",
            f"CORE = {values['CORE']!r}",
            f"RUNNER = {(runtime_dir / 'pc_runner.py').read_text()!r}",
            f"EXHAUSTIVE_RUNNER = {(runtime_dir / 'pc_exhaustive_runner.py').read_text()!r}",
            f"EXP013_RETRIEVAL = {retrieval_source!r}",
            "open('/kaggle/working/probe_core2.py', 'w').write(CORE + V17_PATCH)",
            "open('/kaggle/working/pc_runner.py', 'w').write(RUNNER)",
            "open('/kaggle/working/pc_exhaustive_runner.py', 'w').write(EXHAUSTIVE_RUNNER)",
            "open('/kaggle/working/exp013_retrieval.py', 'w').write(EXP013_RETRIEVAL)",
            "_pc_t0 = time.time()",
            "rr = subprocess.run([sys.executable, '/kaggle/working/pc_runner.py', V3CODE, V3MOD, POOL_DIR, PC_DIR, os.path.join(COMP, 'test.parquet'), '/kaggle/working/pc_lists.json', '/kaggle/working/exp013_s0_cache.npz', '/kaggle/working/exp013_s0_cache.json', '4'], capture_output=True, text=True, timeout=4 * 3600)",
            "print(rr.stdout[-5000:]); print(rr.stderr[-5000:])",
            "if rr.returncode != 0 or not os.path.exists('/kaggle/working/pc_lists.json') or not os.path.exists('/kaggle/working/exp013_s0_cache.json'):\n    raise RuntimeError(f'PubChem P-control channel failed: returncode={rr.returncode}')",
            "PC = json.load(open('/kaggle/working/pc_lists.json'))",
            "_pc_missing = sorted(set(map(str, EXP012_EXPECTED_IDS)) - set(PC))",
            "if _pc_missing:\n    raise RuntimeError(f'PubChem P-control incomplete: missing={_pc_missing[:10]}')",
            "EXP012_STAGE_RECEIPTS['pubchem_channel'] = {'expected': len(EXP012_EXPECTED_IDS), 'completed': len(PC), 'missing': len(_pc_missing), 'returncode': rr.returncode, 'elapsed_s': round(time.time()-_pc_t0, 3), 's0_cache_sha256': sha256('/kaggle/working/exp013_s0_cache.npz')} ",
            "print('pubchem P-control lists', len(PC), f'{time.time()-T0:.0f}s')",
        ]
    ) + "\n"
    set_source(cells[8], c8)

    c13 = cell_source(cells[13]) + AFTER_BASE
    set_source(cells[13], c13)

    c15 = FORWARD_SITE_REPAIR
    c15 = c15.replace("__FORWARD_WHEEL__", FORWARD_REPAIR_WHEEL)
    c15 = c15.replace("__FORWARD_SHA__", FORWARD_REPAIR_SHA256)
    c15 = c15.replace("__FORWARD_SOURCE__", FORWARD_REPAIR_SOURCE)
    c15 += "\n" + cell_source(cells[15])
    set_source(cells[15], c15)

    c19 = cell_source(cells[19])
    marker = "# EXP012 final full-output and component-health receipt."
    if marker not in c19:
        raise RuntimeError("parent final validation marker missing")
    c19 = c19[: c19.index(marker)]
    c19 += "\n" + (runtime_dir / "e_replay.py").read_text() + "\n"
    c19 += FINAL_VALIDATION.replace("__PARENT_SHA__", PARENT_SHA256).replace(
        "'elapsed_s': round(time.time() - T0, 3),",
        "'elapsed_s': round(time.time() - T0, 3), "
        "'forward_dependency_repair': EXP013_FORWARD_SITE_REPAIR,",
    )
    set_source(cells[19], c19)

    for cell in cells:
        if cell.get("cell_type") != "markdown":
            continue
        value = cell_source(cell)
        value = value.replace("EXP012", "EXP013")
        if cell is cells[0]:
            value += (
                "\n\nEXP013 adds one paired challenger only: exhaustive native full-fingerprint "
                "scoring inside the unchanged 10-ppm PubChem window, anchored to the parent's S0 calibration."
            )
        set_source(cell, value)

    notebook["metadata"].pop("exp012", None)
    notebook["metadata"]["exp013"] = {
        "parent_notebook_sha256": PARENT_SHA256,
        "arms": ["P-control", "E"],
        "scientific_change": "exhaustive full fingerprint retrieval in same 10ppm window",
        "test_only_override": False,
    }
    DEPLOY.mkdir(parents=True, exist_ok=True)
    notebook_path = DEPLOY / "exp013_exhaustive_pubchem.ipynb"
    notebook_path.write_text(json.dumps(notebook, indent=1) + "\n")

    code = "\n".join(cell_source(c) for c in cells if c.get("cell_type") == "code")
    required = [
        "PC_N1 = 5000", "POP_LAM, POP_UNION = 0.25, 200",
        "LIB_TAU, REL_TH = 0.9, 600.0", "ALPHA, KRR = 0.6, 3.0",
        "score_exhaustive_window", "submission_parent_control.csv",
        "P_CONTROL_SHA256", "EXP013_WEAK_IDS", "E_row_cap': None",
    ]
    missing = [token for token in required if token not in code]
    forbidden = ["EXP013_TEST_FORCE_WEAK", "SMOKE_N", "KAGGLE_IS_COMPETITION_RERUN"]
    present = [token for token in forbidden if token in code]
    if missing or present:
        raise RuntimeError(f"deployment contract failure missing={missing} forbidden={present}")

    metadata = json.loads((PARENT.parent / "kernel-metadata.json").read_text())
    metadata.update(
        {
            "id": "menoobedrosian/exp013-exhaustive-pubchem-paired-control",
            "title": "EXP013 exhaustive PubChem paired control",
            "code_file": notebook_path.name,
            "is_private": True,
            "enable_gpu": True,
            "enable_internet": False,
            "machine_shape": "NvidiaTeslaT4",
        }
    )
    metadata.pop("docker_image", None)
    if FORWARD_REPAIR_SOURCE not in metadata["dataset_sources"]:
        metadata["dataset_sources"].append(FORWARD_REPAIR_SOURCE)
    metadata_path = DEPLOY / "kernel-metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
    result = {
        "parent_notebook": str(PARENT),
        "parent_notebook_sha256": PARENT_SHA256,
        "notebook": str(notebook_path),
        "notebook_sha256": digest(notebook_path),
        "metadata_sha256": digest(metadata_path),
        "runtime_sources": {
            path.name: digest(path)
            for path in sorted(runtime_dir.glob("*.py"))
        },
        "retrieval_source_sha256": digest(EXP / "casmi_exp013/retrieval.py"),
        "forward_dependency_repair": {
            "source": FORWARD_REPAIR_SOURCE,
            "wheel": FORWARD_REPAIR_WHEEL,
            "wheel_sha256": FORWARD_REPAIR_SHA256,
            "rdkit": "2025.03.6",
            "python_abi": "cp313",
        },
    }
    manifest = EXP / "manifests/deployment_build.json"
    manifest.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
