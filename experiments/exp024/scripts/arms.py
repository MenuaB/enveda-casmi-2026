"""EXP024 Part B: arm-specific text for the B1 / B2 notebooks (and the local-only BX multi-arm evidence notebook).

All three arms (B0, B1, B2) share every upstream cell; they differ only in

  * a Mirror stage cell (EXP016 Mirror, exp020-mirror-v2 runner) that scores the NATIVE spectra of the molecules without a real [M+H]+ spectrum
    (Mirror-trained adducts: [M+Na]+, [M+K]+, [M+NH4]+, [M-H2O+H]+, [M]+, [M-H]-, [M+Cl]-) over the same candidate set the ICEBERG / GLACIER / N1 stages score;
  * the final joint re-rank of the E006 overlay (`rerank_row`), where the N1 challenger's "joint ICEBERG + proxy GLACIER" rule lives:
      B0  the source's rule, untouched
      B1  the Mirror takes the GLACIER slot (weight GL_LAM = 1.0): re-score = z(ranker) + ICE_LAM z(ICEBERG) + MIRROR_LAM z(Mirror) in the same-formula groups,
          for every Mirror-covered molecule without a real [M+H]+ (the N1 proxy GLACIER is not used for them)
      B2  B0's own re-scorers (ICEBERG / N1 proxy GLACIER / v7c fragment gap, whichever B0 uses for the molecule) plus z(Mirror) at weight MIRROR_LAM = 1.0
  Molecules with a real [M+H]+ spectrum, molecules the Mirror does not cover and the E006 control reconstruction (ice_fallback = False) are never touched.
"""

from __future__ import annotations

import json

TRAINED = ("[M+H]+", "[M+Na]+", "[M+K]+", "[M+NH4]+", "[M-H2O+H]+", "[M]+", "[M-H]-", "[M+Cl]-")


def mirror_dataset_cell(manifest_sha: str, ckpt_sha: str) -> str:
    return f'''# EXP024: verify the private Mirror v2 dataset (fail closed on any mismatch); runs on BOTH paths.
EXP024_MIRROR_MANIFEST_SHA256 = "{manifest_sha}"
_exp024_m_candidates = sorted(set(p.resolve() for p in _INPUT_ROOT.glob('**/exp020-mirror-v2') if p.is_dir()))
if len(_exp024_m_candidates) != 1:
    raise RuntimeError(f'EXP024 expected one Mirror dataset mount, found {{_exp024_m_candidates}}')
MIRROR_ROOT = _exp024_m_candidates[0]
_exp024_m_path = MIRROR_ROOT / 'MANIFEST.json'
if sha256(_exp024_m_path) != EXP024_MIRROR_MANIFEST_SHA256:
    raise RuntimeError('EXP024 Mirror manifest hash mismatch')
EXP024_MIRROR_MANIFEST = json.loads(_exp024_m_path.read_text())
_exp024_m_files = 0
for _exp024_rel, _exp024_exp in EXP024_MIRROR_MANIFEST['files'].items():
    if _exp024_rel == 'dataset-metadata.json':  # Kaggle replaces this upload-metadata file on its own mounts
        continue
    _exp024_p = MIRROR_ROOT / _exp024_rel
    if not _exp024_p.is_file() or _exp024_p.stat().st_size != _exp024_exp['bytes'] or sha256(_exp024_p) != _exp024_exp['sha256']:
        raise RuntimeError(f'EXP024 Mirror asset mismatch: {{_exp024_p}}')
    _exp024_m_files += 1
EXP024_MIRROR_CKPT_SHA256 = EXP024_MIRROR_MANIFEST['checkpoint']['original_sha256']
if EXP024_MIRROR_CKPT_SHA256 != '{ckpt_sha}':
    raise RuntimeError('EXP024 Mirror source checkpoint SHA is not the EXP016 best.ckpt')
print('EXP024 Mirror dataset verified', _exp024_m_files, 'files')
'''


def mirror_smoke_addition() -> str:
    """Appended inside the commit-time smoke block (4-space indented by the caller)."""
    return '''
_s_neg = _te[_te.adduct == '[M-H]-'].molecule_id.drop_duplicates().tolist()[:2]
_s_items2 = _s_ice_fuse.build_ice_input(_te, {m: list(_SMOKE_CANDS) for m in _s_pos + _s_neg}, covered_only=False)
_s_items2 = [dict(it, spectra=[s for s in it['spectra'] if s.get('adduct') in ('[M+H]+', '[M-H]-')]) for it in _s_items2]
_s_mir = _s_gl_fuse.run_gl(str(MIRROR_ROOT), _s_items2, workdir='/kaggle/working/smoke_mirror', device='cuda', budget_s=240, site='/kaggle/working/ice_site',
                           wheels=os.path.join(_s_ice_pkg, 'wheels'), extra_args=['--adducts', 'trained', '--workers', '2'], log=None)
_s_mm = json.load(open('/kaggle/working/smoke_mirror/gl_out.json.meta.json'))
_s_mscores = [v for row in _s_mir.values() for v in row.values() if v is not None]
_s_pol = _s_mm.get('by_polarity', {})
if (str(_s_mm.get('status')).lower() != 'ok' or _s_mm.get('errors') or not _s_pos or not _s_neg or int(_s_mm.get('n_mols_scored', 0)) < len(_s_items2)
        or (not str(_s_mm.get('device', '')).startswith('cuda') and os.environ.get('EXP024_ALLOW_CPU') != '1')
        or int(_s_pol.get('positive', {}).get('n_cands_scored', 0)) == 0 or int(_s_pol.get('negative', {}).get('n_cands_scored', 0)) == 0
        or not _s_mscores or not all(-1e-6 <= v <= 1.0 + 1e-6 for v in _s_mscores)):
    raise RuntimeError(f'EXP024 Mirror smoke test failed: {_s_mm}')
_s_receipt = json.load(open('exp017_receipt.json'))
_s_receipt['mirror_smoke'] = {'status': 'ok', 'molecules': len(_s_items2), 'scores': len(_s_mscores), 'by_polarity': _s_pol,
                              'seconds': _s_mm.get('seconds'), 'rdkit': _s_mm.get('rdkit'), 'device': _s_mm.get('device')}
json.dump(_s_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True)
print('EXP024 Mirror smoke ok', _s_receipt['mirror_smoke'])
'''


def mirror_stage_cell(arm: str, lam: float, ice_budget_note: str = "") -> str:
    """The Mirror stage (full path only). `arm` is the arm the final overlay applies ('B0' for the first pass of the multi-arm notebook)."""
    return f'''# EXP024 Part B: the Mirror on the NATIVE spectra of the molecules without a real [M+H]+ spectrum.
EXP024_ARM = {arm!r}
MIRROR_LAM = {lam!r}      # the Mirror's weight in the joint re-rank (the N1 proxy GLACIER's weight is GL_LAM = 1.0)
MIRROR_SCORES, MIRROR_MIDS, MIRROR_STATS, MIRROR_HEALTH = {{}}, set(), {{}}, 'MIRROR NOT RUN'
MIRROR_TRAINED = {TRAINED!r}
MIRROR_BUDGET_S, MIRROR_GROUP, MIRROR_WORKERS = 3000.0, 8, 2   # EXP023's memory settings: runner groups of 8 molecules, 2 featurisation workers
MIRROR_RUN_CAP_S = 27000.0   # the whole notebook must end inside 7.5 h (the hidden limit is 9 h): the stage never starts later than this allows
_mr_t0 = time.time()
MIRROR_BUDGET_S = min(MIRROR_BUDGET_S, MIRROR_RUN_CAP_S - (time.time() - T0) - 900.0)
import gc as _mr_gc
for _n in ('P', 'POOL_POP', 'mols', 'bank'):       # large pool structures no later cell needs (memory under the 29 GB cap)
    globals().pop(_n, None)
_mr_gc.collect()
try:
    torch.cuda.empty_cache()
except Exception:
    pass
_mr_ice_pkg = os.path.dirname(find('casmi26-iceberg/**/ice_runner.py'))
if _mr_ice_pkg not in sys.path:
    sys.path.append(_mr_ice_pkg)
_mr_gl_fuse = gl_fuse                # the Mirror package's gl_fuse.py is byte-identical to the champion's (checked at build time)
_mr_all = ice_fuse.build_ice_input(te, cands, covered_only=False)
_mr_items, _mr_blind, _mr_with_h = [], 0, 0
for _it in _mr_all:
    _sp = _it['spectra']
    if any(s.get('adduct') == '[M+H]+' and s.get('mode') == 'positive' for s in _sp):
        _mr_with_h += 1                    # a real [M+H]+ exists: the H1 run scores this molecule, the Mirror stage never touches it
        continue
    _mr_blind += 1
    _sp2 = [s for s in _sp if s.get('adduct') in MIRROR_TRAINED]
    if _sp2 and _it['cands']:
        _mr_items.append(dict(_it, spectra=_sp2))
_mr_n_spectra = sum(len(i['spectra']) for i in _mr_items)
_mr_by_adduct = {{}}
for _i in _mr_items:
    for _s in _i['spectra']:
        _mr_by_adduct[_s['adduct']] = _mr_by_adduct.get(_s['adduct'], 0) + 1
print(f'[MIRROR] molecules in the ICE input {{len(_mr_all)}} | with real [M+H]+ {{_mr_with_h}} | blind {{_mr_blind}} | Mirror-eligible {{len(_mr_items)}} '
      f'| spectra {{_mr_n_spectra}} {{_mr_by_adduct}}', flush=True)
_mr_metas, _mr_done_mols = [], 0
os.makedirs('/kaggle/working/mirror_work', exist_ok=True)
for _g0 in range(0, len(_mr_items), MIRROR_GROUP):
    _left = MIRROR_BUDGET_S - (time.time() - _mr_t0)   # (budget already capped by the run cap above)
    if _left < 60:
        print(f'[MIRROR] budget exhausted after {{_g0}} of {{len(_mr_items)}} molecules', flush=True)
        break
    _grp = _mr_items[_g0:_g0 + MIRROR_GROUP]
    _out = _mr_gl_fuse.run_gl(str(MIRROR_ROOT), _grp, workdir='/kaggle/working/mirror_work', device='cuda', budget_s=_left, site='/kaggle/working/ice_site',
                              wheels=os.path.join(_mr_ice_pkg, 'wheels'), extra_args=['--adducts', 'trained', '--workers', str(MIRROR_WORKERS)], log=None)
    try:
        _mm = json.load(open('/kaggle/working/mirror_work/gl_out.json.meta.json'))
    except Exception as _e:
        _mm = {{'status': f'meta unreadable: {{_e!r}}'}}
    _mr_metas.append({{k: _mm.get(k) for k in ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'seconds', 'device', 'rdkit',
                                              'max_mem_gb', 'errors')}})
    for _mid, _row in (_out or {{}}).items():
        if isinstance(_row, dict) and any(v is not None for v in _row.values()):
            MIRROR_SCORES[str(_mid)] = {{c: (float(v) if v is not None else None) for c, v in _row.items()}}
    _mr_done_mols += len(_grp)
MIRROR_MIDS = set(MIRROR_SCORES)
_mr_status = sorted({{str(m.get('status')) for m in _mr_metas}})
MIRROR_STATS = dict(eligible=len(_mr_items), spectra=_mr_n_spectra, by_adduct=_mr_by_adduct, groups=len(_mr_metas), attempted_molecules=_mr_done_mols,
                    scored_molecules=len(MIRROR_MIDS), scored_candidates=sum(sum(v is not None for v in d.values()) for d in MIRROR_SCORES.values()),
                    statuses=_mr_status, blind=_mr_blind, with_real_h=_mr_with_h, seconds=round(time.time() - _mr_t0, 1),
                    max_mem_gb=max([m.get('max_mem_gb') or 0 for m in _mr_metas] or [0]),
                    n_errors=sum(len(m.get('errors') or []) for m in _mr_metas))
_mr_skipped = MIRROR_BUDGET_S < 120
if _mr_items and not MIRROR_MIDS and not _mr_skipped:
    raise RuntimeError(f'EXP024 health: the Mirror stage scored no molecule: {{MIRROR_STATS}} {{_mr_metas[:2]}}')
MIRROR_HEALTH = (f"MIRROR SKIPPED: run cap leaves {{MIRROR_BUDGET_S:.0f}} s" if _mr_skipped else
                 f"MIRROR OK: {{len(MIRROR_MIDS)}} of {{len(_mr_items)}} eligible molecules scored ({{MIRROR_STATS['scored_candidates']}} candidates), statuses {{_mr_status}}")
EXP012_STAGE_RECEIPTS['mirror'] = dict(MIRROR_STATS, health=MIRROR_HEALTH, groups_meta=_mr_metas[:3])
print('[MIRROR]', MIRROR_HEALTH, '|', f'{{time.time()-T0:.0f}}s', flush=True)
'''


OVERLAY_AUDIT_OLD = '''            "n1_proxy": mid in scope.get("N1_GL_MIDS", set()),
            "joint_ice_proxy_gl": False,
        }
'''
OVERLAY_AUDIT_NEW = '''            "n1_proxy": mid in scope.get("N1_GL_MIDS", set()),
            "joint_ice_proxy_gl": False,
            "mirror_rows": False,
            "mirror_finite_count": 0,
        }
'''
OVERLAY_BRANCH_OLD = '''        before = list(candidates)
        if ice and gl:
            # flexonafft v47: joint ICE + proxy GL only on N1 treatment rows.
'''
OVERLAY_BRANCH_NEW = '''        before = list(candidates)
        # ---- EXP024 Part B: the Mirror in the joint re-rank (B1 replaces the GLACIER slot, B2 adds z(Mirror)); B0 and the control never enter ----
        _arm = scope.get("EXP024_ARM", "B0")
        _mir = None
        if ice_fallback and _arm in ("B1", "B2") and mid in scope.get("MIRROR_MIDS", set()):
            _cand_mir = (scope.get("MIRROR_SCORES") or {}).get(mid) or {}
            if _finite_coverage(_cand_mir, candidates, keys) >= 2:
                _mir = _cand_mir
        if _mir is not None:
            _ml = float(scope.get("MIRROR_LAM", 1.0))
            if _arm == "B1":      # the Mirror takes the GLACIER slot with the same weight; the N1 proxy GLACIER is not used for this molecule
                _srcs, _lams = [ice, _mir], [scope["ICE_LAM"], _ml]
            elif ice and gl:      # B2 on an N1 molecule: B0's joint ICEBERG + proxy GLACIER, plus the Mirror
                _srcs, _lams = [ice, gl, _mir], [scope["ICE_LAM"], scope["GL_LAM"], _ml]
            elif scope.get("FRAG_GAP", {}).get(mid) and not any(v is not None for v in (ice or {}).values()) and not gl:   # B0's v7c branch, plus the Mirror
                _srcs, _lams = [scope["FRAG_GAP"][mid], _mir], [0.5, _ml]
            elif ice and not gl:  # B0's ICEBERG fallback, plus the Mirror
                _srcs, _lams = [ice, _mir], [scope["ICE_LAM"], _ml]
            else:
                _srcs, _lams = [_mir], [_ml]
            order = scope["gl_fuse"].rerank_multi(
                candidates, keys, scores, [scope["_form2"](s) for s in candidates], _srcs, _lams, top_n=len(candidates))
            candidates = [candidates[i] for i in order]
            audit["branch"] = "mirror_" + _arm.lower()
            audit["mirror_rows"] = True
            audit["mirror_finite_count"] = _finite_coverage(_mir, candidates, keys)
        elif ice and gl:
            # flexonafft v47: joint ICE + proxy GL only on N1 treatment rows.
'''
OVERLAY_REPORT_OLD = '''            "provenance": provenance,
            "limitations": [
'''
OVERLAY_REPORT_NEW = '''            "exp024": {
                "arm": scope.get("EXP024_ARM", "B0"), "mirror_lam": scope.get("MIRROR_LAM"),
                "mirror_rows": sum(a["mirror_rows"] for a in audits),
                "mirror_rows_changed": sum(a["mirror_rows"] and a["changed"] for a in audits),
                "mirror_rows_changed_top1": sum(a["mirror_rows"] and a["changed_top1"] for a in audits),
            },
            "provenance": provenance,
            "limitations": [
'''
OVERLAY_DEL_OLD = "FACTORIAL_REPORT = _factorial_entry(globals())\ndel _factorial_entry"
OVERLAY_DEL_NEW = "FACTORIAL_REPORT = _factorial_entry(globals())      # EXP024 BX: the function is kept for the multi-arm loop below"


def bx_cell(e2r2_source: str, passes: list[tuple[str, str, float]]) -> str:
    """Local-only multi-arm cell: re-runs the E006 overlay and the E2R2 insert on the SAME stage outputs for each (label, arm, Mirror weight)."""
    return f'''if os.environ.get('EXP024_BX') == '1':
    # EXP024 Part C (local evidence only): B0's output is already in submission.csv; the other arms re-run the final overlay (cell 33 logic) and the E2R2 insert
    # on the identical upstream state, so the arms differ only in the final joint re-rank.
    import shutil as _bx_shutil
    _BX_E2R2_SRC = {e2r2_source!r}
    _bx_shutil.copyfile('submission.csv', 'submission_B0.csv')
    _bx_shutil.copyfile('experiment_audit_factorial.json', 'audit_B0.json')
    _bx_shutil.copyfile('experiment_audit_factorial.csv', 'audit_B0.csv')
    _bx_shutil.copyfile('e2r2_stats.json', 'e2r2_B0.json')
    _bx_b0 = open('submission.csv', 'rb').read()
    BX_REPORTS = {{}}
    for _label, _arm, _lam in {passes!r}:
        EXP024_ARM, MIRROR_LAM = _arm, _lam
        _bx_shutil.copyfile('submission_e004_control.csv', 'submission.csv')   # the E004 bytes the overlay asserts against
        BX_REPORTS[_label] = _factorial_entry(globals())
        exec(compile(_BX_E2R2_SRC, 'exp024_e2r2', 'exec'), globals())
        _bx_shutil.copyfile('submission.csv', f'submission_{{_label}}.csv')
        _bx_shutil.copyfile('experiment_audit_factorial.json', f'audit_{{_label}}.json')
        _bx_shutil.copyfile('experiment_audit_factorial.csv', f'audit_{{_label}}.csv')
        _bx_shutil.copyfile('e2r2_stats.json', f'e2r2_{{_label}}.json')
        print('EXP024 BX pass', _label, _arm, _lam, 'changed rows vs B0:',
              sum(a != b for a, b in zip(open(f'submission_{{_label}}.csv').read().splitlines(), _bx_b0.decode().splitlines())), flush=True)
    EXP024_ARM, MIRROR_LAM = 'B0', 1.0
    open('submission.csv', 'wb').write(_bx_b0)
'''


def receipt_mirror_block() -> str:
    return '''_receipt['exp024_arm'] = {'arm': globals().get('EXP024_ARM'), 'mirror_lam': globals().get('MIRROR_LAM'), 'mirror_health': globals().get('MIRROR_HEALTH'),
                          'mirror_stats': globals().get('MIRROR_STATS'),
                          'overlay': (FACTORIAL_REPORT or {}).get('exp024') if isinstance(globals().get('FACTORIAL_REPORT'), dict) else None,
                          'mirror_manifest_sha256': EXP024_MIRROR_MANIFEST_SHA256, 'mirror_ckpt_sha256': EXP024_MIRROR_CKPT_SHA256}
if not str(globals().get('MIRROR_HEALTH', '')).startswith('MIRROR OK'):
    _receipt['status'] = 'degraded: ' + str(globals().get('MIRROR_HEALTH'))[:200]
'''
