"""Build the EXP017 F1 / F3 notebooks from the frozen EXP013 P-control package.

Base   : EXP013 P-control notebook f15716d2... (pins scientific notebook ae501819...).
Edit 1 : remove the E (exhaustive-retrieval) arm: runner/module constants, the exhaustive stage in
         cell 13, the E replay appended to cell 19 and the control-alias cell.
Edit 2 : V18 (bobthebot369/enveda-casmi-2026-v18-sovereign-zenith) logic ported verbatim, every inserted
         block asserted to be a substring of the pinned V18 source and hashed:
           - cell 8  : the PubChem worker carries S and top_pop out of the worker
           - cell 15 : BASE_ICE = False
           - cell 17 : promotion rule (S_TAU, POP_TAU, promote(), the OR condition)
           - cell 19 : CELL19_ICE = False (post-fusion re-rank = GLACIER alone)
         NOT ported: V18's CLAW cp313 site pre-seed (our EXP013 forward-site repair is the validated
         equivalent), its health prints, and the DreaMS tail injection (dead code: its dataset is not
         attached and the block is wrapped in try/except).
F3     : F1 with the EXP016 Mirror in the GLACIER slot (see build_f3_stage).
Then the visible-fixture fast-commit guard (library-independent, experiments/exp014/fastpath.py) is
inserted after the canonical-input cell and every later code cell is wrapped in `if not FAST:`.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP14 = ROOT / "experiments/exp014"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017")
CTRL = Path(
    "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013/"
    "deployment/control/exp013_parent_control.ipynb"
)
CTRL_METADATA = CTRL.with_name("kernel-metadata.json")
V18 = PRIVATE / "sources/v18/enveda-casmi-2026-v18-sovereign-zenith.ipynb"
CTRL_SHA = "f15716d2a79df5ad4d54706507bb264f68a7c4721591893c556a00ca3632c293"
V18_SHA = "125f1850e10272cadbb58f6954fae00bf478a9a47529be4456731ad8328f21d4"
EXPECTED_FIXTURE = {
    "source_test_sha256": "2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0",
    "source_sample_sha256": "34c45718efeb03b9d130c7f1ed5a1a72f92c8818479a49d5feef08b5a9f18e04",
    "content_sha256": "9a7502056c82d06356a7f39a8b3b02aeee279a6984a32313ed4c327bc2108e35",
    "molecule_ids_sha256": "3fb6612fa6af13dfbaba24fe05f705b86627ec3451a17130ef53a44d5328a04c",
}


def fixture_dataset(arm: str) -> str:
    """One immutable private dataset per arm (a shared mutable dataset would break the pinned manifest hash)."""
    return f"exp017-fixture-{arm.lower()}"


MIRROR_DATASET = "exp017-mirror-v1"
MIRROR_SLUG = f"menoobedrosian/{MIRROR_DATASET}"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def src(cell: dict) -> str:
    return "".join(cell["source"])


def code_cell(text: str) -> dict:
    ast.parse(text)
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": text}


def md_cell(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text}


def replace_once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"{what}: expected one anchor match, got {text.count(old)}: {old[:80]!r}")
    return text.replace(old, new)


def v18_block(v18_cell: str, start: str, end: str, what: str, include_end: bool = True) -> str:
    """Verbatim V18 slice [start, end]; must occur exactly once."""
    if v18_cell.count(start) != 1:
        raise RuntimeError(f"V18 {what}: start anchor count {v18_cell.count(start)}")
    i = v18_cell.index(start)
    j = v18_cell.index(end, i)
    block = v18_cell[i : j + (len(end) if include_end else 0)]
    if block not in v18_cell:
        raise RuntimeError(f"V18 {what}: block is not verbatim")
    return block


# --------------------------------------------------------------------------------------- E-arm removal ---
def remove_e_arm_cell8(text: str) -> str:
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    drop = set()
    for node in tree.body:
        seg = "".join(lines[node.lineno - 1 : node.end_lineno])
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("EXHAUSTIVE_RUNNER", "EXP013_RETRIEVAL"):
            drop.update(range(node.lineno - 1, node.end_lineno))
        if "pc_exhaustive_runner.py" in seg or "exp013_retrieval.py" in seg:
            drop.update(range(node.lineno - 1, node.end_lineno))
    out = "".join(line for i, line in enumerate(lines) if i not in drop)
    if "EXHAUSTIVE_RUNNER" in out or "EXP013_RETRIEVAL" in out or "pc_exhaustive" in out:
        raise RuntimeError("E-arm remnants in cell 8")
    return out


def remove_e_arm_cell13(text: str) -> str:
    marker = "\n# EXP013 freezes the unmodified parent inputs before either forward replay.\n"
    if text.count(marker) != 1:
        raise RuntimeError("cell 13 E-arm marker missing")
    out = text[: text.index(marker)]
    for token in ("exhaustive", "PC_E_RAW", "BASE_RAW", "EXP013_WEAK_IDS"):
        if token in out:
            raise RuntimeError(f"E-arm remnant {token} in cell 13")
    return out.rstrip("\n") + "\n"


def fusion_part_cell19(text: str) -> str:
    marker = "\n\n\n# This source is appended to the final notebook cell and executes in its globals.\n"
    if text.count(marker) != 1:
        raise RuntimeError("cell 19 E-replay marker missing")
    return text[: text.index(marker)].rstrip("\n") + "\n"


# --------------------------------------------------------------------------------------- V18 ports ---
def apply_v18(cells: dict[int, str], v18_cells: dict[int, str]) -> tuple[dict[int, str], dict]:
    ported = {}

    def record(name: str, block: str) -> None:
        ported[name] = {"sha256": sha(block), "chars": len(block)}

    # cell 8: V18 edits to the embedded PubChem worker code (verbatim string-level replacements)
    v18_8 = v18_cells[8]
    c8 = cells[8]
    tree = ast.parse(c8)
    consts = {n.targets[0].id: n for n in tree.body
              if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)}
    patch = consts["V17_PATCH"].value.value
    runner = consts["RUNNER"].value.value
    v18_consts = {n.targets[0].id: n.value.value for n in ast.parse(v18_8).body
                  if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)}
    v18_patch, v18_runner = v18_consts["V17_PATCH"], v18_consts["RUNNER"]
    edits = [
        ("    out, out_s, out_k, seen = [], [], [], set()",
         "    out, out_s, out_k, out_p, out_sc, seen = [], [], [], [], [], set()"),
        ("        out.append(smis[idx[j]]); out_s.append(float(sc[j])); out_k.append(k)",
         "        out.append(smis[idx[j]]); out_s.append(float(sc[j])); out_k.append(k); "
         "out_p.append(float(pop[idx[j]])); out_sc.append(float(sc[j]))"),
        ("    diag['n_listed'] = len(out)",
         "    diag['n_listed'] = len(out)\n    diag['S'] = float(out_sc[0]) if out_sc else 0.0\n"
         "    diag['top_pop'] = float(out_p[0]) if out_p else 0.0"),
    ]
    for old, new in edits:
        if new not in v18_patch:
            raise RuntimeError(f"V18 worker edit not verbatim in V18: {new[:60]!r}")
        patch = replace_once(patch, old, new, "V17_PATCH")
        record("cell8_v17_patch:" + old.strip()[:40], new)
    # our runner assembles results in a dict literal (S0-cache variant); V18's is `res[mid] = dict(...)`
    v18_line = "S=d.get('S'), top_pop=d.get('top_pop', 0.0)"
    if v18_line not in v18_runner:
        raise RuntimeError("V18 runner S/top_pop edit not found")
    runner = replace_once(
        runner, '                "fz_top": diag.get("fz_top"),\n',
        '                "fz_top": diag.get("fz_top"),\n                "S": diag.get("S"),\n'
        '                "top_pop": diag.get("top_pop", 0.0),\n', "RUNNER")
    record("cell8_runner_S_top_pop", v18_line)
    lines = c8.splitlines(keepends=True)
    out_lines = list(lines)
    for name, value in (("V17_PATCH", patch), ("RUNNER", runner)):
        node = consts[name]
        out_lines[node.lineno - 1] = f"{name} = {value!r}\n"
        for k in range(node.lineno, node.end_lineno):
            out_lines[k] = ""
    cells[8] = "".join(out_lines)
    ast.parse(cells[8])

    # cell 15: BASE_ICE = False
    v18_15_line = v18_block(v18_cells[15], "BASE_ICE = False", "see header\n", "BASE_ICE", include_end=True).rstrip("\n")
    old = "BASE_ICE = True          # v19/v20: False = ICEBERG re-scoring of the base list switched off (PubChem-list ICEBERG kept)"
    cells[15] = replace_once(cells[15], old, v18_15_line, "cell 15 BASE_ICE")
    record("cell15_BASE_ICE", v18_15_line)

    # cell 17: promotion block + OR condition
    block = v18_block(v18_cells[17], "# ---- CLAW PROMOTION RULE (b417)", "promoted=0)\n", "promotion block")
    old_rows = "rows, stats = [], dict(untouched=0, gentle=0, aggressive=0, no_pc=0)\n"
    cells[17] = replace_once(cells[17], old_rows, block, "cell 17 promotion block")
    record("cell17_promotion_block", block)
    cond = v18_block(v18_cells[17], "        S = p.get('S'); pop_top", "slots)\n        else:\n            final = merge(smis, keys, p['pc'], p['pc_keys'], slots)\n", "OR condition")
    old_final = "        final = merge(smis, keys, p['pc'], p['pc_keys'], slots)\n"
    cells[17] = replace_once(cells[17], old_final, cond, "cell 17 OR condition")
    record("cell17_or_condition", cond)

    # cell 19: post-fusion ICEBERG off (GLACIER alone)
    switch = v18_block(v18_cells[19], "CELL19_ICE = False", "arithmetic difference on the healthy base.\n", "CELL19_ICE header")
    cells[19] = replace_once(cells[19], "ALPHA, KRR = 0.6, 3.0\n", "ALPHA, KRR = 0.6, 3.0\n" + switch, "cell 19 header")
    record("cell19_CELL19_ICE_header", switch)
    l1_old = "o = ice_fuse.rerank(fsm, fk, fsc, [_form2(x) for x in fsm], ice, lam=ICE_LAM, top_n=len(fsm))"
    l1_new = "o = ice_fuse.rerank(fsm, fk, fsc, [_form2(x) for x in fsm], (ice if CELL19_ICE else {}), lam=ICE_LAM, top_n=len(fsm))"
    l2_old = "o = gl_fuse.rerank_multi(fsm, fk, fsc, [_form2(x) for x in fsm], [ice, _g], [ICE_LAM, GL_LAM], top_n=len(fsm))"
    l2_new = "o = gl_fuse.rerank_multi(fsm, fk, fsc, [_form2(x) for x in fsm], [(ice if CELL19_ICE else {}), _g], [ICE_LAM, GL_LAM], top_n=len(fsm))"
    for new in (l1_new, l2_new):
        if new not in v18_cells[19]:
            raise RuntimeError("V18 cell 19 edit is not verbatim")
    cells[19] = replace_once(cells[19], l1_old, l1_new, "cell 19 ice rerank")
    cells[19] = replace_once(cells[19], l2_old, l2_new, "cell 19 gl rerank")
    record("cell19_ice_rerank", l1_new)
    record("cell19_gl_rerank", l2_new)
    return cells, ported


# --------------------------------------------------------------------------------------- F3 stage ---
def build_f3_stage(cell15: str, mirror_budget_s: int, mirror_adducts_expr: str) -> str:
    """Swap the GLACIER stage for the Mirror stage inside cell 15 (same slot, same weight)."""
    start = cell15.index("# v4h: GLACIER third re-scoring term")
    end = cell15.index("def _require_forward_health(")
    stage = f'''# EXP017 F3: the EXP016 Mirror (fine-tuned bipolar GLACIER) replaces frozen GLACIER in the same slot
# (same runner input items, same weight GL_LAM = 1.0, same scores dict shape {{mid: {{smiles: score|None}}}}).
GL_SCORES, gl_stats, GL_LAM, GL_BUDGET = {{}}, dict(molecules=0, changed_vs_ice_top25=0, changed_vs_ice_top1=0), 1.0, {mirror_budget_s}
try:
    GL_PKG = os.path.dirname(find('casmi26-glacier/**/gl_runner.py'))      # gl_fuse (run_gl / rerank_multi) only
    sys.path.append(GL_PKG)
    import gl_fuse
    MIRROR_PKG = str(EXP017_MIRROR_ROOT)      # verified by the Mirror dataset cell (find() only routes the champion's datasets)
    MIRROR_MANIFEST = json.load(open(os.path.join(MIRROR_PKG, 'MANIFEST.json')))
    MIRROR_ADDUCTS = {mirror_adducts_expr}   # the 8 adducts with EXP016 training data (== runner TRAINED_ADDUCTS)
    gc.collect(); torch.cuda.empty_cache()
    _all_items = ice_fuse.build_ice_input(te, cands, covered_only=False)
    gl_items = [dict(it, spectra=[s for s in it['spectra'] if s.get('adduct') in MIRROR_ADDUCTS]) for it in _all_items]
    gl_items = [it for it in gl_items if it['spectra']]
    print('F3 Mirror stage: molecules', len(gl_items), 'of', len(_all_items), 'adducts', sorted(MIRROR_ADDUCTS))
    GL_SCORES = gl_fuse.run_gl(MIRROR_PKG, gl_items, workdir='/kaggle/working/mirror_work', device='cuda', budget_s=GL_BUDGET,
                               site='/kaggle/working/ice_site', wheels=os.path.join(ICE_PKG, 'wheels'),
                               extra_args=['--adducts', 'trained'])
    meta_f = '/kaggle/working/mirror_work/gl_out.json.meta.json'
    print('Mirror meta', open(meta_f).read()[:2500] if os.path.exists(meta_f) else 'missing')
except Exception as e:
    raise RuntimeError(f'Mirror required stage failed: {{e!r}}')
'''
    out = cell15[:start] + stage + cell15[end:]
    out = replace_once(
        out,
        "_require_forward_health('glacier_hplus', '/kaggle/working/gl_work/gl_out.json.meta.json', GL_SCORES, gl_items)",
        "_require_forward_health('mirror', '/kaggle/working/mirror_work/gl_out.json.meta.json', GL_SCORES, gl_items)",
        "F3 health call",
    )
    ast.parse(out)
    return out


def stage_dump_hook() -> str:
    return '''
# EXP017: persist the post-stage state so fusion/promotion can be replayed on CPU (best effort, never fails).
try:
    import pickle as _pk
    _pk.dump(dict(BASE=BASE, PC=PC, ENG=ENG, ICE_SCORES=ICE_SCORES, GL_SCORES=GL_SCORES,
                  consts=dict(LIB_TAU=LIB_TAU, REL_TH=REL_TH, SLOTS_AGG=SLOTS_AGG, SLOTS_GENTLE=SLOTS_GENTLE,
                              ICE_LAM=ICE_LAM, GL_LAM=GL_LAM, TOPN=TOPN)),
             open('/kaggle/working/exp017_stage_dump.pkl', 'wb'))
except Exception as _dump_error:
    print('EXP017 stage dump skipped:', repr(_dump_error))
'''



def src_ctrl_site_snippet(cell15: str) -> str:
    start = cell15.index("# Kaggle changed its base interpreter from CPython 3.12 to 3.13 after EXP012.")
    end_marker = "print('EXP013 forward dependency', EXP013_FORWARD_SITE_REPAIR)\n"
    end = cell15.index(end_marker) + len(end_marker)
    return cell15[start:end]


# --------------------------------------------------------------------------------------- guard ---
def guard_cell(arm: str, assets_manifest_sha: str, fixture_file: str) -> str:
    dataset = fixture_dataset(arm)
    fastpath_source = (EXP14 / "fastpath.py").read_text()
    ast.parse(fastpath_source)
    return f'''# EXP017 {arm}: visible-fixture quota-saving guard (library-independent; see experiments/exp014/fastpath.py).
EXP017_ARM = "{arm}"
EXP017_EXPECTED_FIXTURE = {json.dumps(EXPECTED_FIXTURE, sort_keys=True)}
EXP017_ASSET_MANIFEST_SHA256 = "{assets_manifest_sha}"
_exp017_asset_candidates = sorted(set(
    p.resolve() for p in _INPUT_ROOT.glob('**/{dataset}') if p.is_dir()
))
if len(_exp017_asset_candidates) != 1:
    raise RuntimeError(f'EXP017 expected one fixture asset mount, found {{_exp017_asset_candidates}}')
EXP017_ASSET_ROOT = _exp017_asset_candidates[0]
_exp017_manifest_path = EXP017_ASSET_ROOT / 'FIXTURE_MANIFEST.json'
if sha256(_exp017_manifest_path) != EXP017_ASSET_MANIFEST_SHA256:
    raise RuntimeError('EXP017 fixture manifest hash mismatch')
EXP017_ASSET_MANIFEST = json.loads(_exp017_manifest_path.read_text())
for _exp017_relative, _exp017_expected in EXP017_ASSET_MANIFEST['files'].items():
    _exp017_path = EXP017_ASSET_ROOT / _exp017_relative
    if (not _exp017_path.is_file() or _exp017_path.stat().st_size != _exp017_expected['bytes']
            or sha256(_exp017_path) != _exp017_expected['sha256']):
        raise RuntimeError(f'EXP017 fixture asset mismatch: {{_exp017_path}}')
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
    _exp017_fixture = EXP017_ASSET_ROOT / '{fixture_file}'
    if not _exp017_fixture.is_file():
        raise RuntimeError(f'EXP017 fast-path fixture is absent: {{_exp017_fixture}}')
    _exp017_shutil.copyfile(_exp017_fixture, 'submission.csv')
    _exp017_fast_receipt = {{
        'experiment': 'EXP017', 'arm': EXP017_ARM, 'status': 'ok', 'path': 'fast_commit',
        'canonical_test_sha256': _exp017_test_sha, 'molecule_ids_sha256': _exp017_ids_sha,
        'submission_sha256': sha256('submission.csv'), 'fixture_manifest_sha256': EXP017_ASSET_MANIFEST_SHA256,
        'fast_path_decision': EXP017_DECISION,
    }}
    json.dump(_exp017_fast_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True)
    print('EXP017 fast commit complete', _exp017_fast_receipt)
else:
    print('EXP017 full path selected', {{
        'canonical_test_sha256': _exp017_test_sha, 'molecule_ids_sha256': _exp017_ids_sha,
        'decision': EXP017_DECISION}})
'''


def mirror_dataset_cell(manifest_sha: str) -> str:
    return f'''# EXP017 F3: verify the private Mirror dataset (fail closed on any mismatch).
EXP017_MIRROR_MANIFEST_SHA256 = "{manifest_sha}"
_exp017_m_candidates = sorted(set(p.resolve() for p in _INPUT_ROOT.glob('**/{MIRROR_DATASET}') if p.is_dir()))
if len(_exp017_m_candidates) != 1:
    raise RuntimeError(f'EXP017 expected one Mirror dataset mount, found {{_exp017_m_candidates}}')
EXP017_MIRROR_ROOT = _exp017_m_candidates[0]
_exp017_m_path = EXP017_MIRROR_ROOT / 'MANIFEST.json'
if sha256(_exp017_m_path) != EXP017_MIRROR_MANIFEST_SHA256:
    raise RuntimeError('EXP017 Mirror manifest hash mismatch')
EXP017_MIRROR_MANIFEST = json.loads(_exp017_m_path.read_text())
_exp017_m_files = 0
for _exp017_rel, _exp017_exp in EXP017_MIRROR_MANIFEST['files'].items():
    if _exp017_rel == 'dataset-metadata.json':  # Kaggle replaces this upload-metadata file on its own mounts
        continue
    _exp017_p = EXP017_MIRROR_ROOT / _exp017_rel
    if not _exp017_p.is_file() or _exp017_p.stat().st_size != _exp017_exp['bytes'] or sha256(_exp017_p) != _exp017_exp['sha256']:
        raise RuntimeError(f'EXP017 Mirror asset mismatch: {{_exp017_p}}')
    _exp017_m_files += 1
EXP017_MIRROR_CKPT_SHA256 = EXP017_MIRROR_MANIFEST['checkpoint']['original_sha256']
if EXP017_MIRROR_CKPT_SHA256 != '7dbf47c4a1839a8e275b45b4a6fdc24840ecaeed038767b9ed5443344d0090b4':
    raise RuntimeError('EXP017 Mirror source checkpoint SHA is not the EXP016 best.ckpt')
print('EXP017 Mirror dataset verified', _exp017_m_files, 'files (dataset-metadata.json is Kaggle-managed and excluded)')
'''


def mirror_smoke_cell(site_snippet: str) -> str:
    """Fast-commit only: exercise the Mirror stage on a tiny generic item set so Kaggle-side problems
    (mount layout, LinSATNet on the T4, py3.13) surface at commit time, not at hidden scoring.
    Uses generic molecules as candidates, never test structures, and never feeds the submission."""
    body = site_snippet.rstrip("\n") + """

import gc
_s_ice_pkg = os.path.dirname(find('casmi26-iceberg/**/ice_runner.py'))
sys.path.append(_s_ice_pkg)
import fuse as _s_ice_fuse
sys.path.append(os.path.dirname(find('casmi26-glacier/**/gl_runner.py')))
import gl_fuse as _s_gl_fuse
_s_pkg = str(EXP017_MIRROR_ROOT)
_SMOKE_CANDS = ['CN1C=NC2=C1C(=O)N(C(=O)N2C)C', 'CC(=O)OC1=CC=CC=C1C(=O)O', 'CC(C)CC1=CC=C(C=C1)C(C)C(=O)O',
                'OC(=O)C1=CC=CC=C1O', 'C1=CC=C2C(=C1)C=CC=C2', 'CCO']
_s_pos = _te[_te.adduct == '[M+H]+'].molecule_id.drop_duplicates().tolist()[:2]
_s_neg = _te[_te.adduct == '[M-H]-'].molecule_id.drop_duplicates().tolist()[:2]
_s_items = _s_ice_fuse.build_ice_input(_te, {m: list(_SMOKE_CANDS) for m in _s_pos + _s_neg}, covered_only=False)
_s_items = [dict(it, spectra=[s for s in it['spectra'] if s.get('adduct') in ('[M+H]+', '[M-H]-')]) for it in _s_items]
_s_out = _s_gl_fuse.run_gl(_s_pkg, _s_items, workdir='/kaggle/working/mirror_smoke', device='cuda', budget_s=240,
                           site='/kaggle/working/ice_site', wheels=os.path.join(_s_ice_pkg, 'wheels'),
                           extra_args=['--adducts', 'trained'])
_s_meta = json.load(open('/kaggle/working/mirror_smoke/gl_out.json.meta.json'))
_s_scores = [v for row in _s_out.values() for v in row.values() if v is not None]
_s_pol = _s_meta.get('by_polarity', {})
if (str(_s_meta.get('status')).lower() != 'ok' or _s_meta.get('errors') or not _s_pos or not _s_neg
        or int(_s_meta.get('n_mols_scored', 0)) < len(_s_items)
        or int(_s_pol.get('positive', {}).get('n_cands_scored', 0)) == 0
        or int(_s_pol.get('negative', {}).get('n_cands_scored', 0)) == 0
        or not _s_scores or not all(-1e-6 <= v <= 1.0 + 1e-6 for v in _s_scores)):
    raise RuntimeError(f'EXP017 Mirror smoke test failed: {_s_meta}')
_s_receipt = json.load(open('exp017_receipt.json'))
_s_receipt['mirror_smoke'] = {'status': 'ok', 'molecules': len(_s_items), 'scores': len(_s_scores),
                             'by_polarity': _s_pol, 'seconds': _s_meta.get('seconds'), 'rdkit': _s_meta.get('rdkit'),
                             'device': _s_meta.get('device')}
json.dump(_s_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True)
print('EXP017 Mirror smoke ok', _s_receipt['mirror_smoke'])
"""
    return "if EXP017_FAST_COMMIT:\n" + "".join("    " + line if line.strip() else line for line in body.splitlines(keepends=True))


def receipt_cell(arm: str, ported: dict, v18_info: dict) -> str:
    mirror_line = (
        "_receipt['mirror'] = {'meta': json.load(open('/kaggle/working/mirror_work/gl_out.json.meta.json')), "
        "'package_manifest_sha256': EXP017_MIRROR_MANIFEST_SHA256, 'source_ckpt_sha256': EXP017_MIRROR_CKPT_SHA256, "
        "'adducts': sorted(MIRROR_ADDUCTS)}" if arm == "F3" else "pass"
    )
    return f'''# EXP017 {arm}: validate the final output, write the machine-readable receipt.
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
        raise RuntimeError(f'invalid output length for {{_row.molecule_id}}: {{len(_smiles)}}')
    _keys = []
    for _value in _smiles:
        if _ValidateChem.MolFromSmiles(_value) is None:
            _bad.append((str(_row.molecule_id), _value))
            continue
        _keys.append(chem.score_key(_value) or _value)
    if len(set(_keys)) != len(_keys):
        _bad.append((str(_row.molecule_id), 'duplicate identity'))
if _bad:
    raise RuntimeError(f'invalid or duplicate outputs: {{_bad[:3]}}')
import shutil as _exp017_shutil2
_exp017_shutil2.copyfile('submission.csv', 'submission_{arm}.csv')
def _stage(name):
    row = EXP012_STAGE_RECEIPTS.get(name) or {{}}
    return {{k: row.get(k) for k in ('status', 'input_molecules', 'attempted_candidates', 'non_null_scores', 'unsupported_smiles')}}
def _gl_nonnull_molecules():
    return sum(1 for v in GL_SCORES.values() if isinstance(v, dict) and any(x is not None for x in v.values()))
def _ice_nonnull_molecules():
    return sum(1 for v in ICE_SCORES.values() if isinstance(v, dict) and any(x is not None for x in v.values()))
_receipt = {{
    'experiment': 'EXP017', 'arm': '{arm}', 'path': 'full', 'status': 'ok',
    'base_notebook_sha256': '{CTRL_SHA}', 'v18_source_sha256': '{V18_SHA}', 'v18_ported_blocks': {json.dumps(ported, sort_keys=True)},
    'input': {{
        'molecules': len(EXP012_EXPECTED_IDS), 'spectra': len(_te),
        'canonical_test_sha256': sha256(os.path.join(COMP, 'test.parquet')),
        'molecule_ids_sha256': hashlib.sha256(json.dumps(EXP012_EXPECTED_IDS, separators=(',', ':')).encode()).hexdigest(),
        'source_order_canonicalized': EXP012_INPUT_ORDER_CHANGED,
        'fast_path_decision': EXP017_DECISION,
    }},
    'config': {{
        'BASE_ICE': BASE_ICE, 'CELL19_ICE': CELL19_ICE, 'ICE_PC': ICE_PC, 'ICE_LAM': ICE_LAM, 'GL_LAM': GL_LAM,
        'GL_BUDGET': GL_BUDGET, 'ICE_BUDGET': ICE_BUDGET, 'S_TAU': S_TAU, 'POP_TAU': POP_TAU,
        'promote_rel_threshold': 250.0, 'LIB_TAU': LIB_TAU, 'REL_TH': REL_TH, 'fusion_alpha': ALPHA, 'fusion_k': KRR,
    }},
    'stages': {{name: _stage(name) for name in EXP012_STAGE_RECEIPTS if name in (
        'iceberg', 'glacier_hplus', 'mirror', 'pubchem_channel', 'gated_merge')}},
    'coverage': {{
        'iceberg_molecules_nonnull': _ice_nonnull_molecules(), 'forward_gl_molecules_nonnull': _gl_nonnull_molecules(),
        'molecules': len(EXP012_EXPECTED_IDS),
    }},
    'rerank_stats': {{'ice': ice_stats, 'gl': gl_stats}},
    'merge_and_promotion': EXP012_STAGE_RECEIPTS.get('gated_merge', {{}}).get('stats'),
    'fusion': {{'top1_changed': int(changed), 'reordered_top25': int(n_ice)}},
    'output': {{'rows': len(_final), 'min_identities': min(_lengths), 'max_identities': max(_lengths),
               'sha256': sha256('submission.csv')}},
    'runtime': {{'rdkit': rdkit.__version__, 'gpu': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                'elapsed_s': round(time.time() - T0, 3), 'forward_dependency_repair': EXP013_FORWARD_SITE_REPAIR}},
    'assets': {{'files': len(EXP012_ASSET_FILES), 'bytes': sum(r['bytes'] for r in EXP012_ASSET_FILES),
               'manifest_sha256': hashlib.sha256(json.dumps(EXP012_ASSET_FILES, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}},
}}
{mirror_line}
if _receipt['coverage']['iceberg_molecules_nonnull'] == 0 or _receipt['coverage']['forward_gl_molecules_nonnull'] == 0:
    raise RuntimeError('EXP017 health: a forward-model stage returned no non-null scores')
if BASE_ICE or CELL19_ICE:
    raise RuntimeError('EXP017 health: ICEBERG switches differ from the V18 configuration')
json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP017 receipt', json.dumps(_receipt, indent=2, default=str)[:9000])
'''


# --------------------------------------------------------------------------------------- driver ---
def indent_guarded(source: str, flag: str) -> str:
    return f"if not {flag}:\n" + "".join("    " + line if line.strip() else line for line in source.splitlines(keepends=True))


def build(arm: str, assets_dir: Path, out_dir: Path, mirror_manifest: Path | None, mirror_budget_s: int) -> dict:
    if digest(CTRL) != CTRL_SHA or digest(V18) != V18_SHA:
        raise RuntimeError("pinned source notebook hash changed")
    ctrl = json.loads(CTRL.read_text())
    v18 = json.loads(V18.read_text())
    if len(ctrl["cells"]) != 22:
        raise RuntimeError("unexpected control cell count")
    cells = {i: src(c) for i, c in enumerate(ctrl["cells"]) if c["cell_type"] == "code"}
    v18_cells = {i: src(c) for i, c in enumerate(v18["cells"]) if c["cell_type"] == "code"}
    cells[8] = remove_e_arm_cell8(cells[8])
    cells[13] = remove_e_arm_cell13(cells[13])
    cells[19] = fusion_part_cell19(cells[19])
    cells, ported = apply_v18(cells, v18_cells)
    if arm == "F3":
        if mirror_manifest is None:
            raise RuntimeError("F3 needs the Mirror package manifest")
        runner = (mirror_manifest.parent / "gl_runner.py").read_text()
        trained = ast.literal_eval(runner.split("TRAINED_ADDUCTS = ", 1)[1].split("\n", 1)[0])
        cells[15] = build_f3_stage(cells[15], mirror_budget_s, f"set({sorted(trained)!r})")
    cells[15] = cells[15].rstrip("\n") + "\n" + stage_dump_hook()
    ast.parse(cells[15])
    for i in (8, 13, 15, 17, 19):
        ast.parse(cells[i])

    fixture_manifest = assets_dir / "FIXTURE_MANIFEST.json"
    fixture_sha = digest(fixture_manifest)
    fixture_file = f"fixture_{arm}.csv"
    new_cells = []
    for index, cell in enumerate(ctrl["cells"]):
        if index == 21:  # control-alias cell is E/control plumbing
            continue
        if cell["cell_type"] == "markdown":
            text = src(cell)
            if index == 0:
                text = (f"# EXP017 {arm} on the EXP013 P-control path (E arm removed)\n\n"
                        "ICEBERG off on the engine-1 base list and after fusion; GLACIER "
                        + ("replaced by the EXP016 Mirror (bipolar)" if arm == "F3" else "on [M+H]+ only")
                        + "; V18's promotion rule ported verbatim (source hash in the receipt).\n\n---\n\n" + text)
            new_cells.append(md_cell(text))
            continue
        new_cells.append(code_cell(cells[index]))
        if index == 4:
            new_cells.append(code_cell(guard_cell(arm, fixture_sha, fixture_file)))
            if arm == "F3":
                if mirror_manifest is None:
                    raise RuntimeError("F3 needs the Mirror package manifest")
                # runs on BOTH paths: verifies the dataset mount layout/hashes at commit time as well
                new_cells.append(code_cell(mirror_dataset_cell(digest(mirror_manifest))))
                snippet = src_ctrl_site_snippet(cells[15])
                new_cells.append(code_cell(mirror_smoke_cell(snippet)))
    # wrap every code cell after the guard (and the Mirror verification cell) in the fast-path switch
    out_cells, past_guard = [], False
    for cell in new_cells:
        text = src(cell)
        exempt = text.startswith(("if not EXP017_FAST_COMMIT:", "if EXP017_FAST_COMMIT:", "# EXP017 F3: verify the private Mirror dataset"))
        if cell["cell_type"] == "code" and past_guard and not exempt:
            cell = code_cell(indent_guarded(text, "EXP017_FAST_COMMIT"))
        if cell["cell_type"] == "code" and "EXP017_EXPECTED_FIXTURE" in text:
            past_guard = True
        out_cells.append(cell)
    out_cells.append(code_cell(indent_guarded(receipt_cell(arm, ported, {}), "EXP017_FAST_COMMIT")))
    notebook = dict(ctrl)
    notebook["cells"] = out_cells
    folder = out_dir / arm.lower()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"exp017_{arm.lower()}.ipynb"
    path.write_text(json.dumps(notebook, indent=1) + "\n")
    metadata = json.loads(CTRL_METADATA.read_text())
    sources = list(metadata["dataset_sources"]) + [f"menoobedrosian/{fixture_dataset(arm)}"] + (
        [MIRROR_SLUG] if arm == "F3" else [])
    metadata.update({
        "id": f"menoobedrosian/exp017-{arm.lower()}",
        "title": f"EXP017 {arm}",
        "code_file": path.name,
        "dataset_sources": sources,
    })
    meta_path = folder / "kernel-metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2) + "\n")
    return {
        "arm": arm, "folder": str(folder), "notebook": str(path), "notebook_sha256": digest(path),
        "metadata_sha256": digest(meta_path), "kernel": metadata["id"], "fixture_manifest_sha256": fixture_sha,
        "ported_blocks": ported, "dataset_sources": sources,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=("F1", "F3"), required=True)
    parser.add_argument("--assets-dir", type=Path, required=True, help="dir with FIXTURE_MANIFEST.json")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--mirror-manifest", type=Path, default=None)
    parser.add_argument("--mirror-budget-s", type=int, default=4000)
    parser.add_argument("--manifest-name", required=True)
    args = parser.parse_args()
    result = build(args.arm, args.assets_dir, args.out_dir, args.mirror_manifest, args.mirror_budget_s)
    result.update(base_notebook_sha256=CTRL_SHA, v18_source_sha256=V18_SHA)
    out = ROOT / "experiments/exp017/manifests" / args.manifest_name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "ported_blocks"}, indent=2))


if __name__ == "__main__":
    main()
