"""Build the pinned EXP012 v29 notebook with deployment-only integrity repairs."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp012"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")
SOURCE = PRIVATE / "sources/wangpenghua/casmi26-v29-fusion-pop-glmh.ipynb"
DEPLOY = PRIVATE / "deployment/v29"
EXPECTED_SOURCE_SHA256 = "092249f5be321e64c418332accc0c2ace6e7721d7e9c566ef47072375ef0237f"
DATASETS = [
    "casmi26-fp-models-v2",
    "casmi26-pubchem-popularity-prior",
    "casmi26-ranker-features",
    "casmi26-simulated-ranker-rows",
    "casmi26-fpnet-full1",
    "casmi26-glacier",
    "casmi26-iceberg",
    "casmi26-pubchem-tier",
    "casmi26-v2-pool",
    "casmi26-v3-models",
    "casmi26-v4b-models",
    "chebi-lipidmaps-casmi26",
    "coconut-casmi26-candidates",
    "rdkit-2026-3-3-wheel",
]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def source(cell: dict) -> str:
    value = cell.get("source", "")
    return "".join(value) if isinstance(value, list) else value


def set_source(cell: dict, value: str) -> None:
    is_code = cell["cell_type"] == "code"
    ast.parse(value) if is_code else None
    cell["source"] = value
    if is_code:
        cell["outputs"] = []
        cell["execution_count"] = None
    else:
        cell.pop("outputs", None)
        cell.pop("execution_count", None)


def replace_once(text: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"expected one source match, found {count}: {old[:100]!r}")
    return text.replace(old, new)


SETUP_PATCH = r'''
# EXP012 deployment integrity layer. Scientific constants and ranking code above are unchanged.
from pathlib import Path as _Path
_INPUT_ROOT = _Path(os.environ.get('EXP012_INPUT_ROOT', '/kaggle/input')).resolve()
_DATASET_NAMES = __EXP012_DATASETS__
_EXPECTED_ASSETS = __EXP012_EXPECTED_ASSETS__

def _dataset_root(name):
    direct = _INPUT_ROOT / name
    candidates = [direct] if direct.is_dir() else [p for p in _INPUT_ROOT.glob(f'**/{name}') if p.is_dir()]
    candidates = sorted(set(p.resolve() for p in candidates))
    if len(candidates) != 1:
        raise RuntimeError(f'EXP012 expected exactly one mounted {name!r} dataset, found {candidates}')
    return candidates[0]

DATASET_ROOTS = {name: _dataset_root(name) for name in _DATASET_NAMES}
_competition_candidates = sorted(set(
    _file.parent.resolve() for _file in _INPUT_ROOT.rglob('test.parquet')
    if all((_file.parent / _name).is_file() for _name in
           ('train.parquet', 'test.parquet', 'sample_submission.csv'))
))
if len(_competition_candidates) != 1:
    raise RuntimeError(f'EXP012 expected one competition directory with the required file triple, found {_competition_candidates}')
COMPETITION_ROOT = _competition_candidates[0]
EXP012_ASSET_FILES = []
for _dataset, _relative, _bytes, _expected_hash in _EXPECTED_ASSETS:
    _path = DATASET_ROOTS[_dataset] / _relative
    if not _path.is_file() or _path.stat().st_size != _bytes:
        raise RuntimeError(f'EXP012 mounted asset size/path mismatch: {_path}')
    _h = hashlib.sha256()
    with open(_path, 'rb') as _stream:
        for _block in iter(lambda: _stream.read(1 << 23), b''):
            _h.update(_block)
    _actual_hash = _h.hexdigest()
    if _actual_hash != _expected_hash:
        raise RuntimeError(f'EXP012 mounted asset hash mismatch: {_path}')
    EXP012_ASSET_FILES.append({'dataset': _dataset, 'path': _relative, 'bytes': _bytes, 'sha256': _actual_hash})
print('EXP012 verified mounted assets', len(EXP012_ASSET_FILES), sum(row['bytes'] for row in EXP012_ASSET_FILES))
_FIND_ROUTE = {
    'pc_lsid.npy': 'casmi26-pubchem-popularity-prior',
    'pool_lsid.npy': 'casmi26-pubchem-popularity-prior',
    'pool_lpmid.npy': 'casmi26-pubchem-popularity-prior',
    'casmi26-v4b-models': 'casmi26-v4b-models',
    'casmi26-v3-models': 'casmi26-v3-models',
    'pool_meta.parquet': 'casmi26-v2-pool',
    'pc_smiles.npy': 'casmi26-pubchem-tier',
    'test.parquet': '__competition__',
    'casmi26-iceberg': 'casmi26-iceberg',
    'casmi26-glacier': 'casmi26-glacier',
}

def _route(pattern):
    for token, dataset in _FIND_ROUTE.items():
        if token in pattern:
            return dataset
    raise RuntimeError(f'EXP012 has no declared dataset route for {pattern!r}')

def find(pattern):
    dataset = _route(pattern)
    root = COMPETITION_ROOT if dataset == '__competition__' else DATASET_ROOTS[dataset]
    leaf = pattern.split('/**/')[-1]
    hits = sorted(p for p in root.glob(f'**/{leaf}') if p.is_file())
    if len(hits) != 1:
        raise RuntimeError(f'EXP012 expected exactly one {pattern!r} in {root}, found {hits}')
    return str(hits[0])

for _thread_var in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS',
                    'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[_thread_var] = '8'
EXP012_STAGE_RECEIPTS = {}
'''


FULL_INPUT_CELL = r'''# EXP012: one uniform, order-invariant dynamic path for visible rehearsal and hidden scoring.
import pandas as pd, shutil
VALIDATION_MODE = False
assert not VALIDATION_MODE
_source_comp = _Path(COMP).resolve()
_source_te = pd.read_parquet(_source_comp / 'test.parquet')
if _source_te.spectrum_id.duplicated().any():
    raise RuntimeError('duplicate spectrum_id in mounted test interface')
_te = _source_te.sort_values(['molecule_id', 'spectrum_id'], kind='mergesort').reset_index(drop=True)
EXP012_INPUT_ORDER_CHANGED = not _te[['molecule_id', 'spectrum_id']].equals(
    _source_te[['molecule_id', 'spectrum_id']].reset_index(drop=True))
_sample = pd.read_csv(_source_comp / 'sample_submission.csv')
EXP012_EXPECTED_IDS = list(_sample.molecule_id)
if not EXP012_EXPECTED_IDS or len(EXP012_EXPECTED_IDS) != len(set(EXP012_EXPECTED_IDS)):
    raise RuntimeError('empty or duplicate molecule IDs in sample submission')
if set(EXP012_EXPECTED_IDS) != set(_te.molecule_id):
    raise RuntimeError('test/sample molecule IDs differ')
_canonical_comp = _Path('/kaggle/working/exp012_competition')
_canonical_comp.mkdir(parents=True, exist_ok=False)
_te.to_parquet(_canonical_comp / 'test.parquet', index=False)
shutil.copyfile(_source_comp / 'sample_submission.csv', _canonical_comp / 'sample_submission.csv')
os.symlink(str(_source_comp / 'train.parquet'), str(_canonical_comp / 'train.parquet'))
COMP = str(_canonical_comp)
print('EXP012 full-input mode', len(EXP012_EXPECTED_IDS), 'molecules', len(_te), 'spectra', '| COMP', COMP,
      '| source order canonicalized', EXP012_INPUT_ORDER_CHANGED, '| ICE_BUDGET', ICE_BUDGET)
'''


FINAL_VALIDATION = r'''

# EXP012 final full-output and component-health receipt.
from rdkit import Chem as _ValidateChem
_expected = list(pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id)
if list(fs.molecule_id if 'fs' in globals() else sub.molecule_id) != _expected:
    raise RuntimeError('final output molecule order differs from sample submission')
_final = pd.read_csv('submission.csv')
if list(_final.columns) != ['molecule_id', 'smiles'] or list(_final.molecule_id) != _expected:
    raise RuntimeError('submission schema or molecule IDs differ from the interface contract')
_invalid, _raw_dupes, _identity_dupes, _lengths = [], [], [], []
for _row in _final.itertuples(index=False):
    _smiles = [x for x in str(_row.smiles).split(';') if x]
    _lengths.append(len(_smiles))
    if not 1 <= len(_smiles) <= 25:
        raise RuntimeError(f'invalid output length for {_row.molecule_id}: {len(_smiles)}')
    if len(set(_smiles)) != len(_smiles):
        _raw_dupes.append(str(_row.molecule_id))
    _keys = []
    for _s in _smiles:
        _m = _ValidateChem.MolFromSmiles(_s)
        if _m is None:
            _invalid.append((str(_row.molecule_id), _s))
            continue
        _keys.append(chem.score_key(_s) or _s)
    if len(set(_keys)) != len(_keys):
        _identity_dupes.append(str(_row.molecule_id))
if _invalid or _raw_dupes or _identity_dupes:
    raise RuntimeError(f'invalid final structures: invalid={_invalid[:3]} raw_dupes={_raw_dupes[:3]} identity_dupes={_identity_dupes[:3]}')

_receipt = {
    'experiment': 'EXP012',
    'arm': 'P',
    'source_sha256': '__SOURCE_SHA__',
    'full_input_mode': True,
    'validation_mode': False,
    'input': {'molecules': len(EXP012_EXPECTED_IDS), 'spectra': len(_te),
              'source_order_canonicalized': EXP012_INPUT_ORDER_CHANGED,
              'canonical_test_sha256': sha256(os.path.join(COMP, 'test.parquet')),
              'molecule_ids_sha256': hashlib.sha256(json.dumps(EXP012_EXPECTED_IDS, separators=(',', ':')).encode()).hexdigest()},
    'stages': EXP012_STAGE_RECEIPTS,
    'output': {'rows': len(_final), 'min_identities': min(_lengths), 'max_identities': max(_lengths),
               'submission_sha256': sha256('submission.csv')},
    'scientific_constants': {'top_n': TOPN, 'pubchem_pass1': 5000, 'popularity_weight': POP_LAM,
        'popularity_union': POP_UNION, 'pool_popularity_weight': POOLPOP_MU, 'library_gate': LIB_TAU,
        'relative_gate': REL_TH, 'slots_aggressive': SLOTS_AGG, 'slots_gentle': SLOTS_GENTLE,
        'fusion_alpha': ALPHA, 'fusion_k': KRR, 'iceberg_weight': ICE_LAM, 'glacier_weight': GL_LAM,
        'iceberg_budget_s': ICE_BUDGET, 'glacier_budget_s': GL_BUDGET, 'glacier_hplus_only': True},
    'runtime': {'main_rdkit': rdkit.__version__, 'gpu': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                'elapsed_s': round(time.time() - T0, 3)},
    'assets': {'files': len(EXP012_ASSET_FILES), 'bytes': sum(row['bytes'] for row in EXP012_ASSET_FILES),
               'manifest_sha256': hashlib.sha256(json.dumps(EXP012_ASSET_FILES, sort_keys=True, separators=(',', ':')).encode()).hexdigest()},
}
json.dump(_receipt, open('exp012_receipt.json', 'w'), indent=2, sort_keys=True)
print('EXP012 validated receipt', json.dumps(_receipt, indent=2)[:6000])
'''


def semantic_contract(notebook: dict, notebook_sha: str) -> dict:
    code = "\n".join(source(cell) for cell in notebook["cells"] if cell["cell_type"] == "code")
    required = {
        "top_n": "TOPN, ICE_LAM, ICE_BUDGET, ICE_PC = 60, 1.0, 5400, True",
        "pubchem_pass1": "PC_N1 = 5000",
        "popularity": "POP_LAM, POP_UNION = 0.25, 200",
        "pool_popularity": "POOLPOP_MU = 0.15",
        "library_relative_gates": "LIB_TAU, REL_TH = 0.9, 600.0",
        "slots": "SLOTS_AGG, SLOTS_GENTLE = [2, 4, 6, 8, 10], [4, 8, 12, 16, 20]",
        "fusion": "ALPHA, KRR = 0.6, 3.0",
        "glacier": "GL_SCORES, gl_stats, GL_LAM, GL_BUDGET = {}, dict(molecules=0, changed_vs_ice_top25=0, changed_vs_ice_top1=0), 1.0, 4000",
        "glacier_hplus": "s.get('adduct') == '[M+H]+'",
        "main_fpnet_branch": "bank = fpnet.ModelBank([_FULL[0] if _FULL else os.path.join(V4MOD, 'fpnet_0.pt')], device=dev)",
    }
    absent = [name for name, snippet in required.items() if snippet not in code]
    if absent:
        raise RuntimeError(f"patched notebook violates semantic contract: {absent}")
    forbidden = ["SMOKE_N", "KAGGLE_IS_COMPETITION_RERUN", "654e030e4173780e945252b4a5adf70b"]
    present = [token for token in forbidden if token in code]
    if present:
        raise RuntimeError(f"deployed notebook retains smoke-only controls: {present}")
    return {
        "experiment": "exp012",
        "arm": "P",
        "source_sha256": EXPECTED_SOURCE_SHA256,
        "deployed_notebook_sha256": notebook_sha,
        "required_source_snippets": required,
        "forbidden_deployment_tokens_absent": forbidden,
        "scientific_change": False,
        "deployment_changes": [
            "unambiguous declared-dataset path resolution",
            "full dynamic input for every execution",
            "stable molecule_id/spectrum_id interface ordering before any component read",
            "eight-worker/thread caps",
            "fatal subprocess and empty-stage health gates",
            "completion metadata validation for ICEBERG and GLACIER",
            "strict final schema, parseability, raw and normalized identity validation",
        ],
    }


def main() -> None:
    if digest(SOURCE) != EXPECTED_SOURCE_SHA256:
        raise RuntimeError("pinned primary source bytes changed")
    notebook = json.loads(SOURCE.read_text())
    cells = notebook["cells"]
    for cell in cells:
        if cell.get("cell_type") != "markdown":
            continue
        value = source(cell)
        value = value.replace(
            "2. **Save Version** runs a 12-molecule smoke test on the placeholder test file, which takes about 20 minutes.\n"
            "3. **Submit** reruns everything on the hidden test, which takes about 4–5 hours on Kaggle.",
            "2. **Save Version** runs the complete mounted interface with the same scientific path used for scoring.\n"
            "3. **Submit** reruns that same complete path on the hidden test, which takes about 4–5 hours on Kaggle.",
        )
        value = value.replace(
            "## 2. Commit switch\n\nWhen the visible placeholder test is detected, the notebook runs only 12 molecules "
            "with a short ICEBERG budget, so saving a version is quick. The scoring rerun on the hidden test runs "
            "everything. Nothing else depends on this switch.",
            "## 2. Uniform full-input execution\n\nEXP012 removes the visible-test fingerprint switch. Every execution runs all "
            "molecules in the mounted interface with the same simulator budgets and scientific path.",
        )
        set_source(cell, value)

    c2 = source(cells[2])
    start = c2.index("def find(pattern):")
    end = c2.index("def sha256(path", start)
    asset_runtime = json.loads((EXP / "manifests/asset_runtime.json").read_text())
    expected_assets = []
    for item in asset_runtime["files"]:
        relative = Path(item["path"]).relative_to(PRIVATE / "assets")
        expected_assets.append((relative.parts[0], str(Path(*relative.parts[1:])), int(item["bytes"]), item["sha256"]))
    setup = (SETUP_PATCH.replace("__EXP012_DATASETS__", repr(DATASETS))
             .replace("__EXP012_EXPECTED_ASSETS__", repr(expected_assets))) + "\n"
    c2 = c2[:start] + setup + c2[end:]
    c2 = replace_once(
        c2,
        "whl = [w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w]",
        "whl = [str(w) for w in DATASET_ROOTS['rdkit-2026-3-3-wheel'].glob('rdkit-*.whl') if tag in w.name]\nassert len(whl) == 1, whl",
    )
    c2 = replace_once(c2, "import rdkit; print('rdkit', rdkit.__version__)",
                      "import rdkit; print('rdkit', rdkit.__version__)\nassert rdkit.__version__ == '2026.03.3', rdkit.__version__")
    set_source(cells[2], c2)
    set_source(cells[4], FULL_INPUT_CELL)

    c6 = source(cells[6])
    c6 = replace_once(c6, "workers=os.cpu_count(), w_pv=0.88)", "workers=min(8, os.cpu_count() or 1), w_pv=0.88)")
    old = """ENG = {}
try:
    _t0 = time.time()
    rr = subprocess.run([sys.executable, os.path.join(ENG_DIR, 'eng_runner.py'), os.path.join(COMP, 'test.parquet'),
                         os.path.join(COMP, 'train.parquet'), os.path.join(COMP, 'sample_submission.csv'),
                         '/kaggle/working/eng_lists.json'], capture_output=True, text=True, timeout=4 * 3600, cwd=ENG_DIR)
    print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
    ENG = json.load(open('/kaggle/working/eng_lists.json'))
    print('engine lists', len(ENG), f'{time.time()-_t0:.0f}s')
except Exception as e:
    print('ENGINE FAILED -> v4g lists kept:', repr(e))
"""
    new = """_t0 = time.time()
rr = subprocess.run([sys.executable, os.path.join(ENG_DIR, 'eng_runner.py'), os.path.join(COMP, 'test.parquet'),
                     os.path.join(COMP, 'train.parquet'), os.path.join(COMP, 'sample_submission.csv'),
                     '/kaggle/working/eng_lists.json'], capture_output=True, text=True, timeout=4 * 3600, cwd=ENG_DIR)
print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
if rr.returncode != 0 or not os.path.exists('/kaggle/working/eng_lists.json'):
    raise RuntimeError(f'engine 2 failed: returncode={rr.returncode}')
ENG = json.load(open('/kaggle/working/eng_lists.json'))
_eng_missing = sorted(set(map(str, EXP012_EXPECTED_IDS)) - set(ENG))
_eng_empty = sorted(k for k, v in ENG.items() if not v.get('smiles'))
if _eng_missing or _eng_empty:
    raise RuntimeError(f'engine 2 incomplete: missing={_eng_missing[:10]} empty={_eng_empty[:10]}')
EXP012_STAGE_RECEIPTS['second_engine'] = {'expected': len(EXP012_EXPECTED_IDS), 'completed': len(ENG),
    'empty': len(_eng_empty), 'returncode': rr.returncode, 'elapsed_s': round(time.time()-_t0, 3)}
print('engine lists', len(ENG), f'{time.time()-_t0:.0f}s')
"""
    set_source(cells[6], replace_once(c6, old, new))

    c8 = source(cells[8])
    old = """PC = {}
try:
    rr = subprocess.run([sys.executable, '/kaggle/working/pc_runner.py', V3CODE, V3MOD, POOL_DIR, PC_DIR,
                         os.path.join(COMP, 'test.parquet'), '/kaggle/working/pc_lists.json', '4'],
                        capture_output=True, text=True, timeout=4 * 3600)
    print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
    PC = json.load(open('/kaggle/working/pc_lists.json'))
except Exception as e:
    print('PUBCHEM CHANNEL FAILED -> base lists only:', repr(e))
print('pubchem lists', len(PC), f'{time.time()-T0:.0f}s')"""
    new = """_pc_t0 = time.time()
rr = subprocess.run([sys.executable, '/kaggle/working/pc_runner.py', V3CODE, V3MOD, POOL_DIR, PC_DIR,
                     os.path.join(COMP, 'test.parquet'), '/kaggle/working/pc_lists.json', '4'],
                    capture_output=True, text=True, timeout=4 * 3600)
print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
if rr.returncode != 0 or not os.path.exists('/kaggle/working/pc_lists.json'):
    raise RuntimeError(f'PubChem channel failed: returncode={rr.returncode}')
PC = json.load(open('/kaggle/working/pc_lists.json'))
_pc_missing = sorted(set(map(str, EXP012_EXPECTED_IDS)) - set(PC))
if _pc_missing:
    raise RuntimeError(f'PubChem channel incomplete: missing={_pc_missing[:10]}')
EXP012_STAGE_RECEIPTS['pubchem_channel'] = {'expected': len(EXP012_EXPECTED_IDS), 'completed': len(PC),
    'missing': len(_pc_missing), 'returncode': rr.returncode, 'elapsed_s': round(time.time()-_pc_t0, 3)}
print('pubchem lists', len(PC), f'{time.time()-T0:.0f}s')"""
    set_source(cells[8], replace_once(c8, old, new))

    c13 = source(cells[13])
    c13 = replace_once(c13, "print('poolpop failed', mid, repr(e))", "raise RuntimeError(f'pool popularity failed for {mid}: {e!r}')")
    c13 += """
if n_err:
    raise RuntimeError(f'main engine had {n_err} unexpected molecule failures')
_base_empty = [str(m) for m, value in BASE.items() if not value[0]]
EXP012_STAGE_RECEIPTS['main_engine_and_ranker'] = {'expected': len(EXP012_EXPECTED_IDS), 'attempted': len(BASE),
    'completed': len(BASE)-len(_base_empty), 'unsupported': len(_base_empty), 'errors': n_err}
EXP012_STAGE_RECEIPTS['public_popularity'] = {'pool_rows': int(len(POOL_POP)), 'reranked_molecules': int(n_pp),
    'weight': POOLPOP_MU}
"""
    set_source(cells[13], c13)

    c15 = source(cells[15])
    c15 = replace_once(c15, "except Exception as e:\n    print('ICE FAILED -> ranker order kept:', repr(e))", "except Exception as e:\n    raise RuntimeError(f'ICEBERG required stage failed: {e!r}')")
    c15 = replace_once(c15, "except Exception as e:\n    GL_SCORES = {}\n    print('GL FAILED -> v4g behaviour (ICE only):', repr(e))", "except Exception as e:\n    raise RuntimeError(f'GLACIER required stage failed: {e!r}')")
    marker = "def gl_of(m):\n"
    health = """def _require_forward_health(stage, meta_path, scores, expected_items):
    if not os.path.exists(meta_path):
        raise RuntimeError(f'{stage} completion metadata is missing')
    meta = json.load(open(meta_path))
    status = str(meta.get('status', '')).lower()
    errors = meta.get('errors') or []
    unsupported = [message for message in errors if str(message).startswith('smiles rejected')]
    unexpected = [message for message in errors if message not in unsupported]
    if status != 'ok' or unexpected:
        raise RuntimeError(f'{stage} unhealthy metadata: {meta}')
    attempted = sum(len(it.get('cands', [])) for it in expected_items)
    completed = sum(v is not None for row in scores.values() if isinstance(row, dict) for v in row.values())
    if attempted and completed == 0:
        raise RuntimeError(f'{stage} returned all-null scores with successful process status')
    if int(meta.get('n_mols_scored', 0)) < int(meta.get('n_mols_covered', 0)):
        raise RuntimeError(f'{stage} did not score every covered molecule: {meta}')
    for attempted_key, completed_key in (('n_jobs', 'n_done'), ('jobs_total', 'jobs_completed'),
                                         ('expected', 'completed'), ('attempted', 'completed')):
        if attempted_key in meta and completed_key in meta and int(meta[completed_key]) < int(meta[attempted_key]):
            raise RuntimeError(f'{stage} metadata reports incomplete work: {meta}')
    receipt = {'status': meta.get('status'), 'input_molecules': len(expected_items), 'attempted_candidates': attempted,
               'non_null_scores': completed, 'unsupported_smiles': len(unsupported), 'meta': meta}
    EXP012_STAGE_RECEIPTS[stage] = receipt
    return receipt

_require_forward_health('iceberg', '/kaggle/working/ice_work/ice_out.json.meta.json', ICE_SCORES, items)
_require_forward_health('glacier_hplus', '/kaggle/working/gl_work/gl_out.json.meta.json', GL_SCORES, gl_items)

"""
    c15 = replace_once(c15, marker, health + marker)
    set_source(cells[15], c15)

    c17 = source(cells[17])
    c17 += "\nEXP012_STAGE_RECEIPTS['gated_merge'] = {'expected': len(EXP012_EXPECTED_IDS), 'completed': len(sub), 'stats': stats}\n"
    set_source(cells[17], c17)

    c19 = source(cells[19])
    c19 = replace_once(c19, "if ENG:\n", "if not ENG:\n    raise RuntimeError('second engine is required but empty before final fusion')\nif ENG:\n")
    c19 += FINAL_VALIDATION.replace("__SOURCE_SHA__", EXPECTED_SOURCE_SHA256)
    set_source(cells[19], c19)

    notebook["metadata"]["exp012"] = {
        "source_sha256": EXPECTED_SOURCE_SHA256,
        "scientific_settings_preserved": True,
        "full_input_only": True,
    }
    DEPLOY.mkdir(parents=True, exist_ok=True)
    notebook_path = DEPLOY / "exp012_v29_public_reproduction.ipynb"
    notebook_path.write_text(json.dumps(notebook, indent=1) + "\n")
    notebook_sha = digest(notebook_path)
    contract = semantic_contract(notebook, notebook_sha)
    (EXP / "manifests/semantic_contract.json").write_text(json.dumps(contract, indent=2, sort_keys=True) + "\n")

    metadata = json.loads((SOURCE.parent / "kernel-metadata.json").read_text())
    metadata.pop("id_no", None)
    metadata.pop("docker_image", None)
    metadata.update({
        "id": "menoobedrosian/exp012-v29-public-reproduction",
        "title": "EXP012 v29 public reproduction",
        "code_file": notebook_path.name,
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": False,
        "competition_sources": ["enveda-CASMI26-molecule-id-mass-spectra"],
    })
    (DEPLOY / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    patch_receipt = {
        "source_path": str(SOURCE),
        "source_sha256": EXPECTED_SOURCE_SHA256,
        "notebook_path": str(notebook_path),
        "notebook_sha256": notebook_sha,
        "metadata_sha256": digest(DEPLOY / "kernel-metadata.json"),
        "semantic_contract_sha256": digest(EXP / "manifests/semantic_contract.json"),
    }
    (EXP / "manifests/deployment_build.json").write_text(json.dumps(patch_receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps(patch_receipt, indent=2))


if __name__ == "__main__":
    main()
