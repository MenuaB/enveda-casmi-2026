"""EXP024 Part A: build B0, a faithful reproduction of ahmedberatozer/casmi26-v22-n1-challenger with packaging-only deviations.

Source (untrusted, read as data, hash-pinned): ahmedberatozer/casmi26-v22-n1-challenger (public .463 per the brief).
Every deviation below is a packaging change; the scientific code (engines, PubChem channel, ICEBERG / GLACIER, N1, E006, v7c, E2R2) is the source's text.

  D1  setup cell: integrity layer (mounted-asset size + sha256 verification against a pinned manifest, fail closed), thread caps, `display` shim,
      find() resolution log
  D2  E004 preflight cell (asserts Python 3.12, a T4 and the Kaggle mount path) replaced by a recording-only preflight
  D3  the commit switch (12-molecule smoke when the visible fixture is detected) replaced by EXP012/013 uniform full-input execution:
      canonical input order, IS_RERUN fixed True (the source's hidden-rerun behaviour), plus the library-independent visible-fixture fast path
      (copies a pre-made output on the visible fixture; a commit-time forward-model environment smoke runs the source's own site preparation)
  D4  engine 2 / PubChem channel / pool-popularity stages: the source's try/except-and-continue becomes raise-on-failure with per-stage receipts;
      engine 2's log must show the ChEBI/LIPID MAPS and PubChemLite additions (the source silently skips PubChemLite on any error)
  D5  final receipt cell (output validation, stage coverage, N1 / E2R2 / v7c health), optional EXP024_DUMP stage dump for local replay
  D6  every code cell after the guard runs under `if not EXP017_FAST_COMMIT:` (AST-verified, exec fallback for cells where indentation changes a string)

    build_b0.py bootstrap --visible-csv X.csv --out DIR     notebook + fixture dataset (placeholder fixture)
    build_b0.py final     --visible-csv X.csv --out DIR     the notebook that runs on Kaggle
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms as A  # noqa: E402
D24 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024")
D17 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017")
SRC_NB = D24 / "sources/ahmedberatozer__latest/casmi26-v22-n1-challenger.ipynb"
SRC_SHA = "6ed28d3c353cc0d5703ec5c1df3c68a66ff9777c2e59bcd3737ded2a9aa49466"
R_NB = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/package/r_final/kaggle/exp019_r.ipynb")
R_SHA = "b55c2228735a6a1c378c4aa5d4be9112cc7cdff33d66e64537f55ffcdf4f2f75"
FASTPATH = REPO / "experiments/exp014/fastpath.py"
EXPECTED_FIXTURE = {
    "source_test_sha256": "2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0",
    "source_sample_sha256": "34c45718efeb03b9d130c7f1ed5a1a72f92c8818479a49d5feef08b5a9f18e04",
    "content_sha256": "9a7502056c82d06356a7f39a8b3b02aeee279a6984a32313ed4c327bc2108e35",
    "molecule_ids_sha256": "3fb6612fa6af13dfbaba24fe05f705b86627ec3451a17130ef53a44d5328a04c",
}
FLAG = "EXP017_FAST_COMMIT"
MIRROR_LOCAL = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2")
MIRROR_CKPT_SHA = "7dbf47c4a1839a8e275b45b4a6fdc24840ecaeed038767b9ed5443344d0090b4"
ARMS = {  # logic = what the final overlay does; lam = the Mirror weight; passes = extra overlay passes of the local multi-arm notebook
    "B0": dict(logic="B0", lam=1.0, slug="b0", mirror=False),
    "B1": dict(logic="B1", lam=1.0, slug="b1", mirror=True),
    "B2": dict(logic="B2", lam=1.0, slug="b2", mirror=True),
    "B1W05": dict(logic="B1", lam=0.5, slug="b1w05", mirror=True),
    "B1W20": dict(logic="B1", lam=2.0, slug="b1w20", mirror=True),
    "BX": dict(logic="B0", lam=1.0, slug="bx", mirror=True, bx=True),
}
BX_PASSES = [("B1", "B1", 1.0), ("B2", "B2", 1.0), ("B1W05", "B1", 0.5), ("B1W20", "B1", 2.0)]

# logical dataset -> mount name (the private copies keep the file names the source looks up by name)
MOUNTS = {
    "casmi26-fp-models-v2": "casmi26-fp-models-v2",
    "casmi26-pubchem-popularity-prior": "exp013-pinned-popularity-prior-v1",
    "casmi26-ranker-features": "casmi26-ranker-features",
    "casmi26-simulated-ranker-rows": "casmi26-simulated-ranker-rows",
    "casmi26-fpnet-full1": "casmi26-fpnet-full1",
    "casmi26-glacier": "casmi26-glacier",
    "casmi26-iceberg": "casmi26-iceberg",
    "casmi26-pubchem-tier": "casmi26-pubchem-tier",
    "casmi26-v2-pool": "casmi26-v2-pool",
    "casmi26-v3-models": "casmi26-v3-models",
    "casmi26-v4b-models": "casmi26-v4b-models",
    "casmi-chebi-lmsd-structures": "exp024-chebi-lmsd-v1",
    "casmi26-pubchemlite-cc0-candidate-fingerprints": "exp024-pubchemlite-cc0-v1",
    "coconut-casmi26-candidates": "coconut-casmi26-candidates",
    "rdkit-2026-3-3-wheel": "rdkit-2026-3-3-wheel",
}
POP_FILES = {"MANIFEST.json", "pc_lsid.npy", "pc_lpmid.npy", "pool_lsid.npy", "pool_lpmid.npy"}
DATASET_SOURCES = [
    "prvsiyan/casmi26-fp-models-v2", "menoobedrosian/exp013-pinned-popularity-prior-v1", "prvsiyan/casmi26-ranker-features",
    "megayak/casmi26-simulated-ranker-rows", "ahmedberatozer/casmi26-fpnet-full1", "ahmedberatozer/casmi26-glacier",
    "ahmedberatozer/casmi26-iceberg", "ahmedberatozer/casmi26-pubchem-tier", "ahmedberatozer/casmi26-v2-pool",
    "ahmedberatozer/casmi26-v3-models", "ahmedberatozer/casmi26-v4b-models", "menoobedrosian/exp024-chebi-lmsd-v1",
    "menoobedrosian/exp024-pubchemlite-cc0-v1", "prvsiyan/coconut-casmi26-candidates", "metric/rdkit-2026-3-3-wheel",
    "menoobedrosian/exp013-rdkit-2025-3-6-cp313",
]


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 23), b""):
            h.update(block)
    return h.hexdigest()


def src(cell: dict) -> str:
    return "".join(cell["source"])


def code_cell(text: str) -> dict:
    ast.parse(text)
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": text}


def md_cell(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text}


def replace_once(text: str, old: str, new: str, what: str) -> str:
    n = text.count(old)
    if n != 1:
        raise RuntimeError(f"{what}: expected exactly one anchor match, got {n}: {old[:90]!r}")
    return text.replace(old, new)


def expected_assets() -> list[tuple]:
    """(mount name, relative path, bytes, sha256) for every file the pipeline can read: R's verified table for the datasets shared with R,
    freshly hashed local copies for the two new ones."""
    rnb = json.loads(R_NB.read_text())
    text = src(rnb["cells"][2])
    m = re.search(r"^_EXPECTED_ASSETS = (\[.*\])$", text, re.M)
    rows = ast.literal_eval(m.group(1))
    out = []
    for dataset, rel, nbytes, h in rows:
        if dataset == "chebi-lipidmaps-casmi26":
            continue  # replaced by sergiomalv's snapshot in the source
        if dataset == "casmi26-pubchem-popularity-prior" and rel not in POP_FILES:
            continue  # the pipeline reads only the four arrays (+ the manifest) of the popularity dataset
        out.append((dataset, rel, int(nbytes), h))
    for logical, folder in (("casmi-chebi-lmsd-structures", "exp024-chebi-lmsd-v1"), ("casmi26-pubchemlite-cc0-candidate-fingerprints", "exp024-pubchemlite-cc0-v1")):
        root = D24 / "assets" / folder
        for p in sorted(root.iterdir()):
            if p.name in ("dataset-metadata.json", "MANIFEST.json"):
                continue
            out.append((logical, p.name, p.stat().st_size, digest(p)))
    return out


# ----------------------------------------------------------------------------------------------------------- cells ---
def integrity_layer(assets: list[tuple]) -> str:
    return f'''
# ---- EXP024 deployment integrity layer (D1). Scientific constants and ranking code are the source's. ------------------------
from pathlib import Path as _Path
_INPUT_ROOT = _Path(os.environ.get('EXP012_INPUT_ROOT', '/kaggle/input')).resolve()
_DATASET_MOUNTS = {json.dumps(MOUNTS)}
_EXPECTED_ASSETS = {assets!r}

def _dataset_root(name):
    mount_name = _DATASET_MOUNTS[name]
    direct = _INPUT_ROOT / mount_name
    candidates = [direct] if direct.is_dir() else [p for p in _INPUT_ROOT.glob(f'**/{{mount_name}}') if p.is_dir()]
    candidates = sorted(set(p.resolve() for p in candidates))
    if len(candidates) != 1:
        raise RuntimeError(f'EXP024 expected exactly one mounted {{name!r}} dataset ({{mount_name}}), found {{candidates}}')
    return candidates[0]

DATASET_ROOTS = {{name: _dataset_root(name) for name in _DATASET_MOUNTS}}
_competition_candidates = sorted(set(
    _file.parent.resolve() for _file in _INPUT_ROOT.rglob('test.parquet')
    if all((_file.parent / _name).is_file() for _name in ('train.parquet', 'test.parquet', 'sample_submission.csv'))
))
if len(_competition_candidates) != 1:
    raise RuntimeError(f'EXP024 expected one competition directory with the required file triple, found {{_competition_candidates}}')
COMPETITION_ROOT = _competition_candidates[0]
EXP012_ASSET_FILES = []
for _dataset, _relative, _bytes, _expected_hash in _EXPECTED_ASSETS:
    _path = DATASET_ROOTS[_dataset] / _relative
    if not _path.is_file() or _path.stat().st_size != _bytes:
        raise RuntimeError(f'EXP024 mounted asset size/path mismatch: {{_path}}')
    _h = hashlib.sha256()
    with open(_path, 'rb') as _stream:
        for _block in iter(lambda: _stream.read(1 << 23), b''):
            _h.update(_block)
    _actual_hash = _h.hexdigest()
    if _actual_hash != _expected_hash:
        raise RuntimeError(f'EXP024 mounted asset hash mismatch: {{_path}}')
    EXP012_ASSET_FILES.append({{'dataset': _dataset, 'path': _relative, 'bytes': _bytes, 'sha256': _actual_hash}})
print('EXP024 verified mounted assets', len(EXP012_ASSET_FILES), sum(row['bytes'] for row in EXP012_ASSET_FILES), f'{{time.time()-T0:.0f}}s')
for _thread_var in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[_thread_var] = '8'
EXP012_STAGE_RECEIPTS = {{}}
try:
    display
except NameError:                        # a plain-script rehearsal has no IPython display()
    def display(*_a, **_k):
        pass
_find_source = find
EXP024_FIND_LOG = {{}}
def find(pattern):                       # the source's resolution, recorded (all hits, shortest path wins as in the source)
    hits = sorted(glob.glob(f'/kaggle/input/**/{{pattern}}', recursive=True), key=len)
    EXP024_FIND_LOG[pattern] = [str(h) for h in hits[:6]]
    return _find_source(pattern)
# ---- /integrity layer ------------------------------------------------------------------------------------------------------
'''


def preflight_cell() -> str:
    return '''# EXP024 D2: the source's E004 preflight asserted Python 3.12, a T4 and the Kaggle mount path; this records the runtime and checks the interface only.
import platform
import subprocess as _sp_pre
import rdkit
assert rdkit.__version__ == '2026.03.3', rdkit.__version__
try:
    _gpu_name = _sp_pre.check_output(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], text=True).strip()
except Exception as _gpu_error:
    _gpu_name = f'unavailable: {_gpu_error!r}'
'''


def canonical_cell(r_cell4: str) -> str:
    """R's EXP012 uniform full-input cell (validated on hidden runs), plus the variables the source's observers and later cells expect (D3)."""
    text = r_cell4
    text = replace_once(text, "print('EXP012 full-input mode'", "IS_RERUN = True   # EXP024 D3: the source's hidden-rerun behaviour, always (the commit smoke switch is removed)\nSMOKE_N = 12\n"
                        "E004_PREFLIGHT = dict(runtime_input_path=str(_source_comp), input_ids=sorted(EXP012_EXPECTED_IDS), python=platform.python_version(),\n"
                        "                      rdkit=rdkit.__version__, gpu=_gpu_name)\nprint('EXP012 full-input mode'", "canonical cell")
    return text


def guard_cell(fixture_manifest_sha: str, arm: str = "B0") -> str:
    slug = arm.lower()
    fastpath_source = FASTPATH.read_text()
    ast.parse(fastpath_source)
    return f'''# EXP024 B0: visible-fixture quota-saving guard (library-independent; see experiments/exp014/fastpath.py).
EXP017_ARM = "{arm}"
EXP017_EXPECTED_FIXTURE = {json.dumps(EXPECTED_FIXTURE, sort_keys=True)}
EXP017_ASSET_MANIFEST_SHA256 = "{fixture_manifest_sha}"
_exp017_asset_candidates = sorted(set(
    p.resolve() for p in _INPUT_ROOT.glob('**/exp024-fixture-{slug}') if p.is_dir()
))
if len(_exp017_asset_candidates) != 1:
    raise RuntimeError(f'EXP024 expected one fixture asset mount, found {{_exp017_asset_candidates}}')
EXP017_ASSET_ROOT = _exp017_asset_candidates[0]
_exp017_manifest_path = EXP017_ASSET_ROOT / 'FIXTURE_MANIFEST.json'
if sha256(_exp017_manifest_path) != EXP017_ASSET_MANIFEST_SHA256:
    raise RuntimeError('EXP024 fixture manifest hash mismatch')
EXP017_ASSET_MANIFEST = json.loads(_exp017_manifest_path.read_text())
for _exp017_relative, _exp017_expected in EXP017_ASSET_MANIFEST['files'].items():
    _exp017_path = EXP017_ASSET_ROOT / _exp017_relative
    if (not _exp017_path.is_file() or _exp017_path.stat().st_size != _exp017_expected['bytes']
            or sha256(_exp017_path) != _exp017_expected['sha256']):
        raise RuntimeError(f'EXP024 fixture asset mismatch: {{_exp017_path}}')
_exp017_test_sha = sha256(_canonical_comp / 'test.parquet')  # diagnostic only: library-dependent
_exp017_ids_sha = hashlib.sha256(
    json.dumps(EXP012_EXPECTED_IDS, separators=(',', ':')).encode()
).hexdigest()
_EXP017_FASTPATH_SOURCE = {fastpath_source!r}
_exp017_fp = {{}}
exec(compile(_EXP017_FASTPATH_SOURCE, 'exp014_fastpath.py', 'exec'), _exp017_fp)
_exp017_observed = _exp017_fp['observe'](
    _source_comp / 'test.parquet', _source_comp / 'sample_submission.csv', _te, EXP012_EXPECTED_IDS)
EXP017_DECISION = _exp017_fp['decide_fast_commit'](os.environ, _exp017_observed, EXP017_EXPECTED_FIXTURE)
EXP017_FAST_COMMIT = EXP017_DECISION['fast']
if EXP017_FAST_COMMIT:
    import shutil as _exp017_shutil
    _exp017_fixture = EXP017_ASSET_ROOT / 'fixture_{arm}.csv'
    if not _exp017_fixture.is_file():
        raise RuntimeError(f'EXP024 fast-path fixture is absent: {{_exp017_fixture}}')
    _exp017_shutil.copyfile(_exp017_fixture, 'submission.csv')
    _exp017_fast_receipt = {{
        'experiment': 'EXP024', 'arm': EXP017_ARM, 'status': 'ok', 'path': 'fast_commit',
        'canonical_test_sha256': _exp017_test_sha, 'molecule_ids_sha256': _exp017_ids_sha,
        'submission_sha256': sha256('submission.csv'), 'fixture_manifest_sha256': EXP017_ASSET_MANIFEST_SHA256,
        'fast_path_decision': EXP017_DECISION,
        'assets': {{'files': len(EXP012_ASSET_FILES), 'bytes': sum(r['bytes'] for r in EXP012_ASSET_FILES)}},
    }}
    json.dump(_exp017_fast_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True)
    print('EXP024 fast commit complete', _exp017_fast_receipt)
else:
    print('EXP024 full path selected', {{
        'canonical_test_sha256': _exp017_test_sha, 'molecule_ids_sha256': _exp017_ids_sha,
        'decision': EXP017_DECISION}})
'''


def smoke_cell(preseed_source: str, r_cell7: str, extra: str = "") -> str:
    """Commit-time forward-model environment check: runs the source's own site preparation and scores a few toy molecules with ICEBERG and GLACIER."""
    return f'''if EXP017_FAST_COMMIT:
    # EXP024: the quota-saving commit still proves the forward-model environment (interpreter, RDKit 2025.03.6 site, both runners, GPU).
{_indent(preseed_source, 4)}
    _s_ice_pkg = os.path.dirname(find('casmi26-iceberg/**/ice_runner.py'))
    _s_gl_pkg = os.path.dirname(find('casmi26-glacier/**/gl_runner.py'))
    sys.path.append(_s_ice_pkg)
    import fuse as _s_ice_fuse
    sys.path.append(_s_gl_pkg)
    import gl_fuse as _s_gl_fuse
    _claw_preseed_site(_s_ice_pkg, '/kaggle/working/ice_site')
    _SMOKE_CANDS = ['CN1C=NC2=C1C(=O)N(C(=O)N2C)C', 'CC(=O)OC1=CC=CC=C1C(=O)O', 'CC(C)CC1=CC=C(C=C1)C(C)C(=O)O',
                    'OC(=O)C1=CC=CC=C1O', 'C1=CC=C2C(=C1)C=CC=C2', 'CCO']
    _s_pos = _te[_te.adduct == '[M+H]+'].molecule_id.drop_duplicates().tolist()[:2]
    _s_items = _s_ice_fuse.build_ice_input(_te, {{m: list(_SMOKE_CANDS) for m in _s_pos}})
    _s_ice = _s_ice_fuse.run_ice(_s_ice_pkg, _s_items, workdir='/kaggle/working/smoke_ice', device='cuda', budget_s=240,
                                 site='/kaggle/working/ice_site', extra_args=['--any-rdkit'])
    _s_gl = _s_gl_fuse.run_gl(_s_gl_pkg, [dict(it, spectra=[s for s in it['spectra'] if s.get('adduct') == '[M+H]+']) for it in _s_items],
                              workdir='/kaggle/working/smoke_gl', device='cuda', budget_s=240, site='/kaggle/working/ice_site',
                              wheels=os.path.join(_s_ice_pkg, 'wheels'), extra_args=['--any-rdkit'])
    _s_meta = {{k: json.load(open(f'/kaggle/working/smoke_{{k}}/{{k}}_out.json.meta.json')) for k in ('ice', 'gl')}}
    _s_n = {{'ice': sum(v is not None for row in _s_ice.values() for v in row.values()),
            'gl': sum(v is not None for row in _s_gl.values() for v in row.values())}}
    for _k, _m in _s_meta.items():
        if (str(_m.get('status')).lower() != 'ok' or _m.get('errors') or not _s_pos or _s_n[_k] == 0
                or (not str(_m.get('device', '')).startswith('cuda') and os.environ.get('EXP024_ALLOW_CPU') != '1') or _m.get('rdkit') != '2025.03.6'):
            raise RuntimeError(f'EXP024 commit-time {{_k}} smoke failed: {{_m}} scores={{_s_n[_k]}}')
    _s_receipt = json.load(open('exp017_receipt.json'))
    _s_receipt['forward_smoke'] = {{'status': 'ok', 'python': platform.python_version(), 'scores': _s_n,
                                   'ice': {{k: _s_meta['ice'].get(k) for k in ('status', 'device', 'rdkit', 'n_mols_scored', 'seconds')}},
                                   'gl': {{k: _s_meta['gl'].get(k) for k in ('status', 'device', 'rdkit', 'n_mols_scored', 'seconds')}}}}
    json.dump(_s_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True)
    print('EXP024 forward smoke ok', _s_receipt['forward_smoke'])
''' + (_indent(extra, 4) if extra else '')


def _indent(text: str, n: int) -> str:
    pad = " " * n
    return "".join(pad + line if line.strip() else line for line in text.splitlines(keepends=True))


def wrap_cell(text: str) -> str:
    """`if not FLAG:` + indented body; AST-checked against the original, exec fallback when indentation would change a string constant (D6)."""
    original = ast.parse(text)
    wrapped = f"if not {FLAG}:\n" + _indent(text, 4)

    def normalized(body):
        """Bare string statements (docstring-style comments) differ only in indentation and are inert; everything else must be identical."""
        module = ast.Module(body=body, type_ignores=[])
        for node in ast.walk(module):
            for field in ("body", "orelse", "finalbody"):
                stmts = getattr(node, field, None)
                if isinstance(stmts, list):
                    setattr(node, field, [ast.Pass() if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)
                                          and isinstance(s.value.value, str) else s for s in stmts])
        return ast.dump(module)

    try:
        tree = ast.parse(wrapped)
        if normalized(tree.body[0].body) == normalized(original.body):
            return wrapped
    except SyntaxError:
        pass
    return f"if not {FLAG}:\n    exec(compile({text!r}, 'exp024_cell', 'exec'), globals())\n"


ENG_OLD = """ENG = {}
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
ENG_NEW = """ENG = {}
_t0 = time.time()
rr = subprocess.run([sys.executable, os.path.join(ENG_DIR, 'eng_runner.py'), os.path.join(COMP, 'test.parquet'),
                     os.path.join(COMP, 'train.parquet'), os.path.join(COMP, 'sample_submission.csv'),
                     '/kaggle/working/eng_lists.json'], capture_output=True, text=True, timeout=4 * 3600, cwd=ENG_DIR)
print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
# EXP024 D4: engine 2 fails closed (the source continues with the v4g lists) and must report both catalogue additions (the source skips PubChemLite on any error)
if rr.returncode != 0 or not os.path.exists('/kaggle/working/eng_lists.json'):
    raise RuntimeError(f'engine 2 failed: returncode={rr.returncode}')
ENG = json.load(open('/kaggle/working/eng_lists.json'))
_eng_missing = sorted(set(map(str, EXP012_EXPECTED_IDS)) - set(ENG))
_eng_empty = sorted(k for k, v in ENG.items() if not v.get('smiles'))
if _eng_missing or _eng_empty:
    raise RuntimeError(f'engine 2 incomplete: missing={_eng_missing[:10]} empty={_eng_empty[:10]}')
_eng_log = rr.stdout + '\\n' + rr.stderr
_eng_chebi = re.findall(r'\\+ ChEBI/LIPID MAPS ([0-9,]+) new structures', _eng_log)
_eng_plite = re.findall(r'\\+ PubChemLite CC0 ([0-9,]+) new structures', _eng_log)
if not _eng_chebi or not _eng_plite or 'PubChemLite CC0 skipped' in _eng_log:
    raise RuntimeError(f'engine 2 catalogue additions missing: chebi={_eng_chebi} pubchemlite={_eng_plite}')
EXP012_STAGE_RECEIPTS['second_engine'] = {'expected': len(EXP012_EXPECTED_IDS), 'completed': len(ENG), 'empty': len(_eng_empty),
    'returncode': rr.returncode, 'elapsed_s': round(time.time()-_t0, 3), 'chebi_lmsd_new': _eng_chebi, 'pubchemlite_new': _eng_plite}
print('engine lists', len(ENG), f'{time.time()-_t0:.0f}s')
"""

PC_OLD = """PC = {}
try:
    rr = subprocess.run([sys.executable, '/kaggle/working/pc_runner.py', V3CODE, V3MOD, POOL_DIR, PC_DIR,
                         os.path.join(COMP, 'test.parquet'), '/kaggle/working/pc_lists.json', '4'],
                        capture_output=True, text=True, timeout=4 * 3600)
    print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
    PC = json.load(open('/kaggle/working/pc_lists.json'))
except Exception as e:
    print('PUBCHEM CHANNEL FAILED -> base lists only:', repr(e))
print('pubchem lists', len(PC), f'{time.time()-T0:.0f}s')"""
PC_NEW = """PC = {}
_pc_t0 = time.time()
rr = subprocess.run([sys.executable, '/kaggle/working/pc_runner.py', V3CODE, V3MOD, POOL_DIR, PC_DIR,
                     os.path.join(COMP, 'test.parquet'), '/kaggle/working/pc_lists.json', '4'],
                    capture_output=True, text=True, timeout=4 * 3600)
print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
# EXP024 D4: the PubChem channel fails closed (the source continues with the base lists only)
if rr.returncode != 0 or not os.path.exists('/kaggle/working/pc_lists.json'):
    raise RuntimeError(f'PubChem channel failed: returncode={rr.returncode}')
PC = json.load(open('/kaggle/working/pc_lists.json'))
_pc_missing = sorted(set(map(str, EXP012_EXPECTED_IDS)) - set(PC))
if _pc_missing:
    raise RuntimeError(f'PubChem channel incomplete: missing={_pc_missing[:10]}')
EXP012_STAGE_RECEIPTS['pubchem_channel'] = {'expected': len(EXP012_EXPECTED_IDS), 'completed': len(PC), 'missing': len(_pc_missing),
    'returncode': rr.returncode, 'elapsed_s': round(time.time()-_pc_t0, 3)}
print('pubchem lists', len(PC), f'{time.time()-T0:.0f}s')"""

C19_OLD_POP = "            print('poolpop failed', mid, repr(e))\n"
C19_NEW_POP = "            raise RuntimeError(f'pool popularity failed for {mid}: {e!r}')   # EXP024 D4: fail closed (the source prints and continues)\n"
C19_OLD_TAIL = "'''Keep ranked overflow for append-only final coverage.'''\n"
C19_NEW_TAIL = """# EXP024 D4: the main engine fails closed on any molecule error, with a coverage receipt
if n_err:
    raise RuntimeError(f'main engine had {n_err} unexpected molecule failures')
_base_empty = [str(m) for m, value in BASE.items() if not value[0]]
EXP012_STAGE_RECEIPTS['main_engine_and_ranker'] = {'expected': len(EXP012_EXPECTED_IDS), 'attempted': len(BASE),
    'completed': len(BASE)-len(_base_empty), 'unsupported': len(_base_empty), 'errors': n_err}
EXP012_STAGE_RECEIPTS['public_popularity'] = {'pool_rows': int(len(POOL_POP)), 'reranked_molecules': int(n_pp), 'weight': POOLPOP_MU}
'''Keep ranked overflow for append-only final coverage.'''
"""


def dump_cell() -> str:
    return '''if os.environ.get('EXP024_DUMP') == '1':
    # EXP024 D5: persist the post-stage state so the final overlay / Mirror weights can be replayed on CPU (local runs only; best effort).
    try:
        import pickle as _pk
        _pk.dump(dict(BASE=BASE, PC=PC, ENG=ENG, ICE_SCORES=ICE_SCORES, GL_SCORES=GL_SCORES, FRAG_GAP=globals().get('FRAG_GAP', {}),
                      PREFUSION_LISTS=PREFUSION_LISTS, FUSION_OVERFLOW=FUSION_OVERFLOW, BASE_TAIL_CANDIDATES=BASE_TAIL_CANDIDATES,
                      N1_MIDS=N1_MIDS, N1_GL_MIDS=N1_GL_MIDS, N1_STATS=N1_STATS, N1_HEALTH=N1_HEALTH,
                      MIRROR_SCORES=globals().get('MIRROR_SCORES', {}), MIRROR_MIDS=globals().get('MIRROR_MIDS', set()), MIRROR_STATS=globals().get('MIRROR_STATS', {}),
                      consts=dict(ALPHA=ALPHA, KRR=KRR, ICE_LAM=ICE_LAM, GL_LAM=GL_LAM, TOPN=TOPN, LIB_TAU=LIB_TAU, REL_TH=REL_TH)),
                 open('/kaggle/working/exp024_stage_dump.pkl', 'wb'))
        print('EXP024 stage dump written')
    except Exception as _dump_error:
        print('EXP024 stage dump skipped:', repr(_dump_error))
'''


def receipt_cell(arm_block: str = "") -> str:
    return '''# EXP024 B0: validate the final output, write the machine-readable receipt (D5).
from rdkit import Chem as _ValidateChem
_expected = list(pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id)
_final = pd.read_csv('submission.csv')
if list(_final.columns) != ['molecule_id', 'smiles'] or list(_final.molecule_id) != _expected:
    raise RuntimeError('submission.csv schema or molecule IDs differ from the interface contract')
_lengths, _bad = [], []
for _row in _final.itertuples(index=False):
    _smiles = [x for x in str(_row.smiles).split(';') if x]
    _lengths.append(len(_smiles))
    if not 1 <= len(_smiles) <= 25:
        raise RuntimeError(f'invalid output length for {_row.molecule_id}: {len(_smiles)}')
    _keys = []
    for _value in _smiles:
        if _ValidateChem.MolFromSmiles(_value) is None:
            _bad.append((str(_row.molecule_id), _value))
            continue
        _keys.append(metric_identity(_value) or _value)
    if len(set(_keys)) != len(_keys):
        _bad.append((str(_row.molecule_id), 'duplicate identity'))
if _bad:
    raise RuntimeError(f'invalid or duplicate outputs: {_bad[:3]}')
import shutil as _exp017_shutil2
_exp017_shutil2.copyfile('submission.csv', f"submission_{EXP017_ARM}.csv")


def _meta(path):
    try:
        return json.load(open(path))
    except Exception as _e:
        return {'status': f'unreadable: {_e!r}'}


def _nonnull_molecules(scores):
    return sum(1 for v in scores.values() if isinstance(v, dict) and any(x is not None for x in v.values()))


_ice_meta, _gl_meta = _meta('ice_work/ice_out.json.meta.json'), _meta('gl_work/gl_out.json.meta.json')
_e2r2 = globals().get('E2R2_STATS')
_receipt = {
    'experiment': 'EXP024', 'arm': EXP017_ARM, 'path': 'full', 'status': 'ok',
    'source': 'ahmedberatozer/casmi26-v22-n1-challenger', 'source_notebook_sha256': '%(src_sha)s',
    'input': {'molecules': len(EXP012_EXPECTED_IDS), 'spectra': len(_te), 'canonical_test_sha256': sha256(os.path.join(COMP, 'test.parquet')),
              'molecule_ids_sha256': hashlib.sha256(json.dumps(EXP012_EXPECTED_IDS, separators=(',', ':')).encode()).hexdigest(),
              'source_order_canonicalized': EXP012_INPUT_ORDER_CHANGED, 'fast_path_decision': EXP017_DECISION},
    'config': {'ICE_LAM': ICE_LAM, 'GL_LAM': GL_LAM, 'ICE_BUDGET': ICE_BUDGET, 'GL_BUDGET': GL_BUDGET, 'N1_BUDGET': N1_BUDGET, 'N1_ARM': N1_ARM,
               'N1_COMPLEMENT': N1_COMPLEMENT, 'BASE_ICE': BASE_ICE, 'CELL19_ICE': CELL19_ICE, 'ICE_PC': ICE_PC, 'TOPN': TOPN,
               'LIB_TAU': LIB_TAU, 'REL_TH': REL_TH, 'ALPHA': ALPHA, 'KRR': KRR, 'IS_RERUN': IS_RERUN},
    'stages': EXP012_STAGE_RECEIPTS,
    'forward_models': {'ice_meta': {k: _ice_meta.get(k) for k in ('status', 'device', 'rdkit', 'n_mols_scored', 'n_mols_covered', 'n_scored', 'seconds')},
                       'gl_meta': {k: _gl_meta.get(k) for k in ('status', 'device', 'rdkit', 'n_mols_scored', 'n_mols_covered', 'n_scored', 'seconds')},
                       'ice_health': ('ICE OK' if _ice_meta.get('status') == 'ok' and CLAW_ICE_HEALTH == 'ICE NOT RUN' else CLAW_ICE_HEALTH),
                       'gl_health': ('GL OK' if _gl_meta.get('status') == 'ok' and CLAW_GL_HEALTH == 'GL NOT RUN' else CLAW_GL_HEALTH),
                       'ice_nonnull_molecules': _nonnull_molecules(ICE_SCORES), 'gl_nonnull_molecules': _nonnull_molecules(GL_SCORES)},
    'n1': {'health': N1_HEALTH, 'eligible_molecules': len(N1_MIDS), 'gl_scored_molecules': len(N1_GL_MIDS), 'stats': N1_STATS,
           'driver': {k: N1_DRV.get(k) for k in ('status', 'n_spec_covered', 'n_pred', 'n_pred_fail', 'seconds')}},
    'v7c_frag_gap_molecules': len(globals().get('FRAG_GAP', {})),
    'e2r2': _e2r2,
    'e006': {k: FACTORIAL_REPORT.get(k) for k in ('window', 'ice_fallback', 'changed_rows', 'changed_top1', 'fallback_rows', 'fallback_finite_rows',
                                                  'n1_challenger')} if isinstance(globals().get('FACTORIAL_REPORT'), dict) else None,
    'output': {'rows': len(_final), 'min_identities': min(_lengths), 'max_identities': max(_lengths), 'sha256': sha256('submission.csv')},
    'runtime': {'rdkit': rdkit.__version__, 'python': platform.python_version(), 'gpu': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                'elapsed_s': round(time.time() - T0, 3)},
    'assets': {'files': len(EXP012_ASSET_FILES), 'bytes': sum(r['bytes'] for r in EXP012_ASSET_FILES),
               'manifest_sha256': hashlib.sha256(json.dumps(EXP012_ASSET_FILES, sort_keys=True, separators=(',', ':')).encode()).hexdigest()},
    'find_resolutions_multi_hit': {k: v for k, v in EXP024_FIND_LOG.items() if len(v) > 1},
}
%(arm_block)sif _receipt['forward_models']['ice_nonnull_molecules'] == 0 or _receipt['forward_models']['gl_nonnull_molecules'] == 0:
    raise RuntimeError('EXP024 health: a forward-model stage returned no non-null scores')
if _e2r2 is None:
    _receipt['status'] = 'degraded: E2R2 did not apply (the E006 list is the submission)'
if not str(N1_HEALTH).startswith('N1 OK') and N1_MIDS:
    _receipt['status'] = 'degraded: ' + str(N1_HEALTH)[:200]
json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP024 receipt', json.dumps(_receipt, indent=2, default=str)[:9000])
''' % {"src_sha": SRC_SHA, "arm_block": arm_block}


# ------------------------------------------------------------------------------------------------------------ build ---
def build(visible_csv: Path, out: Path, note: str, arm_name: str = "B0", budget_scale: float = 1.0) -> dict:
    arm = ARMS[arm_name]
    slug = arm["slug"]
    if digest(SRC_NB) != SRC_SHA or digest(R_NB) != R_SHA:
        raise RuntimeError("pinned source notebook hash changed")
    source = json.loads(SRC_NB.read_text())
    rnb = json.loads(R_NB.read_text())
    cells = [src(c) for c in source["cells"]]
    kinds = [c["cell_type"] for c in source["cells"]]
    assert len(cells) == 35

    # --- fixture dataset -----------------------------------------------------------------------------------------------
    fixture_dir = out / f"fixture_{slug}"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    fixture_file = f"fixture_{arm_name}.csv"
    (fixture_dir / fixture_file).write_bytes(visible_csv.read_bytes())
    fx_manifest = {"arm": arm_name, "schema": "exp017-fixture-v1", "source_run": note,
                   "files": {fixture_file: {"bytes": (fixture_dir / fixture_file).stat().st_size, "sha256": digest(fixture_dir / fixture_file)}}}
    (fixture_dir / "FIXTURE_MANIFEST.json").write_text(json.dumps(fx_manifest, indent=2, sort_keys=True) + "\n")
    (fixture_dir / "dataset-metadata.json").write_text(json.dumps({
        "title": f"EXP024 fixture {arm_name}", "id": f"menoobedrosian/exp024-fixture-{slug}", "licenses": [{"name": "other"}],
        "description": f"Private EXP024 {arm_name} visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
    fx_sha = digest(fixture_dir / "FIXTURE_MANIFEST.json")

    # --- D1 setup cell ----------------------------------------------------------------------------------------------------
    assets = expected_assets()
    c7 = cells[7]
    c7 = replace_once(c7, "POP_LAM, POP_UNION = 0.25, 200            # v17: popularity prior for the PubChem-only list",
                      integrity_layer(assets) + "POP_LAM, POP_UNION = 0.25, 200            # v17: popularity prior for the PubChem-only list", "cell 7 integrity")
    if budget_scale != 1.0:
        c7 = replace_once(c7, "TOPN, ICE_LAM, ICE_BUDGET, ICE_PC = 60, 1.0, 5400, True", f"TOPN, ICE_LAM, ICE_BUDGET, ICE_PC = 60, 1.0, {int(5400 * budget_scale)}, True", "budget ICE")
    # D2 cell 8 replaced
    c8 = preflight_cell()
    # D3 canonical input (R cell 4) -------------------------------------------------------------------------------------
    r4 = src(rnb["cells"][4])
    canon = canonical_cell(r4)
    guard = guard_cell(fx_sha, arm_name)
    preseed = re.search(r"def _claw_preseed_site\(pkg, site\):\n.*?    return want\n", cells[21], re.S)
    if not preseed:
        raise RuntimeError("claw preseed function not found in source cell 21")
    smoke = smoke_cell(preseed.group(0), src(rnb["cells"][7]), A.mirror_smoke_addition() if arm["mirror"] else "")
    mirror_manifest_sha = digest(MIRROR_LOCAL / "MANIFEST.json")

    # --- D4 stage cells ------------------------------------------------------------------------------------------------------
    c12 = replace_once(cells[12], ENG_OLD, ENG_NEW, "cell 12 engine 2")
    c14 = replace_once(cells[14], PC_OLD, PC_NEW, "cell 14 pubchem channel")
    c19 = replace_once(cells[19], C19_OLD_POP, C19_NEW_POP, "cell 19 poolpop")
    c19 = replace_once(c19, C19_OLD_TAIL, C19_NEW_TAIL, "cell 19 tail")

    out_cells: list[dict] = [md_cell(
        f"# EXP024 {arm_name}: ahmedberatozer/casmi26-v22-n1-challenger, reproduced with packaging-only deviations" + (
            "" if not arm["mirror"] else f" + the EXP016 Mirror ({arm['logic']}, weight {arm['lam']}) in the final joint re-rank") + "\n\n"
        f"Source notebook sha256 `{SRC_SHA}` (public .463 per the EXP024 brief; its credits are in the cells below, unchanged). "
        "Deviations (all packaging; the scientific code is the source's): D1 integrity layer (asset size+sha256 verification, fail closed); "
        "D2 recording-only preflight instead of the Python-3.12/T4/mount-path asserts; D3 uniform full-input execution with canonical input order "
        "and the visible-fixture fast path instead of the 12-molecule commit smoke (IS_RERUN fixed True = the source's hidden-rerun behaviour); "
        "D4 engine 2, the PubChem channel and the main engine fail closed with receipts (the source continues on error); "
        "D5 final receipt, optional local stage dump; D6 every cell after the guard runs under the fast-path switch.\n\n---\n")]
    for i in range(0, 7):
        out_cells.append(md_cell(cells[i]) if kinds[i] == "markdown" else code_cell(cells[i]))
    out_cells.append(code_cell(c7))
    out_cells.append(code_cell(c8))
    out_cells.append(md_cell("## 2. Uniform full-input execution (EXP024 packaging)\n\nEvery execution runs all molecules in the mounted interface with the source's hidden-rerun settings; "
                             "the visible fixture takes the quota-saving fast path on a commit only."))
    out_cells.append(code_cell(canon))
    out_cells.append(code_cell(guard))
    if arm["mirror"]:
        out_cells.append(code_cell(A.mirror_dataset_cell(mirror_manifest_sha, MIRROR_CKPT_SHA)))
    out_cells.append(code_cell(smoke))
    # source cells 11..34 (9 and 10 are the commit switch)
    replaced = {12: c12, 14: c14, 19: c19}
    if budget_scale != 1.0:   # local evidence runs only (BENCH on an H100 holds ~3x the hidden run's molecules): the simulator budgets are caps, scaled so no stage is truncated
        k = budget_scale
        replaced[21] = replace_once(replace_once(cells[21], "1.0, 4000\n", f"1.0, {int(4000 * k)}\n", "budget GL"),
                                    "N1_BUDGET = 1200.0 if IS_RERUN else 600.0", f"N1_BUDGET = {1200.0 * k} if IS_RERUN else 600.0", "budget N1")
    for i in range(11, 35):
        if kinds[i] == "markdown":
            out_cells.append(md_cell(cells[i]))
            continue
        text = replaced.get(i, cells[i])
        if i == 33:  # the Mirror stage and the dump hook run right before the final overlay
            if arm["mirror"]:
                _ms = A.mirror_stage_cell(arm["logic"], arm["lam"])
                if budget_scale != 1.0:
                    _ms = replace_once(_ms, "MIRROR_BUDGET_S, MIRROR_GROUP, MIRROR_WORKERS = 3000.0,", f"MIRROR_BUDGET_S, MIRROR_GROUP, MIRROR_WORKERS = {3000.0 * budget_scale},", "budget Mirror")
                out_cells.append(code_cell(wrap_cell(_ms)))
            out_cells.append(code_cell(wrap_cell(dump_cell())))
            if arm["mirror"]:
                text = replace_once(text, A.OVERLAY_AUDIT_OLD, A.OVERLAY_AUDIT_NEW, "cell 33 audit")
                text = replace_once(text, A.OVERLAY_BRANCH_OLD, A.OVERLAY_BRANCH_NEW, "cell 33 branch")
                text = replace_once(text, A.OVERLAY_REPORT_OLD, A.OVERLAY_REPORT_NEW, "cell 33 report")
                if arm.get("bx"):
                    text = replace_once(text, A.OVERLAY_DEL_OLD, A.OVERLAY_DEL_NEW, "cell 33 keep function")
        out_cells.append(code_cell(wrap_cell(text)))
        if i == 34 and arm.get("bx"):
            out_cells.append(code_cell(wrap_cell(A.bx_cell(cells[34], BX_PASSES))))
    out_cells.append(code_cell(wrap_cell(receipt_cell(A.receipt_mirror_block() if arm["mirror"] else ""))))

    nb = {k: v for k, v in source.items() if k != "cells"}
    nb["cells"] = out_cells
    folder = out / "kaggle"
    folder.mkdir(exist_ok=True)
    nb_path = folder / f"exp024_{slug}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((REPO / "experiments/exp024/manifests/kernel_metadata_template.json").read_text())
    meta.update({"id": f"menoobedrosian/exp024-{slug}", "title": f"EXP024 {arm_name}", "code_file": nb_path.name,
                 "dataset_sources": DATASET_SOURCES + (["menoobedrosian/exp020-mirror-v2"] if arm["mirror"] else []) + [f"menoobedrosian/exp024-fixture-{slug}"]})
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    wrapped = sum(1 for c in out_cells if c["cell_type"] == "code" and src(c).startswith("if not "))
    exec_fallback = [i for i, c in enumerate(out_cells) if "exp024_cell" in src(c)]
    record = {"arm": arm_name, "logic": arm["logic"], "mirror_lam": arm["lam"], "notebook": str(nb_path), "notebook_sha256": digest(nb_path), "kernel_metadata_sha256": digest(folder / "kernel-metadata.json"),
              "kernel": meta["id"], "source_sha256": SRC_SHA, "fixture_dataset": f"menoobedrosian/exp024-fixture-{slug}", "fixture_manifest_sha256": fx_sha,
              "fixture_file_sha256": fx_manifest["files"][fixture_file]["sha256"], "fixture_dir": str(fixture_dir), "source_note": note,
              "dataset_sources": meta["dataset_sources"], "expected_assets": len(assets), "expected_asset_bytes": sum(a[2] for a in assets),
              "cells": len(out_cells), "wrapped_cells": wrapped, "exec_fallback_cells": exec_fallback}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("bootstrap", "final"))
    ap.add_argument("--visible-csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--arm", default="B0", choices=sorted(ARMS))
    ap.add_argument("--budget-scale", type=float, default=1.0, help="local evidence runs only: multiply the ICE / GL / N1 / Mirror stage budgets")
    a = ap.parse_args()
    rec = build(a.visible_csv, a.out, a.note or ("placeholder fixture (bootstrap)" if a.mode == "bootstrap" else "visible output of the bootstrap notebook"), a.arm, a.budget_scale)
    print(json.dumps({k: v for k, v in rec.items() if k != "dataset_sources"}, indent=2))


if __name__ == "__main__":
    main()
