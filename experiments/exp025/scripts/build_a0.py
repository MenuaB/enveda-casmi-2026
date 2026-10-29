"""EXP025 Part A: build A0, a faithful reproduction of busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way with packaging-only deviations.

Source (untrusted, read as data, hash-pinned): the notebook's own sha256 and the pinned frozen 0.465 pipeline it embeds (base64) are verified before anything is built.
The scientific code (the frozen 0.465 pipeline's engines, PubChem channel, ICEBERG / GLACIER, N1, E006, v7c, E2R2; the neural scorer, the leader-safe consensus, the fragment
check and the merge) is the source's text. Deviations, all packaging:

  D1  integrity layer (driver): every mounted file of the pinned private snapshots is size- and sha256-verified against the manifest, the file sets must match, fail closed
  D2  (the source's E004 preflight is kept: Python 3.12 / 3.13, RDKit 2026.03.3, a GPU, the Kaggle mount path; only the GPU assert is skippable under EXP025_ALLOW_CPU=1, a variable only the local CPU proofs set)
  D3  frozen cell 30: the commit smoke switch (12 molecules when the visible fixture is mounted) becomes uniform full-input execution (the source's hidden-rerun behaviour,
      IS_RERUN True) on a canonically ordered copy of the test file; the visible fixture takes the library-independent fast path in the driver instead (a pre-made output; the
      commit-time forward-model smoke still proves the interpreter, the RDKit 2025.03.6 site, ICEBERG and GLACIER on toy molecules)
  D4  frozen cells 32 / 34 / 39: engine 2, the PubChem channel and the main engine fail closed with stage receipts (the source prints and continues); frozen cell 54's mounted-dataset
      inventory is pointed at the private snapshots' owner
  D5  a stage receipt written inside the frozen pipeline process (health strings the source keeps in memory only) and the driver's final receipt; optional local stage dump
  D6  every driver cell that runs the pipeline sits under the fast-path switch (AST-verified, exec fallback when indentation would change a string)
  D7  (local rehearsals only) the frozen notebook's literal /kaggle paths are rewritten to the local input / output roots at run time

    build_a0.py bootstrap --visible-csv X.csv --out DIR     notebook + fixture dataset (placeholder fixture)
    build_a0.py final     --visible-csv X.csv --out DIR     the notebook that runs on Kaggle
"""

from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
D25 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025")
SRC_NB = D25 / "sources/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way.ipynb"
SRC_SHA = "ef88fe151bf99fac82c8e3ad4b401d20aa0b6626880a7c3a8ed53a9022e0f938"
FROZEN_SHA = "d1e757c2b71b46e6e8a5777f14302a4737d0fdbcd56d8365093c039b93c5fd88"
FASTPATH = REPO / "experiments/exp014/fastpath.py"
MANIFEST = REPO / "experiments/exp025/manifests/assets_manifest.json"
EXPECTED_FIXTURE = {
    "source_test_sha256": "2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0",
    "source_sample_sha256": "34c45718efeb03b9d130c7f1ed5a1a72f92c8818479a49d5feef08b5a9f18e04",
    "content_sha256": "9a7502056c82d06356a7f39a8b3b02aeee279a6984a32313ed4c327bc2108e35",
    "molecule_ids_sha256": "3fb6612fa6af13dfbaba24fe05f705b86627ec3451a17130ef53a44d5328a04c",
}
STAGE_SRC = REPO / "experiments/exp025/stage/noh_stage.py"
FORMULA_MODEL = REPO / "experiments/exp020/manifests/formula_score_T.json"
UNIVERSE_DIR = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/kaggle/exp020-universe-v1")
MIRROR_DIR = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2")
NOH_SETTINGS = dict(nmax=500, a0=1.0, a=0.5, b=4.0, agg="mean", two_step_x=4000, max_spectra=4, group=8)   # EXP020 frozen_T.json, not retuned
FLAG = "EXP017_FAST_COMMIT"
OWNER = "menoobedrosian"
# public slug -> our private snapshot (same slug, so the source's slug-based lookups and its mounted-inventory cell work unchanged)
SNAPSHOT_SLUGS = ["casmi26-attributed-v4g-reproduction-assets", "casmi26-pubchem-popularity-prior", "casmi26-natural-product-panel-benchmark",
                  "casmi26-natural-product-knowledge-table", "casmi26-fold-safe-fpnet", "casmi-spectrum-model-v1"]
WHEEL_MOUNTS: list[str] = []   # the v4g bundle carries rdkit-2026-3-3-wheel/ and rdkit-wheels/ (RDKit 2025.03.6 for cp313): no separate wheel datasets (as in the source)
DATASET_SOURCES = [f"{OWNER}/{s}" for s in SNAPSHOT_SLUGS]
DS_DIR = {  # downloaded directory name per slug
    "casmi26-attributed-v4g-reproduction-assets": "dmitriigluzdov__casmi26-attributed-v4g-reproduction-assets",
    "casmi26-pubchem-popularity-prior": "dmitriigluzdov__casmi26-pubchem-popularity-prior",
    "casmi26-natural-product-panel-benchmark": "dmitriigluzdov__casmi26-natural-product-panel-benchmark",
    "casmi26-natural-product-knowledge-table": "dmitriigluzdov__casmi26-natural-product-knowledge-table",
    "casmi26-fold-safe-fpnet": "dmitriigluzdov__casmi26-fold-safe-fpnet",
    "casmi-spectrum-model-v1": "sanpier__casmi-spectrum-model-v1",
}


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


def _indent(text: str, n: int) -> str:
    pad = " " * n
    return "".join(pad + line if line.strip() else line for line in text.splitlines(keepends=True))


def wrap_cell(text: str) -> str:
    """`if not FLAG:` + indented body; AST-checked against the original, exec fallback when indentation would change a string constant (D6)."""
    original = ast.parse(text)
    wrapped = f"if not {FLAG}:\n" + _indent(text, 4)

    def normalized(body):
        module = ast.Module(body=body, type_ignores=[])
        for node in ast.walk(module):
            for field in ("body", "orelse", "finalbody"):
                stmts = getattr(node, field, None)
                if isinstance(stmts, list):
                    setattr(node, field, [ast.Pass() if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str) else s for s in stmts])
        return ast.dump(module)

    try:
        tree = ast.parse(wrapped)
        if normalized(tree.body[0].body) == normalized(original.body):
            return wrapped
    except SyntaxError:
        pass
    return f"if not {FLAG}:\n    exec(compile({text!r}, 'exp025_cell', 'exec'), globals())\n"


# ------------------------------------------------------------------------------------------------ frozen pipeline patches ---
C30_NEW = """'''EXP025 D3: uniform full-input execution. The source's commit smoke switch (12 molecules when the visible fixture is mounted) is replaced by the source's own
hidden-rerun behaviour (IS_RERUN True) on a canonically ordered copy of the mounted test file; the visible fixture takes the quota-saving fast path in the driver.'''
import pandas as pd, hashlib
_te_src = pd.read_parquet(os.path.join(COMP, 'test.parquet'))
_te_canon = _te_src.sort_values(['molecule_id', 'spectrum_id'], kind='mergesort').reset_index(drop=True)
EXP025_INPUT_ORDER_CHANGED = bool(not _te_canon.molecule_id.equals(_te_src.molecule_id) or not _te_canon.spectrum_id.equals(_te_src.spectrum_id))
EXP025_EXPECTED_IDS = sorted(_te_canon.molecule_id.astype(str).unique())
EXP025_STAGE_RECEIPTS = {}
_sig = hashlib.md5(','.join(sorted(_te_canon.spectrum_id.astype(str))).encode()).hexdigest()
IS_RERUN = True   # EXP025 D3: the source's hidden-rerun behaviour, always (the commit smoke switch is removed)
SMOKE_N = 12
_canon = '/kaggle/working/canonical_comp'; os.makedirs(_canon, exist_ok=True)
_te_canon.to_parquet(os.path.join(_canon, 'test.parquet'))
for _f in ['train.parquet', 'sample_submission.csv']:
    _dst = os.path.join(_canon, _f)
    if not os.path.exists(_dst):
        os.symlink(os.path.join(COMP, _f), _dst)
COMP_SOURCE = COMP
COMP = _canon
del _te_src
print('RERUN', IS_RERUN, '| sig', _sig, '| COMP', COMP, '| ICE_BUDGET', ICE_BUDGET, '| input order canonicalized', EXP025_INPUT_ORDER_CHANGED)
"""

ENG_OLD = """ENG = {}
try:
    _t0 = time.time()
    rr = subprocess.run([sys.executable, os.path.join(ENG_DIR, 'eng_runner.py'), os.path.join(COMP, 'test.parquet'),
                         os.path.join(COMP, 'train.parquet'), os.path.join(COMP, 'sample_submission.csv'),
                         '/kaggle/working/eng_lists.json'], capture_output=True, text=True, timeout=4 * 3600, cwd=ENG_DIR, env={**os.environ, 'PYTHONHASHSEED': '0'})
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
                     '/kaggle/working/eng_lists.json'], capture_output=True, text=True, timeout=4 * 3600, cwd=ENG_DIR, env={**os.environ, 'PYTHONHASHSEED': '0'})
print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
# EXP025 D4: engine 2 fails closed (the source continues with the v4g lists) and must report both catalogue additions (the source skips PubChemLite on any error)
if rr.returncode != 0 or not os.path.exists('/kaggle/working/eng_lists.json'):
    raise RuntimeError(f'engine 2 failed: returncode={rr.returncode}')
ENG = json.load(open('/kaggle/working/eng_lists.json'))
_eng_missing = sorted(set(map(str, EXP025_EXPECTED_IDS)) - set(ENG))
_eng_empty = sorted(k for k, v in ENG.items() if not v.get('smiles'))
if _eng_missing or _eng_empty:
    raise RuntimeError(f'engine 2 incomplete: missing={_eng_missing[:10]} empty={_eng_empty[:10]}')
_eng_log = rr.stdout + '\\n' + rr.stderr
_eng_chebi = re.findall(r'\\+ ChEBI/LIPID MAPS ([0-9,]+) new structures', _eng_log)
_eng_plite = re.findall(r'\\+ PubChemLite CC0 ([0-9,]+) new structures', _eng_log)
if not _eng_chebi or not _eng_plite or 'PubChemLite CC0 skipped' in _eng_log:
    raise RuntimeError(f'engine 2 catalogue additions missing: chebi={_eng_chebi} pubchemlite={_eng_plite}')
EXP025_STAGE_RECEIPTS['second_engine'] = {'expected': len(EXP025_EXPECTED_IDS), 'completed': len(ENG), 'empty': len(_eng_empty),
    'returncode': rr.returncode, 'elapsed_s': round(time.time()-_t0, 3), 'chebi_lmsd_new': _eng_chebi, 'pubchemlite_new': _eng_plite}
print('engine lists', len(ENG), f'{time.time()-_t0:.0f}s')
"""

PC_OLD = """PC = {}
Path('/kaggle/working/pc_lists.json').unlink(missing_ok=True)
try:
    rr = subprocess.run([sys.executable, '/kaggle/working/pc_runner.py', V3CODE, V3MOD, POOL_DIR, PC_DIR,
                         os.path.join(COMP, 'test.parquet'), '/kaggle/working/pc_lists.json', '4'],
                        capture_output=True, text=True, timeout=4 * 3600, env={**os.environ, 'PYTHONHASHSEED': '0'})
    print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
    rr.check_returncode()
    PC = json.load(open('/kaggle/working/pc_lists.json'))
except Exception as e:
    print('PUBCHEM CHANNEL FAILED -> base lists only:', repr(e))
print('pubchem lists', len(PC), f'{time.time()-T0:.0f}s')
"""
PC_NEW = """PC = {}
Path('/kaggle/working/pc_lists.json').unlink(missing_ok=True)
_pc_t0 = time.time()
rr = subprocess.run([sys.executable, '/kaggle/working/pc_runner.py', V3CODE, V3MOD, POOL_DIR, PC_DIR,
                     os.path.join(COMP, 'test.parquet'), '/kaggle/working/pc_lists.json', '4'],
                    capture_output=True, text=True, timeout=4 * 3600, env={**os.environ, 'PYTHONHASHSEED': '0'})
print(rr.stdout[-3000:]); print(rr.stderr[-3000:])
# EXP025 D4: the PubChem channel fails closed (the source continues with the base lists only)
if rr.returncode != 0 or not os.path.exists('/kaggle/working/pc_lists.json'):
    raise RuntimeError(f'PubChem channel failed: returncode={rr.returncode}')
PC = json.load(open('/kaggle/working/pc_lists.json'))
_pc_missing = sorted(set(map(str, EXP025_EXPECTED_IDS)) - set(PC))
if _pc_missing:
    raise RuntimeError(f'PubChem channel incomplete: missing={_pc_missing[:10]}')
EXP025_STAGE_RECEIPTS['pubchem_channel'] = {'expected': len(EXP025_EXPECTED_IDS), 'completed': len(PC), 'missing': len(_pc_missing),
    'returncode': rr.returncode, 'elapsed_s': round(time.time()-_pc_t0, 3)}
print('pubchem lists', len(PC), f'{time.time()-T0:.0f}s')
"""

C39_OLD_POP = "            print('poolpop failed', mid, repr(e))\n"
C39_NEW_POP = "            raise RuntimeError(f'pool popularity failed for {mid}: {e!r}')   # EXP025 D4: fail closed (the source prints and continues)\n"
C39_OLD_TAIL = "'''Keep ranked overflow for append-only final coverage.'''\n"
C39_NEW_TAIL = """# EXP025 D4: the main engine fails closed on any molecule error, with a coverage receipt
if n_err:
    raise RuntimeError(f'main engine had {n_err} unexpected molecule failures')
_base_empty = [str(m) for m, value in BASE.items() if not value[0]]
EXP025_STAGE_RECEIPTS['main_engine_and_ranker'] = {'expected': len(EXP025_EXPECTED_IDS), 'attempted': len(BASE),
    'completed': len(BASE)-len(_base_empty), 'unsupported': len(_base_empty), 'errors': n_err}
EXP025_STAGE_RECEIPTS['public_popularity'] = {'pool_rows': int(len(POOL_POP)), 'reranked_molecules': int(n_pp), 'weight': POOLPOP_MU}
'''Keep ranked overflow for append-only final coverage.'''
"""

C54_OLD_SRC = "V43_DATASET_SOURCES = ['dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets', 'dmitriigluzdov/casmi26-pubchem-popularity-prior', 'dmitriigluzdov/casmi26-natural-product-panel-benchmark', 'dmitriigluzdov/casmi26-natural-product-knowledge-table', 'dmitriigluzdov/casmi26-fold-safe-fpnet']"
C54_NEW_SRC = ("V43_DATASET_SOURCES = ['menoobedrosian/casmi26-attributed-v4g-reproduction-assets', 'menoobedrosian/casmi26-pubchem-popularity-prior', "
               "'menoobedrosian/casmi26-natural-product-panel-benchmark', 'menoobedrosian/casmi26-natural-product-knowledge-table', 'menoobedrosian/casmi26-fold-safe-fpnet']"
               "   # EXP025 D4: the private pinned snapshots of the same five datasets (same slugs)")

C28_OLD = """    gpu = subprocess.check_output(
        ['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], text=True).strip()
    assert gpu and gpu.strip(), gpu
"""
C28_NEW = """    if os.environ.get('EXP025_ALLOW_CPU') == '1':          # EXP025 D2 (local CPU fast-path proofs only; never set on Kaggle or on GPU rehearsals): record, do not assert
        try:
            gpu = subprocess.check_output(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], text=True).strip() or 'none'
        except Exception:
            gpu = 'none (CPU proof)'
    else:
        gpu = subprocess.check_output(
            ['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], text=True).strip()
        assert gpu and gpu.strip(), gpu
"""

STAGE_RECEIPT_CELL = """# EXP025 D5: stage receipt written inside the frozen pipeline process (the source keeps these health strings in memory only).
import json as _rj
def _rmeta(path):
    try:
        return _rj.load(open(path))
    except Exception as _e:
        return {'status': f'unreadable: {_e!r}'}
def _nonnull(scores):
    return sum(1 for v in scores.values() if isinstance(v, dict) and any(x is not None for x in v.values()))
_ice_meta, _gl_meta = _rmeta('/kaggle/working/ice_work/ice_out.json.meta.json'), _rmeta('/kaggle/working/gl_work/gl_out.json.meta.json')
_pick = lambda m: {k: m.get(k) for k in ('status', 'device', 'rdkit', 'n_mols_scored', 'n_mols_covered', 'n_scored', 'seconds')}
EXP025_STAGE_RECEIPTS['forward_models'] = {
    'ice_meta': _pick(_ice_meta), 'gl_meta': _pick(_gl_meta),
    'ice_health': ('ICE OK' if _ice_meta.get('status') == 'ok' and CLAW_ICE_HEALTH == 'ICE NOT RUN' else CLAW_ICE_HEALTH),
    'gl_health': ('GL OK' if _gl_meta.get('status') == 'ok' and CLAW_GL_HEALTH == 'GL NOT RUN' else CLAW_GL_HEALTH),
    'ice_nonnull_molecules': _nonnull(ICE_SCORES), 'gl_nonnull_molecules': _nonnull(GL_SCORES)}
EXP025_STAGE_RECEIPTS['n1'] = {'health': N1_HEALTH, 'eligible_molecules': len(N1_MIDS), 'gl_scored_molecules': len(globals().get('N1_GL_MIDS', [])),
                               'stats': globals().get('N1_STATS')}
EXP025_STAGE_RECEIPTS['v7c_frag_gap_molecules'] = len(globals().get('FRAG_GAP', {}))
EXP025_STAGE_RECEIPTS['e006'] = {k: FACTORIAL_REPORT.get(k) for k in ('window', 'ice_fallback', 'changed_rows', 'changed_top1', 'fallback_rows', 'fallback_finite_rows', 'n1_challenger')} \\
    if isinstance(globals().get('FACTORIAL_REPORT'), dict) else None
EXP025_STAGE_RECEIPTS['e2r2'] = globals().get('RANK2_REPORT') if not isinstance(globals().get('RANK2_REPORT'), dict) else {k: RANK2_REPORT.get(k) for k in list(RANK2_REPORT)[:20] if not isinstance(RANK2_REPORT.get(k), (list, dict))}
EXP025_STAGE_RECEIPTS['input'] = {'molecules': len(EXP025_EXPECTED_IDS), 'spectra': int(len(te)), 'order_canonicalized': EXP025_INPUT_ORDER_CHANGED}
if os.environ.get('EXP025_DUMP') == '1':
    # local evidence runs only: persist the post-stage state so downstream stages can be replayed on CPU (best effort)
    try:
        import pickle as _pk
        _pk.dump(dict(BASE=BASE, PC=PC, ENG=ENG, ICE_SCORES=ICE_SCORES, GL_SCORES=GL_SCORES, FRAG_GAP=globals().get('FRAG_GAP', {}), PREFUSION_LISTS=PREFUSION_LISTS,
                      FUSION_OVERFLOW=FUSION_OVERFLOW, BASE_TAIL_CANDIDATES=BASE_TAIL_CANDIDATES, N1_MIDS=N1_MIDS, N1_GL_MIDS=globals().get('N1_GL_MIDS', set()),
                      N1_STATS=globals().get('N1_STATS'), N1_HEALTH=N1_HEALTH, consts=dict(ALPHA=ALPHA, KRR=KRR, ICE_LAM=ICE_LAM, GL_LAM=GL_LAM, TOPN=TOPN, LIB_TAU=LIB_TAU, REL_TH=REL_TH)),
                 open('/kaggle/working/exp025_stage_dump.pkl', 'wb'))
        print('EXP025 stage dump written')
    except Exception as _dump_error:
        print('EXP025 stage dump skipped:', repr(_dump_error))
_rj.dump(EXP025_STAGE_RECEIPTS, open('/kaggle/working/exp025_stage_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
if EXP025_STAGE_RECEIPTS['forward_models']['ice_nonnull_molecules'] == 0 or EXP025_STAGE_RECEIPTS['forward_models']['gl_nonnull_molecules'] == 0:
    raise RuntimeError('EXP025 health: a forward-model stage returned no non-null scores')
print('EXP025 stage receipt', _rj.dumps(EXP025_STAGE_RECEIPTS, default=str)[:3000])
"""


def noh_stage_cell(w3: float, k: int, forward: bool, with_mirror: bool, elapsed_expr: str = 'time.monotonic() - NOTEBOOK_STARTED') -> str:
    stage_src = STAGE_SRC.read_text()
    model_text = FORMULA_MODEL.read_text()
    return f'''# ---- EXP025 NOH stage (fail open): third-engine candidates for molecules WITHOUT an [M+H]+ spectrum (EXP020 mf_stage.py + a molecule filter; settings frozen on half T, not retuned) ----
NOH_W3, NOH_K = {w3!r}, {k!r}
NOH_THIRD, NOH_RECEIPT = {{}}, dict(enabled=False)
NOH_STAGE_SRC = {stage_src!r}
NOH_STAGE_SHA256 = {sha_bytes(stage_src.encode())!r}
NOH_FORMULA_MODEL = {model_text!r}
NOH_FORMULA_MODEL_SHA256 = {sha_bytes(model_text.encode())!r}
try:
    import gc, hashlib, subprocess, pickle as _nohpk
    _noh_t0 = time.time()
    _noh_u = sorted(set(p.resolve() for p in Path('/kaggle/input').glob('**/exp020-universe-v1') if p.is_dir()))
    if len(_noh_u) != 1:
        raise RuntimeError(f'EXP025 expected one mounted exp020-universe-v1, found {{_noh_u}}')
    _noh_runner = ''
    if {with_mirror!r}:
        _noh_r = sorted(set(p.resolve() for p in Path('/kaggle/input').glob('**/exp020-mirror-v2') if p.is_dir()))
        if len(_noh_r) != 1:
            raise RuntimeError(f'EXP025 expected one mounted exp020-mirror-v2, found {{_noh_r}}')
        _noh_runner = str(_noh_r[0])
    if hashlib.sha256(NOH_STAGE_SRC.encode()).hexdigest() != NOH_STAGE_SHA256 or hashlib.sha256(NOH_FORMULA_MODEL.encode()).hexdigest() != NOH_FORMULA_MODEL_SHA256:
        raise RuntimeError('EXP025 stage source hash mismatch')
    _noh_adducts = te.groupby('molecule_id').adduct.agg(lambda s_: set(map(str, s_))).to_dict()
    _noh_mids = sorted(str(m) for m, a_ in _noh_adducts.items() if '[M+H]+' not in a_)
    os.makedirs('/kaggle/working/noh', exist_ok=True)
    open('/kaggle/working/noh/noh_stage.py', 'w').write(NOH_STAGE_SRC)
    open('/kaggle/working/noh/formula_model.json', 'w').write(NOH_FORMULA_MODEL)
    _nohpk.dump(dict(BASE={{m: (list(BASE[m][0][:60]), list(BASE[m][1][:60]), BASE[m][2]) for m in BASE}}, PC=PC, ENG=ENG, FORM={{}}), open('/kaggle/working/noh/dump.pkl', 'wb'))
    _noh_elapsed = {elapsed_expr}
    _noh_budget = int(max(300, min(9000, 6.0 * 3600 - _noh_elapsed)))       # the stage must end by 6 h of the 9 h session; molecules not reached keep the base lists (receipt)
    _noh_cfg = dict(mids=_noh_mids, test=os.path.join(COMP, 'test.parquet'), dump='/kaggle/working/noh/dump.pkl', universe=str(_noh_u[0]), fp_bits=os.path.join(POOL_DIR, 'fp_bits.npy'),
                    v3code=V3CODE, v3models=V3MOD, probe_core='/kaggle/working/probe_core2.py', runner_pkg=_noh_runner, site='/kaggle/working/ice_site',
                    wheels=os.path.join(os.path.dirname(find('casmi26-iceberg/**/ice_runner.py')), 'wheels'), formula_model='/kaggle/working/noh/formula_model.json', out='/kaggle/working/noh',
                    budget_s=_noh_budget, nmax={NOH_SETTINGS['nmax']}, a0={NOH_SETTINGS['a0']}, a={NOH_SETTINGS['a']}, b={NOH_SETTINGS['b']}, agg={NOH_SETTINGS['agg']!r}, two_step_x={NOH_SETTINGS['two_step_x']},
                    max_spectra={NOH_SETTINGS['max_spectra']}, forward={forward!r}, device='cuda',
                    workers=max(1, (len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else (os.cpu_count() or 4)) - 1), order='lib_max', max_molecules=0, group={NOH_SETTINGS['group']})
    json.dump(_noh_cfg, open('/kaggle/working/noh/cfg.json', 'w'))
    gc.collect()
    try:
        import torch as _nohtorch
        _nohtorch.cuda.empty_cache()
    except Exception:
        pass
    _noh_run = subprocess.run([sys.executable, '/kaggle/working/noh/noh_stage.py', '/kaggle/working/noh/cfg.json'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              timeout=_noh_budget + 900, env={{**os.environ, 'PYTHONHASHSEED': '0'}})
    print(_noh_run.stdout[-2500:])
    NOH_RECEIPT = json.load(open('/kaggle/working/noh/mf_receipt.json'))
    _noh_lists = json.load(open('/kaggle/working/noh/mf_lists.json')) if os.path.exists('/kaggle/working/noh/mf_lists.json') else {{}}
    NOH_THIRD = {{str(m): list(v['all']['smiles'][:NOH_K]) for m, v in _noh_lists.items() if str(m) in set(_noh_mids) and v.get('all', {{}}).get('smiles')}}
    NOH_RECEIPT.update(enabled=True, noh_molecules=len(_noh_mids), third_engine_molecules=len(NOH_THIRD), seconds=round(time.time() - _noh_t0, 1), w3=NOH_W3, k=NOH_K, budget_s=_noh_budget,
                       stage_sha256=NOH_STAGE_SHA256)
    print('EXP025 NOH stage done', {{k_: NOH_RECEIPT.get(k_) for k_ in ('noh_molecules', 'prepared', 'scored', 'failed_open', 'not_reached', 'third_engine_molecules', 'seconds', 'fatal')}}, flush=True)
except BaseException as _noh_error:        # fail open: the base lists stay (BaseException so that even a SystemExit in a helper cannot end the run); the receipt says so
    if isinstance(_noh_error, KeyboardInterrupt):
        raise
    print('EXP025 NOH stage failed open ->', repr(_noh_error)[:500], flush=True)
    NOH_THIRD = {{}}
    NOH_RECEIPT = dict(enabled=False, error=repr(_noh_error)[:500])
EXP025_STAGE_RECEIPTS['noh'] = {{k_: v_ for k_, v_ in NOH_RECEIPT.items() if k_ not in ('errors', 'tb')}}
EXP025_STAGE_RECEIPTS['noh']['errors_sample'] = dict(list((NOH_RECEIPT.get('errors') or {{}}).items())[:20])
'''


def patch_frozen(frozen: dict, fix: dict | None = None) -> dict:
    cells = frozen["cells"]
    assert len(cells) == 59
    def edit(i: int, fn):
        text = src(cells[i])
        cells[i]["source"] = fn(text)
    edit(28, lambda t: replace_once(t, C28_OLD, C28_NEW, "frozen cell 28 preflight"))
    edit(30, lambda t: C30_NEW)
    edit(32, lambda t: replace_once(t, ENG_OLD, ENG_NEW, "frozen cell 32 engine 2"))
    edit(34, lambda t: replace_once(t, PC_OLD, PC_NEW, "frozen cell 34 pubchem channel"))
    edit(39, lambda t: replace_once(replace_once(t, C39_OLD_POP, C39_NEW_POP, "frozen cell 39 poolpop"), C39_OLD_TAIL, C39_NEW_TAIL, "frozen cell 39 tail"))
    edit(54, lambda t: replace_once(t, C54_OLD_SRC, C54_NEW_SRC, "frozen cell 54 dataset sources"))
    if fix:
        import noh_replay as NR
        i49 = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "Independent experimental overlay" in src(c))
        i52 = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "def _factorial_entry" in src(c))
        cells[i49]["source"] = NR.patch_c49(src(cells[i49]))
        cells[i52]["source"] = NR.patch_c52(src(cells[i52]))
        cells.insert(i49, {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": noh_stage_cell(fix["w3"], fix["k"], fix["forward"], fix["forward"])})
    cells.append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": STAGE_RECEIPT_CELL})
    for c in cells:
        if c["cell_type"] == "code":
            ast.parse("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))))
    return frozen


# ------------------------------------------------------------------------------------------------------- driver cells ---
FLATTENED = {"casmi-spectrum-model-v1": "casmi_spectrum_model_v1/"}   # Kaggle extracts a dataset made of one folder into the dataset root, so that snapshot's files sit one level up


def snapshot_path(slug: str, path: str) -> str:
    prefix = FLATTENED.get(slug)
    return path[len(prefix):] if prefix and path.startswith(prefix) else path


def asset_rows() -> list[tuple]:
    manifest = json.loads(MANIFEST.read_text())
    rows = []
    for slug in SNAPSHOT_SLUGS:
        for r in manifest[DS_DIR[slug]]:
            rows.append((slug, snapshot_path(slug, r["path"]), int(r["bytes"]), r["sha256"]))
    for mount in WHEEL_MOUNTS:
        for r in manifest[mount]:
            rows.append((mount, r["path"], int(r["bytes"]), r["sha256"]))
    return rows


def fix_asset_rows(fix: dict | None) -> list[tuple]:
    """Mounted files of the NOH stage's own datasets (EXP020 universe; the Mirror runner for the MIR arm), from their MANIFEST.json (sizes + sha256)."""
    rows: list[tuple] = []
    if not fix:
        return rows
    for mount, root in (("exp020-universe-v1", UNIVERSE_DIR),) + ((("exp020-mirror-v2", MIRROR_DIR),) if fix["forward"] else ()):
        man = json.loads((root / "MANIFEST.json").read_text())["files"]
        for rel, v in sorted(man.items()):
            if rel != "dataset-metadata.json":
                rows.append((mount, rel, int(v["bytes"]), v["sha256"]))
        rows.append((mount, "MANIFEST.json", (root / "MANIFEST.json").stat().st_size, digest(root / "MANIFEST.json")))
    return rows


def integrity_cell(rows: list[tuple], mounts: list[str]) -> str:
    return f'''# ---- EXP025 deployment integrity layer (D1): every mounted file of the pinned private snapshots is verified (size + sha256) and the file sets must match; fail closed. ----
_EXP025_MOUNTS = {json.dumps(mounts)}
_EXP025_ASSETS = {rows!r}
_EXP025_OWNER = {OWNER!r}

def _exp025_dataset_root(name):
    cands = [INPUT / name] if (INPUT / name).is_dir() else []
    cands += [p for p in (INPUT / 'datasets' / _EXP025_OWNER).glob(name) if p.is_dir()]
    cands = sorted(set(p.resolve() for p in cands))
    if len(cands) != 1:
        cands = sorted(set(p.resolve() for p in INPUT.glob(f'**/{{name}}') if p.is_dir()))
    if len(cands) != 1:
        raise RuntimeError(f'EXP025 expected exactly one mounted {{name!r}} dataset, found {{cands}}')
    return cands[0]

EXP025_ASSET_ROOTS = {{name: _exp025_dataset_root(name) for name in _EXP025_MOUNTS}}
EXP025_ASSET_FILES, _exp025_t = [], time.time()
for _name in _EXP025_MOUNTS:
    _expected = {{r[1]: r for r in _EXP025_ASSETS if r[0] == _name}}
    _root = EXP025_ASSET_ROOTS[_name]
    _have = {{str(p.relative_to(_root)) for p in _root.rglob('*') if p.is_file() and p.name != 'dataset-metadata.json'}}
    _extra, _missing = sorted(_have - set(_expected)), sorted(set(_expected) - _have)
    if _extra or _missing:
        raise RuntimeError(f'EXP025 mounted file set differs for {{_name}}: extra={{_extra[:5]}} missing={{_missing[:5]}}')
    for _rel, (_ds, _r, _bytes, _expected_hash) in sorted(_expected.items()):
        _path = _root / _rel
        if _path.stat().st_size != _bytes:
            raise RuntimeError(f'EXP025 mounted asset size mismatch: {{_path}}')
        _h = hashlib.sha256()
        with open(_path, 'rb') as _stream:
            for _block in iter(lambda: _stream.read(1 << 23), b''):
                _h.update(_block)
        if _h.hexdigest() != _expected_hash:
            raise RuntimeError(f'EXP025 mounted asset hash mismatch: {{_path}}')
        EXP025_ASSET_FILES.append({{'dataset': _name, 'path': _rel, 'bytes': _bytes, 'sha256': _expected_hash}})
print('EXP025 verified mounted assets', len(EXP025_ASSET_FILES), sum(r['bytes'] for r in EXP025_ASSET_FILES), f'{{time.time()-_exp025_t:.0f}}s')
for _thread_var in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[_thread_var] = '8'
# ---- /integrity layer -----------------------------------------------------------------------------------------------------------------------------------------------
'''


def guard_cell(fixture_manifest_sha: str, arm: str, preseed_text: str, wheel_text: str) -> str:
    fastpath_source = FASTPATH.read_text()
    ast.parse(fastpath_source)
    slug = arm.lower()
    return f'''# EXP025 {arm}: visible-fixture quota-saving guard (library-independent; see experiments/exp014/fastpath.py) + commit-time forward-model environment smoke (D3).
import platform
EXP017_ARM = "{arm}"
EXP017_EXPECTED_FIXTURE = {json.dumps(EXPECTED_FIXTURE, sort_keys=True)}
EXP017_ASSET_MANIFEST_SHA256 = "{fixture_manifest_sha}"
_exp017_cands = sorted(set(p.resolve() for p in INPUT.glob('**/exp025-fixture-{slug}') if p.is_dir()))
if len(_exp017_cands) != 1:
    raise RuntimeError(f'EXP025 expected one fixture asset mount, found {{_exp017_cands}}')
EXP017_ASSET_ROOT = _exp017_cands[0]
def _sha256(path, n=1 << 22):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(n), b''):
            h.update(b)
    return h.hexdigest()
_exp017_manifest_path = EXP017_ASSET_ROOT / 'FIXTURE_MANIFEST.json'
if _sha256(_exp017_manifest_path) != EXP017_ASSET_MANIFEST_SHA256:
    raise RuntimeError('EXP025 fixture manifest hash mismatch')
EXP017_ASSET_MANIFEST = json.loads(_exp017_manifest_path.read_text())
for _rel, _exp in EXP017_ASSET_MANIFEST['files'].items():
    _p = EXP017_ASSET_ROOT / _rel
    if not _p.is_file() or _p.stat().st_size != _exp['bytes'] or _sha256(_p) != _exp['sha256']:
        raise RuntimeError(f'EXP025 fixture asset mismatch: {{_p}}')
_te_fix = pd.read_parquet(COMP / 'test.parquet').sort_values(['molecule_id', 'spectrum_id'], kind='mergesort').reset_index(drop=True)
EXP025_EXPECTED_IDS = sorted(_te_fix.molecule_id.astype(str).unique())
_EXP017_FASTPATH_SOURCE = {fastpath_source!r}
_exp017_fp = {{}}
exec(compile(_EXP017_FASTPATH_SOURCE, 'exp014_fastpath.py', 'exec'), _exp017_fp)
_exp017_observed = _exp017_fp['observe'](COMP / 'test.parquet', COMP / 'sample_submission.csv', _te_fix, EXP025_EXPECTED_IDS)
EXP017_DECISION = _exp017_fp['decide_fast_commit'](os.environ, _exp017_observed, EXP017_EXPECTED_FIXTURE)
EXP017_FAST_COMMIT = EXP017_DECISION['fast']
_exp025_ids_sha = hashlib.sha256(json.dumps(EXP025_EXPECTED_IDS, separators=(',', ':')).encode()).hexdigest()
if EXP017_FAST_COMMIT:
    _fixture = EXP017_ASSET_ROOT / 'fixture_{arm}.csv'
    if not _fixture.is_file():
        raise RuntimeError(f'EXP025 fast-path fixture is absent: {{_fixture}}')
    shutil.copyfile(_fixture, ROOT / 'submission.csv')
    _receipt = {{
        'experiment': 'EXP025', 'arm': EXP017_ARM, 'status': 'ok', 'path': 'fast_commit', 'molecule_ids_sha256': _exp025_ids_sha,
        'submission_sha256': _sha256(ROOT / 'submission.csv'), 'fixture_manifest_sha256': EXP017_ASSET_MANIFEST_SHA256, 'fast_path_decision': EXP017_DECISION,
        'assets': {{'files': len(EXP025_ASSET_FILES), 'bytes': sum(r['bytes'] for r in EXP025_ASSET_FILES)}}}}
    json.dump(_receipt, open(ROOT / 'exp017_receipt.json', 'w'), indent=2, sort_keys=True)
    print('EXP025 fast commit staged', _receipt)
    # commit-time forward-model environment smoke: the source's own site preparation, then ICEBERG and GLACIER on toy molecules
    import glob as _sg
    def find(pattern):
        hits = sorted(_sg.glob(f'{{INPUT}}/**/{{pattern}}', recursive=True), key=len)
        if not hits:
            raise FileNotFoundError(pattern)
        return hits[0]
    from pip._vendor.packaging.tags import sys_tags as _sys_tags
    _preseed_ns = {{'os': os, 'sys': sys, 'glob': _sg, 'find': find}}
    exec(compile({wheel_text!r}.replace('/kag' + 'gle/input', str(INPUT)), 'frozen_simulator_wheel', 'exec'), _preseed_ns)
    exec(compile({preseed_text!r}, 'frozen_preseed', 'exec'), _preseed_ns)
    _s_ice_pkg = os.path.dirname(find('casmi26-iceberg/**/ice_runner.py'))
    _s_gl_pkg = os.path.dirname(find('casmi26-glacier/**/gl_runner.py'))
    sys.path.append(_s_ice_pkg)
    import fuse as _s_ice_fuse
    sys.path.append(_s_gl_pkg)
    import gl_fuse as _s_gl_fuse
    _preseed_ns['simulator_rdkit_wheel'] = _preseed_ns['simulator_rdkit_wheel']
    _preseed_ns['_claw_preseed_site'](_s_ice_pkg, str(ROOT / 'ice_site'))
    _SMOKE_CANDS = ['CN1C=NC2=C1C(=O)N(C(=O)N2C)C', 'CC(=O)OC1=CC=CC=C1C(=O)O', 'CC(C)CC1=CC=C(C=C1)C(C)C(=O)O', 'OC(=O)C1=CC=CC=C1O', 'C1=CC=C2C(=C1)C=CC=C2', 'CCO']
    _s_pos = _te_fix[_te_fix.adduct == '[M+H]+'].molecule_id.drop_duplicates().tolist()[:2]
    _s_items = _s_ice_fuse.build_ice_input(_te_fix, {{m: list(_SMOKE_CANDS) for m in _s_pos}})
    _s_ice = _s_ice_fuse.run_ice(_s_ice_pkg, _s_items, workdir=str(ROOT / 'smoke_ice'), device='cuda', budget_s=240, site=str(ROOT / 'ice_site'), extra_args=['--any-rdkit'])
    _s_gl = _s_gl_fuse.run_gl(_s_gl_pkg, [dict(it, spectra=[s for s in it['spectra'] if s.get('adduct') == '[M+H]+']) for it in _s_items], workdir=str(ROOT / 'smoke_gl'),
                              device='cuda', budget_s=240, site=str(ROOT / 'ice_site'), wheels=os.path.join(_s_ice_pkg, 'wheels'), extra_args=['--any-rdkit'])
    _s_meta = {{k: json.load(open(ROOT / f'smoke_{{k}}/{{k}}_out.json.meta.json')) for k in ('ice', 'gl')}}
    _s_n = {{'ice': sum(v is not None for row in _s_ice.values() for v in row.values()), 'gl': sum(v is not None for row in _s_gl.values() for v in row.values())}}
    for _k, _m in _s_meta.items():
        if (str(_m.get('status')).lower() != 'ok' or _m.get('errors') or not _s_pos or _s_n[_k] == 0
                or (not str(_m.get('device', '')).startswith('cuda') and os.environ.get('EXP025_ALLOW_CPU') != '1') or _m.get('rdkit') != '2025.03.6'):
            raise RuntimeError(f'EXP025 commit-time {{_k}} smoke failed: {{_m}} scores={{_s_n[_k]}}')
    _receipt['forward_smoke'] = {{'status': 'ok', 'python': platform.python_version(), 'scores': _s_n,
                                 'ice': {{k: _s_meta['ice'].get(k) for k in ('status', 'device', 'rdkit', 'n_mols_scored', 'seconds')}},
                                 'gl': {{k: _s_meta['gl'].get(k) for k in ('status', 'device', 'rdkit', 'n_mols_scored', 'seconds')}}}}
    json.dump(_receipt, open(ROOT / 'exp017_receipt.json', 'w'), indent=2, sort_keys=True)
    print('EXP025 forward smoke ok', _receipt['forward_smoke'])
else:
    print('EXP025 full path selected', {{'molecule_ids_sha256': _exp025_ids_sha, 'decision': EXP017_DECISION}})
'''


def receipt_cell(arm: str) -> str:
    return f'''# EXP025 {arm}: validate the final output, write the machine-readable receipt (D5).
from rdkit import Chem as _VChem
_final = pd.read_csv(ROOT / 'submission.csv', dtype=str, keep_default_na=False)
if list(_final.columns) != ['molecule_id', 'smiles'] or _final.molecule_id.tolist() != SAMPLE_IDS:
    raise RuntimeError('submission.csv schema or molecule IDs differ from the interface contract')
_lengths, _bad = [], []
for _row in _final.itertuples(index=False):
    _smiles = [x for x in str(_row.smiles).split(';') if x]
    _lengths.append(len(_smiles))
    if not 1 <= len(_smiles) <= 25:
        raise RuntimeError(f'invalid output length for {{_row.molecule_id}}: {{len(_smiles)}}')
    for _value in _smiles:
        if _VChem.MolFromSmiles(_value) is None:
            _bad.append((str(_row.molecule_id), _value))
if _bad:
    raise RuntimeError(f'invalid outputs: {{_bad[:3]}}')
shutil.copyfile(ROOT / 'submission.csv', ROOT / f'submission_{{EXP017_ARM}}.csv')

def _load(name):
    try:
        return json.loads((ROOT / name).read_text())
    except Exception as _e:
        return {{'status': f'unreadable: {{_e!r}}'}}

_stage = _load('exp025_stage_receipt.json')
_frozen = _load('execution_receipt.json')
_merge = _load('merge_report.json')
_para = _load('spectral_parallax_report.json')
_nf = pd.read_parquet(ROOT / 'neural_candidate_features.parquet')
_act = _nf[_nf.processed.astype(bool)]
_receipt = {{
    'experiment': 'EXP025', 'arm': EXP017_ARM, 'path': 'full', 'status': 'ok',
    'source': 'busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way', 'source_notebook_sha256': '{SRC_SHA}', 'frozen_pipeline_sha256_source': '{FROZEN_SHA}',
    'frozen_pipeline_sha256_run': FROZEN_SHA256,
    'input': {{'molecules': len(SAMPLE_IDS), 'fast_path_decision': EXP017_DECISION, 'is_rerun': bool(IS_RERUN)}},
    'config': {{'VARIANT': VARIANT, 'CUSTOM': CUSTOM, 'RRF_OFFSET': RRF_OFFSET, 'PHYSICAL': PHYSICAL, 'PROVENANCE': PROVENANCE, 'FRAG_ON_V2': FRAG_ON_V2}},
    'frozen_execution_receipt': {{k: _frozen.get(k) for k in ('is_full_run', 'processed_molecules', 'candidate_promotion_fix', 'mode')}},
    'stages': _stage,
    'driver_stages': [(n, round(s, 1), st) for n, s, st in STAGES],
    'neural': {{'candidates_scored': int(len(_act)), 'molecules': int(_act.molecule_id.nunique()),
               'molecules_all_spectra_ok': int(_act.groupby('molecule_id').neural_ok.all().sum()), 'outsiders_ok': bool(OUTSIDERS_OK)}},
    'fragment_check': {{k: _para.get(k) for k in ('status', 'error', 'changed_rows', 'top1_changed', 'tail_changed', 'adjacent_swaps', 'control_restored')}},
    'merge': {{k: _merge.get(k) for k in ('status', 'rows', 'merged', 'leader_moves', 'skipped', 'skipped_leader_moves', 'output_equals_custom', 'exception')}},
    'output': {{'rows': len(_final), 'min_identities': min(_lengths), 'max_identities': max(_lengths), 'sha256': _sha256(ROOT / 'submission.csv')}},
    'runtime': {{'rdkit': rdkit.__version__ if 'rdkit' in globals() else None, 'python': platform.python_version(), 'gpu': GPU, 'elapsed_s': round(time.time() - NB_T0, 3)}},
    'assets': {{'files': len(EXP025_ASSET_FILES), 'bytes': sum(r['bytes'] for r in EXP025_ASSET_FILES),
               'manifest_sha256': hashlib.sha256(json.dumps(EXP025_ASSET_FILES, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}},
}}
if str(_merge.get('status')) != 'applied':
    _receipt['status'] = 'degraded: merge ' + str(_merge.get('status'))
if str(_para.get('status', _para.get('error', ''))).startswith(('error', 'skipped')) or _para.get('error'):
    _receipt['status'] = 'degraded: fragment check ' + str(_para.get('status', _para.get('error')))
json.dump(_receipt, open(ROOT / 'exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP025 receipt', json.dumps(_receipt, indent=2, default=str)[:9000])
'''


MATERIALISE_OLD = """    FROZEN = CODE / 'frozen_0465.ipynb'
    FROZEN.write_bytes(base64.b64decode(FROZEN_B64))
    assert hashlib.sha256(FROZEN.read_bytes()).hexdigest() == FROZEN_SHA256, 'Pinned pipeline source differs'
"""
MATERIALISE_NEW = """    FROZEN = CODE / 'frozen_0465.ipynb'
    FROZEN.write_bytes(base64.b64decode(FROZEN_B64))
    assert hashlib.sha256(FROZEN.read_bytes()).hexdigest() == FROZEN_SHA256, 'Pinned pipeline source differs'
    # EXP025 D7 (local rehearsals only; the variable is never set on Kaggle): the frozen pipeline holds literal Kaggle paths inside the base64 blob that the local runner's
    # text substitution cannot reach, so they are rewritten here after the hash check, and the runner is pointed at the rewritten file (its own hash).
    if os.environ.get('EXP012_INPUT_ROOT'):
        _k = '/kag' + 'gle'
        _text = FROZEN.read_text().replace(_k + '/input', os.environ['EXP012_INPUT_ROOT']).replace(_k + '/working', str(ROOT))
        FROZEN = CODE / 'frozen_0465_local.ipynb'
        FROZEN.write_text(_text)
        FROZEN_SHA256 = hashlib.sha256(FROZEN.read_bytes()).hexdigest()
"""


def build(visible_csv: Path, out: Path, note: str, arm: str = "A0", fix: dict | None = None) -> dict:
    if digest(SRC_NB) != SRC_SHA:
        raise RuntimeError("pinned source notebook hash changed")
    source = json.loads(SRC_NB.read_text())
    cells = source["cells"]
    assert len(cells) == 22
    # --- the frozen pipeline: decode, verify, patch, re-embed ------------------------------------------------------------------
    c8 = src(cells[8])
    m = re.search(r"^FROZEN_B64 = '([A-Za-z0-9+/=]+)'$", c8, re.M)
    frozen_raw = base64.b64decode(m.group(1))
    if sha_bytes(frozen_raw) != FROZEN_SHA:
        raise RuntimeError("frozen pipeline hash differs from the audited one")
    frozen = patch_frozen(json.loads(frozen_raw), fix)
    # frozen text for the commit smoke helpers (before patching these cells are unchanged)
    orig = json.loads(frozen_raw)
    wheel_text = re.search(r"def simulator_rdkit_wheel\(pkg\):\n.*?        f'and this platform is required for ICEBERG/GLACIER; candidates: \{bundled \+ external\}'\)\n", src(orig["cells"][26]), re.S)
    preseed = re.search(r"def _claw_preseed_site\(pkg, site\):\n.*?    return want\n", src(orig["cells"][41]), re.S)
    if not wheel_text or not preseed:
        raise RuntimeError("simulator wheel / preseed functions not found in the frozen pipeline")
    new_raw = (json.dumps(frozen, indent=1, ensure_ascii=False) + "\n").encode()
    new_sha = sha_bytes(new_raw)
    new_b64 = base64.b64encode(new_raw).decode()
    c8_new = replace_once(c8, f"FROZEN_SHA256 = '{FROZEN_SHA}'", f"FROZEN_SHA256 = '{new_sha}'", "pinned frozen sha")
    c8_new = c8_new.replace(m.group(1), new_b64) if c8_new.count(m.group(1)) == 1 else (_ for _ in ()).throw(RuntimeError("frozen blob anchor"))
    c9_new = replace_once(src(cells[9]), MATERIALISE_OLD, MATERIALISE_NEW, "materialise_sources")
    c9_new = replace_once(c9_new, "    global FROZEN\n", "    global FROZEN, FROZEN_SHA256\n", "materialise global")

    # --- fixture dataset -----------------------------------------------------------------------------------------------------
    slug = arm.lower()
    fixture_dir = out / f"fixture_{slug}"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    fixture_file = f"fixture_{arm}.csv"
    (fixture_dir / fixture_file).write_bytes(visible_csv.read_bytes())
    fx_manifest = {"arm": arm, "schema": "exp017-fixture-v1", "source_run": note,
                   "files": {fixture_file: {"bytes": (fixture_dir / fixture_file).stat().st_size, "sha256": digest(fixture_dir / fixture_file)}}}
    (fixture_dir / "FIXTURE_MANIFEST.json").write_text(json.dumps(fx_manifest, indent=2, sort_keys=True) + "\n")
    (fixture_dir / "dataset-metadata.json").write_text(json.dumps({
        "title": f"EXP025 fixture {arm}", "id": f"{OWNER}/exp025-fixture-{slug}", "licenses": [{"name": "other"}],
        "description": f"Private EXP025 {arm} visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
    fx_sha = digest(fixture_dir / "FIXTURE_MANIFEST.json")

    rows = asset_rows() + fix_asset_rows(fix)
    mounts = SNAPSHOT_SLUGS + WHEEL_MOUNTS + (["exp020-universe-v1"] + (["exp020-mirror-v2"] if fix['forward'] else []) if fix else [])
    out_cells: list[dict] = [md_cell(
        f"# EXP025 {arm}: busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way, reproduced with packaging-only deviations\n\n"
        f"Source notebook sha256 `{SRC_SHA}` (public .477 per its own text; its credits are in the cells below, unchanged). Deviations (all packaging; the scientific code is the source's): "
        "D1 integrity layer (asset size + sha256 verification of private pinned snapshots, fail closed); D3 uniform full-input execution with canonical input order (frozen cell 30) and the "
        "visible-fixture fast path with a commit-time forward-model smoke instead of the 12-molecule commit smoke; D4 engine 2, the PubChem channel and the main engine fail closed with receipts; "
        "D5 final receipt, optional local stage dump; D6 cells that run the pipeline sit under the fast-path switch; D7 local-rehearsal path rewrite (never active on Kaggle).\n\n---\n")]
    for i in range(0, 11):
        text = {8: c8_new, 9: c9_new}.get(i, src(cells[i]))
        out_cells.append(md_cell(text) if cells[i]["cell_type"] == "markdown" else code_cell(text))
        if i == 2:
            out_cells.append(code_cell(integrity_cell(rows, mounts)))
    out_cells.append(code_cell(guard_cell(fx_sha, arm, preseed.group(0), wheel_text.group(0))))
    for i in range(11, 22):
        text = src(cells[i])
        if cells[i]["cell_type"] == "markdown":
            out_cells.append(md_cell(text))
        else:
            out_cells.append(code_cell(wrap_cell(text)))
    out_cells.append(code_cell(wrap_cell(receipt_cell(arm))))

    nb = {k: v for k, v in source.items() if k != "cells"}
    nb["cells"] = out_cells
    folder = out / "kaggle"
    folder.mkdir(exist_ok=True)
    nb_path = folder / f"exp025_{slug}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((REPO / "experiments/exp024/manifests/kernel_metadata_template.json").read_text())
    meta.update({"id": f"{OWNER}/exp025-{slug}", "title": f"EXP025 {arm}", "code_file": nb_path.name,
                 "dataset_sources": DATASET_SOURCES + ([f"{OWNER}/exp020-universe-v1"] + ([f"{OWNER}/exp020-mirror-v2"] if fix["forward"] else []) if fix else []) + [f"{OWNER}/exp025-fixture-{slug}"]})
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    wrapped = sum(1 for c in out_cells if c["cell_type"] == "code" and src(c).startswith("if not "))
    exec_fallback = [i for i, c in enumerate(out_cells) if "exp025_cell" in src(c)]
    record = {"arm": arm, "notebook": str(nb_path), "notebook_sha256": digest(nb_path), "kernel_metadata_sha256": digest(folder / "kernel-metadata.json"), "kernel": meta["id"],
              "source_sha256": SRC_SHA, "frozen_sha256_source": FROZEN_SHA, "frozen_sha256_packaged": new_sha, "fixture_dataset": f"{OWNER}/exp025-fixture-{slug}",
              "fixture_manifest_sha256": fx_sha, "fixture_file_sha256": fx_manifest["files"][fixture_file]["sha256"], "fixture_dir": str(fixture_dir), "source_note": note,
              "dataset_sources": meta["dataset_sources"], "expected_assets": len(rows), "expected_asset_bytes": sum(r[2] for r in rows), "cells": len(out_cells),
              "wrapped_cells": wrapped, "exec_fallback_cells": exec_fallback, "fix": fix}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("bootstrap", "final"))
    ap.add_argument("--visible-csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--arm", default="A0")
    ap.add_argument("--fix", default=None, choices=("FP", "MIR"), help="add the NOH third-engine stage (FP: fingerprint + prior, CPU; MIR: + Mirror on native adducts)")
    ap.add_argument("--w3", type=float, default=None)
    ap.add_argument("--k", type=int, default=25)
    a = ap.parse_args()
    fix = None
    if a.fix:
        fix = dict(kind=a.fix, w3=a.w3 if a.w3 is not None else (1.0 if a.fix == "FP" else 2.0), k=a.k, forward=(a.fix == "MIR"))
    rec = build(a.visible_csv, a.out, a.note or ("placeholder fixture (bootstrap)" if a.mode == "bootstrap" else "host sample_submission.csv as the placeholder fixture"), a.arm, fix)
    print(json.dumps({k: v for k, v in rec.items() if k != "dataset_sources"}, indent=2))


if __name__ == "__main__":
    main()
