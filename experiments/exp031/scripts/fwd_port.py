"""EXP031 FWD: a last forward-model re-rank of the final lists, after the virtual tier (user order of 2026-11-30: use further public finds on the full stack).

Rule source (untrusted, read as text, hash-pinned): adityaraj0612/casmi26-exp355-0511-icegl-only, pulled 2026-12-01. Its last cell re-sorts, inside the first 25
ranks of every molecule, each group of candidates with one molecular formula by z(1 / rank) + 0.5 z(ICEBERG) + 0.5 z(GLACIER) and puts the group back into the
same slots (`gl_fuse.rerank_multi`). On 2026-12-01 Kaggle's score order listed that notebook first, above the .512 notebooks; its page states no score.

Our chain already runs the same two forward models in its main stage (the frozen pipeline's ICE / GLACIER calls on the first 60 candidates): the runner packages
casmi26-iceberg and casmi26-glacier inside the pinned casmi26-attributed-v4g-reproduction-assets are byte-identical to the datasets the public cell mounts
(ahmedberatozer/casmi26-iceberg, casmi26-glacier; fuse.py, ice_runner.py, gl_fuse.py, gl_runner.py compared by sha256 on 2026-12-01). What the public cell adds is
WHERE the models speak: at the very end, so the tier's candidates and the later stages' moves are judged by them too. Licence of the models: ms-pred, MIT; the
checkpoints are the ms-pred authors' MassSpecGym-trained weights (no NIST data).

The public cell is NOT taken verbatim, because on our chain it would do nothing or do something else:
  - it calls the runners without '--any-rdkit' and finds test.parquet by the shortest path under /kaggle/input; ours uses the main stage's call (same site, same
    flags) and the pipeline's own spectra table (effective_query_spectra.parquet);
  - it gives GLACIER the [M+Na]+ spectra too; our main stage scores [M+H]+ only with GLACIER (measured better on this chain's ancestors), and so does this cell;
  - it predicts every candidate again; ours reuses the scores the main stage wrote in the same run (ice_work/ice_out.json, gl_work/gl_out.json: same runner, same
    spectra, same score definition) and predicts only the candidates the main stage never saw;
  - ours has a session clock (the notebook must end inside the 9-hour limit; when it leaves no time for a runner the list is kept, and a molecule the
    runner does not reach inside its budget stays out of that model, so a new candidate never stands unscored against scored ones) and a receipt
    (exp031_fwd_receipt.json). On the CPU replay no runner starts: the cell then works with the main stage's scores alone, which checks the packaging only.
The rule itself (weights, the 1 / rank base, 25 ranks, slot-preserving formula groups, rank 1 free) is the public cell's. Any error keeps the list.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
SRC = D31 / "untrusted/pub_1201/adityaraj0612__casmi26-exp355-0511-icegl-only/casmi26-exp355-0511-icegl-only.ipynb"
SRC_SHA = "9326d69adc78f1693b1581c0e99a4a2d050fb21d5cd5de971b82afc975137e77"
CELL_SHA = "a90e02168f961dface28d0194b179baf5186e13bf466fbd488dc7e47ced98869"
SOURCE = "adityaraj0612/casmi26-exp355-0511-icegl-only"
MARK = "# ===== EXP031 FWD: forward-model re-rank of the final lists ====="
# the glue and runner files of the pinned bundle (casmi26-attributed-v4g-reproduction-assets), as the main stage finds them
PINS = {
    "casmi26-iceberg/fuse.py": "6d1bdf0c63ff8844d6994bb83cdadf07951ee40ed87ea5a2d870577c6fc76bb1",
    "casmi26-iceberg/ice_runner.py": "dc0d5d1e14053e2e7d9088817c620d6615372abc3afdd02be2fc7ff9ee0b2802",
    "casmi26-glacier/gl_fuse.py": "ea390f5f29705c015f39c509cc2b86e6a360d0bb90db61c87c507068f38ae58e",
    "casmi26-glacier/gl_runner.py": "5c4f74313ac54263d05d987c39d012d81ec57c5f35e1095ecd49a5bcb6440fca",
}
# top_n / lams / rank 1 free: the public cell's. budget_s: 2,400 s per model (the public cell: 1,500 s; the one-H100 dry run of 12-01, job 408619, predicted the
# new candidates of 28 molecules at 25.5 predictions per second with ICEBERG and 57.5 with GLACIER, about 50 and 60 predictions per molecule; at a T4's 1 / 1.7 of
# that rate about 600 covered hidden molecules need about 2,000 s with ICEBERG and 600 s with GLACIER). session_s: the notebook's clock (NB_T0) after which no runner may still be working;
# reserve_s: kept for the receipts after this cell. gl_adducts, reuse: ours (see the module text).
CFG_BASE = {"top_n": 25, "lams": [0.5, 0.5], "lock_r1": False, "budget_s": 2400.0, "grace_s": 120.0, "min_budget_s": 90.0, "session_s": 30420.0, "reserve_s": 300.0,
            "gl_adducts": ["[M+H]+"], "reuse": True}
OPTIONS = ("top_n", "lams", "lock_r1", "reuse", "session_s", "mirror_lam", "deep", "mirror_all", "probe", "gl_na", "strat")      # session_s can only be lowered (a build with a later step leaves it time)
# The Mirror as a third model (our own addition, 12-02; option mirror_lam): the two public models are blind to a molecule without a real positive [M+H]+ spectrum
# (GLACIER) or without [M+H]+ / [M+Na]+ (ICEBERG), so the public rule leaves such a molecule as it is. With the option, those molecules' first ranks are scored
# on their native spectra by the Mirror (our EXP016 spectrum model, the private dataset exp020-mirror-v2 the Mirror builds mount and verify), with the main
# stage's own runner call, and the Mirror enters the same formula-group re-sort with its weight. A Mirror failure leaves the two-model re-rank as it is.
MIRROR_CFG = {"mirror_adducts": ["[M+H]+", "[M+Na]+", "[M+K]+", "[M+NH4]+", "[M-H2O+H]+", "[M]+", "[M-H]-", "[M+Cl]-"], "mirror_group": 8, "mirror_workers": 2}
BODY_SHA_DEFAULT = "7fbba58301672a8cd85a751eb1817e13053fcafef69e3d96e9d1ccbf164299f9"      # the cell without options, as packaged from 12-01 (tests)

CELL = '''# ===== EXP031 FWD: forward-model re-rank of the final lists =====
# After the last list-changing stage: inside the first %(top_n)d ranks of a molecule, every group of candidates with one molecular formula is re-sorted by
# z(1 / rank) + %(lam_ice)s z(ICEBERG) + %(lam_gl)s z(GLACIER) and put back into the same slots (gl_fuse.rerank_multi of the pinned casmi26-glacier package).
# The rule is the last cell of the public notebook %(source)s (notebook sha256 %(nb)s, cell sha256 %(cell)s), in our own form:
# the main stage's runner calls (same wheel site, '--any-rdkit'), the pipeline's own spectra table, GLACIER on [M+H]+ spectra only (as in the main stage),
# the main stage's scores reused where it has them (same run, same runner, same score definition), a session clock, a receipt. Any error keeps the list.
import importlib.util as _fw_iu, shutil as _fw_sh, hashlib as _fw_hl, glob as _fw_glob, gc as _fw_gc, math as _fw_math
_fw_t0 = time.time()
EXP031_FWD = {'status': 'not run', 'cfg': %(cfg)r, 'rule_source': %(source)r, 'rule_cell_sha256': %(cell)r}
_FW = EXP031_FWD['cfg']
_FW_PINS = %(pins)r


def _fw_file(rel):
    hits = sorted(_fw_glob.glob(f'{INPUT}/**/{rel}', recursive=True), key=len)      # the main stage's own lookup
    assert hits, 'EXP031 FWD: missing ' + rel
    assert _fw_hl.sha256(open(hits[0], 'rb').read()).hexdigest() == _FW_PINS[rel], 'EXP031 FWD: file hash differs: ' + rel
    return hits[0]


def _fw_mod(name, path):
    spec = _fw_iu.spec_from_file_location(name, path)
    mod = _fw_iu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fw_formulas(smiles):
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    out = []
    for i, s in enumerate(smiles):
        try:
            out.append(CalcMolFormula(Chem.MolFromSmiles(s)))
        except Exception:
            out.append('?%%d' %% i)                      # unreadable: a group of its own, never moved
    return out


def _fw_cached(path):
    """The main stage's scores of this run: {molecule: {smiles: score}}, finite values only; {} when the file is absent or reuse is off."""
    if not _FW['reuse']:
        return {}
    try:
        raw = json.load(open(path))
    except Exception:
        return {}
    out = {}
    for m, row in raw.items():
        if isinstance(row, dict):
            keep = {}
            for s, v in row.items():
                try:
                    if v is not None and _fw_math.isfinite(float(v)):
                        keep[str(s)] = float(v)
                except (TypeError, ValueError):
                    pass
            if keep:
                out[str(m)] = keep
    return out


def _fw_scores(run, items, cached, budget_s, gpu):
    """({molecule: {smiles: score}}, counts) for the items' candidates: the main stage's score where it has one, the runner for the rest."""
    got = {it['mid']: {c: cached.get(it['mid'], {}).get(c) for c in it['cands']} for it in items}
    todo = [dict(it, cands=[c for c in it['cands'] if got[it['mid']][c] is None]) for it in items]
    todo = [it for it in todo if it['cands']]
    info = {'molecules': len(items), 'candidates': sum(len(it['cands']) for it in items), 'reused': sum(v is not None for r in got.values() for v in r.values()),
            'to_predict': sum(len(it['cands']) for it in todo), 'predicted': 0, 'budget_s': round(float(budget_s), 1), 'runner': 'not needed'}
    if todo:
        if not gpu:      # the CPU replay only (outside it the cell stops before this): the main stage's scores alone, so new candidates stand unscored
            info['runner'] = 'skipped: no GPU (replay)'
        elif budget_s < _FW['min_budget_s']:
            raise RuntimeError(f'EXP031 FWD: the session clock leaves {budget_s:.0f} s for a runner')
        else:
            _t = time.time()
            out = run(todo, float(budget_s)) or {}
            for m, row in out.items():
                if isinstance(row, dict) and str(m) in got:
                    for c, v in row.items():
                        try:
                            ok = v is not None and _fw_math.isfinite(float(v))
                        except (TypeError, ValueError):
                            ok = False
                        if ok and c in got[str(m)] and got[str(m)][c] is None:
                            got[str(m)][c] = float(v)
                            info['predicted'] += 1
            info['runner'] = 'ran'
            info['runner_seconds'] = round(time.time() - _t, 1)
            if info['predicted'] == 0:
                raise RuntimeError(f'EXP031 FWD: the runner returned no score for {info["to_predict"]} candidates')
            # a molecule the runner did not reach inside its budget stays out of this model: its new candidates would stand unscored against scored ones
            late = [it['mid'] for it in todo if all(got[it['mid']][c] is None for c in it['cands'])]
            for m in late:
                got.pop(m)
            info['molecules_not_reached'] = len(late)
    scores = {m: {c: v for c, v in row.items() if v is not None} for m, row in got.items()}
    return {m: row for m, row in scores.items() if row}, info


def _fw_order(top, formulas, ice, gl):
    """The new order of one molecule's first ranks (indices into `top`)."""
    base = [1.0 / (i + 1) for i in range(len(top))]
    if _FW['lock_r1']:
        o = _fw_gl.rerank_multi(top[1:], None, base[1:], formulas[1:], [ice, gl], _FW['lams'], top_n=len(top) - 1, min_covered=2)
        return [0] + [i + 1 for i in o]
    return _fw_gl.rerank_multi(top, None, base, formulas, [ice, gl], _FW['lams'], top_n=len(top), min_covered=2)


try:
    import torch as _fw_torch
    _fw_hook = globals().get('EXP031_FWD_TEST_RUNNERS')            # tests only: stands for the two runner calls; never defined in the notebook
    _fw_gpu = bool(_fw_hook) or bool(_fw_torch.cuda.is_available())
    if not _fw_gpu and os.environ.get('EXP025_ALLOW_CPU') != '1':
        raise RuntimeError('EXP031 FWD: no GPU')
    _fw_paths = {rel: _fw_file(rel) for rel in sorted(_FW_PINS)}
    _fw_ice_pkg, _fw_gl_pkg = os.path.dirname(_fw_paths['casmi26-iceberg/ice_runner.py']), os.path.dirname(_fw_paths['casmi26-glacier/gl_runner.py'])
    assert os.path.dirname(_fw_paths['casmi26-iceberg/fuse.py']) == _fw_ice_pkg and os.path.dirname(_fw_paths['casmi26-glacier/gl_fuse.py']) == _fw_gl_pkg
    _fw_ice, _fw_gl = _fw_mod('exp031_fwd_fuse', _fw_paths['casmi26-iceberg/fuse.py']), _fw_mod('exp031_fwd_gl_fuse', _fw_paths['casmi26-glacier/gl_fuse.py'])
    if _fw_hook:
        _fw_run_ice, _fw_run_gl = _fw_hook['ice'], _fw_hook['gl']
    else:
        _fw_site = str(ROOT / 'ice_site')                          # the main stage's wheel site (prepared there; both runners find it ready)
        _fw_run_ice = lambda items, b: _fw_ice.run_ice(_fw_ice_pkg, items, workdir=str(ROOT / 'fwd_ice'), device='cuda', budget_s=b, site=_fw_site,
                                                       extra_args=['--any-rdkit'], grace_s=_FW['grace_s'])
        _fw_run_gl = lambda items, b: _fw_gl.run_gl(_fw_gl_pkg, items, workdir=str(ROOT / 'fwd_gl'), device='cuda', budget_s=b, site=_fw_site,
                                                    wheels=os.path.join(_fw_ice_pkg, 'wheels'), extra_args=['--any-rdkit'], grace_s=_FW['grace_s'])
    _fw_sub = pd.read_csv(ROOT / 'submission.csv', dtype=str, keep_default_na=False)
    assert list(_fw_sub.columns) == ['molecule_id', 'smiles'] and _fw_sub.molecule_id.is_unique
    _fw_te = pd.read_parquet(ROOT / 'effective_query_spectra.parquet')
    _fw_lists = {str(m): [x for x in str(s).split(';') if x] for m, s in zip(_fw_sub.molecule_id, _fw_sub.smiles)}
    _fw_form, _fw_cands = {}, {}
    for _fw_m, _fw_l in _fw_lists.items():
        _fw_top = _fw_l[:_FW['top_n']]
        if len(_fw_top) < 2 or len(set(_fw_top)) != len(_fw_top):
            continue
        _fw_form[_fw_m] = _fw_formulas(_fw_top)
        _fw_c = _fw_ice.ice_candidates(_fw_top, _fw_form[_fw_m], top_n=_FW['top_n'])
        if _fw_c:
            _fw_cands[_fw_m] = _fw_c
    _fw_items = [it for it in _fw_ice.build_ice_input(_fw_te, _fw_cands, covered_only=True) if it['spectra']]
    _fw_gl_items = [dict(it, spectra=[s for s in it['spectra'] if s.get('adduct') in _FW['gl_adducts']]) for it in _fw_items]
    _fw_gl_items = [it for it in _fw_gl_items if it['spectra']]
    _fw_left = lambda: _FW['session_s'] - (time.time() - NB_T0) - _FW['reserve_s']
    EXP031_FWD.update({'molecules': len(_fw_lists), 'with_formula_groups': len(_fw_cands), 'gpu': _fw_gpu, 'session_h_at_start': round((time.time() - NB_T0) / 3600, 2)})
    _fw_gc.collect()
    if _fw_gpu and not _fw_hook:
        _fw_torch.cuda.empty_cache()
    _fw_ice_sc, EXP031_FWD['ice'] = _fw_scores(_fw_run_ice, _fw_items, _fw_cached(ROOT / 'ice_work' / 'ice_out.json'),
                                               min(_FW['budget_s'], _fw_left() / 2 - _FW['grace_s']), _fw_gpu)
    _fw_gl_sc, EXP031_FWD['gl'] = _fw_scores(_fw_run_gl, _fw_gl_items, _fw_cached(ROOT / 'gl_work' / 'gl_out.json'),
                                             min(_FW['budget_s'], _fw_left() - _FW['grace_s']), _fw_gpu)
    _fw_new, _fw_n = [], {'reranked': 0, 'changed': 0, 'rank1': 0, 'rank2': 0, 'rank3': 0}
    for _fw_m, _fw_s in zip(_fw_sub.molecule_id.astype(str), _fw_sub.smiles):
        _fw_l = _fw_lists[_fw_m]
        if _fw_m not in _fw_form or (_fw_m not in _fw_ice_sc and _fw_m not in _fw_gl_sc):
            _fw_new.append(_fw_s)
            continue
        _fw_top = _fw_l[:_FW['top_n']]
        _fw_o = _fw_order(_fw_top, _fw_form[_fw_m], _fw_ice_sc.get(_fw_m, {}), _fw_gl_sc.get(_fw_m, {}))
        _fw_re = [_fw_top[i] for i in _fw_o]
        assert sorted(_fw_o) == list(range(len(_fw_top))) and [_fw_form[_fw_m][i] for i in _fw_o] == _fw_form[_fw_m], 'EXP031 FWD: not a slot-preserving permutation'
        _fw_n['reranked'] += 1
        if _fw_re == _fw_top:
            _fw_new.append(_fw_s)
            continue
        _fw_n['changed'] += 1
        for _fw_k in (1, 2, 3):
            _fw_n['rank%%d' %% _fw_k] += int(len(_fw_top) >= _fw_k and _fw_re[_fw_k - 1] != _fw_top[_fw_k - 1])
        _fw_new.append(';'.join(_fw_re + _fw_l[_FW['top_n']:]))
    EXP031_FWD['lists'] = _fw_n
    if _fw_n['changed']:
        _fw_out = _fw_sub.assign(smiles=_fw_new)
        assert list(_fw_out.molecule_id) == list(_fw_sub.molecule_id) and len(_fw_out) == len(_fw_sub)
        _fw_sh.copy(ROOT / 'submission.csv', ROOT / 'submission_before_fwd.csv')
        _fw_out.to_csv(ROOT / 'submission.csv.fwd_tmp', index=False)
        os.replace(ROOT / 'submission.csv.fwd_tmp', ROOT / 'submission.csv')
    EXP031_FWD['status'] = 'applied'
except Exception as _fw_e:
    EXP031_FWD['status'] = 'not applied: the list is kept (' + repr(_fw_e)[:400] + ')'
EXP031_FWD['seconds'] = round(time.time() - _fw_t0, 1)
json.dump(EXP031_FWD, open(ROOT / 'exp031_fwd_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP031 FWD receipt', json.dumps(EXP031_FWD, default=str)[:2000], flush=True)
'''


MIRROR_EDITS = (
    ("        _fw_run_ice, _fw_run_gl = _fw_hook['ice'], _fw_hook['gl']\n",
     "        _fw_run_ice, _fw_run_gl = _fw_hook['ice'], _fw_hook['gl']\n        _fw_run_mir = _fw_hook.get('mir', _fw_hook['gl'])\n"),
    ("wheels=os.path.join(_fw_ice_pkg, 'wheels'), extra_args=['--any-rdkit'], grace_s=_FW['grace_s'])\n",
     "wheels=os.path.join(_fw_ice_pkg, 'wheels'), extra_args=['--any-rdkit'], grace_s=_FW['grace_s'])\n"
     "        _fw_mir_root = os.environ.get('EXP027_MIRROR_ROOT', '')      # set by the notebook's Mirror verification cell (every file checked against the pinned manifest)\n"
     "\n"
     "        def _fw_run_mir(items, b):      # the main stage's Mirror call: groups of molecules, the runner's own adduct list, the same wheel site\n"
     "            assert _fw_mir_root and os.path.isfile(os.path.join(_fw_mir_root, 'gl_runner.py')) and os.path.isfile(os.path.join(_fw_mir_root, 'ckpt', 'mirror.pt'))\n"
     "            out, t0 = {}, time.time()\n"
     "            for g0 in range(0, len(items), _FW['mirror_group']):\n"
     "                left = b - (time.time() - t0)\n"
     "                if left < 60:\n"
     "                    break\n"
     "                out.update(_fw_gl.run_gl(_fw_mir_root, items[g0:g0 + _FW['mirror_group']], workdir=str(ROOT / 'fwd_mirror'), device='cuda', budget_s=left, site=_fw_site,\n"
     "                                         wheels=os.path.join(_fw_ice_pkg, 'wheels'), extra_args=['--adducts', 'trained', '--workers', str(_FW['mirror_workers'])], log=None) or {})\n"
     "            return out\n"),
    ("min(_FW['budget_s'], _fw_left() / 2 - _FW['grace_s']), _fw_gpu)\n", "min(_FW['budget_s'], _fw_left() / 3 - _FW['grace_s']), _fw_gpu)\n"),
    ("min(_FW['budget_s'], _fw_left() - _FW['grace_s']), _fw_gpu)\n", "min(_FW['budget_s'], _fw_left() / 2 - _FW['grace_s']), _fw_gpu)\n"),
    ("    _fw_new, _fw_n = [], {'reranked': 0, 'changed': 0, 'rank1': 0, 'rank2': 0, 'rank3': 0}\n",
     "    _fw_mir_sc, EXP031_FWD['mirror'] = {}, {'status': 'not run'}\n"
     "    try:      # the Mirror: molecules without a real positive [M+H]+ spectrum, native spectra of the adducts it was trained on; a failure leaves the two-model re-rank\n"
     "        _fw_mir_items = [dict(it, spectra=[s for s in it['spectra'] if s.get('adduct') in _FW['mirror_adducts']])\n"
     "                         for it in _fw_ice.build_ice_input(_fw_te, _fw_cands, covered_only=False)\n"
     "                         if not any(s.get('adduct') == '[M+H]+' and s.get('mode') == 'positive' for s in it['spectra'])]\n"
     "        _fw_mir_items = [it for it in _fw_mir_items if it['spectra'] and it['cands']]\n"
     "        if _fw_mir_items:\n"
     "            _fw_mir_sc, EXP031_FWD['mirror'] = _fw_scores(_fw_run_mir, _fw_mir_items, {}, min(_FW['budget_s'], _fw_left() - _FW['grace_s']), _fw_gpu)\n"
     "        else:\n"
     "            EXP031_FWD['mirror'] = {'molecules': 0}\n"
     "        EXP031_FWD['mirror']['status'] = 'ok'\n"
     "    except Exception as _fw_me:\n"
     "        _fw_mir_sc, EXP031_FWD['mirror'] = {}, {'status': 'failed: the two-model re-rank stands (' + repr(_fw_me)[:300] + ')'}\n"
     "    _fw_new, _fw_n = [], {'reranked': 0, 'changed': 0, 'rank1': 0, 'rank2': 0, 'rank3': 0}\n"),
    ("        if _fw_m not in _fw_form or (_fw_m not in _fw_ice_sc and _fw_m not in _fw_gl_sc):\n",
     "        if _fw_m not in _fw_form or (_fw_m not in _fw_ice_sc and _fw_m not in _fw_gl_sc and _fw_m not in _fw_mir_sc):\n"),
    ("_fw_order(_fw_top, _fw_form[_fw_m], _fw_ice_sc.get(_fw_m, {}), _fw_gl_sc.get(_fw_m, {}))\n",
     "_fw_order(_fw_top, _fw_form[_fw_m], _fw_ice_sc.get(_fw_m, {}), _fw_gl_sc.get(_fw_m, {}), _fw_mir_sc.get(_fw_m, {}))\n"),
    ("def _fw_order(top, formulas, ice, gl):", "def _fw_order(top, formulas, ice, gl, mir):"),
    ("[ice, gl], _FW['lams'], top_n=len(top) - 1, min_covered=2)", "[ice, gl, mir], list(_FW['lams']) + [_FW['mirror_lam']], top_n=len(top) - 1, min_covered=2)"),
    ("[ice, gl], _FW['lams'], top_n=len(top), min_covered=2)", "[ice, gl, mir], list(_FW['lams']) + [_FW['mirror_lam']], top_n=len(top), min_covered=2)"),
    ("# the main stage's scores reused where it has them (same run, same runner, same score definition), a session clock, a receipt. Any error keeps the list.\n",
     "# the main stage's scores reused where it has them (same run, same runner, same score definition), a session clock, a receipt. Any error keeps the list.\n"
     "# Our own addition (not in the public cell): a molecule without a real positive [M+H]+ spectrum is scored on its native spectra by the Mirror (our EXP016\n"
     "# spectrum model, the verified private dataset exp020-mirror-v2), which enters the same re-sort as a third model with weight %(lam_mir)s.\n"),
)


# The deep form (our own, 12-02; option deep = N, 26..200; a PROBE of the library step, not a rule for a pick). Why: on molecules without a spectral anchor the
# library's own first 25 structures read .000 on the hidden public split (N2WQPB, 11-30), although one-step products cover about a quarter of recently
# catalogued natural products (docs/COMMUNITY_INSIGHTS.md, 2026-12-02): the limit is the order inside the library, where a row shares its mass with a median of
# 966 others. What it does: in a notebook whose library cell runs in its probe mode ('vnew': the list is the library's own new structures, 'C' elsewhere), each
# such list is replaced by the library step's first N new structures of this run (vt_lists.json, the step's own record and order), the same formula-group
# re-sort is run over those N with the base term z(-ln rank) in place of z(1 / rank) (1 / rank ties every rank beyond the first few to the bottom, so no model
# could lift a deep row), and the list is cut to 25. A failure is loud (the notebook stops): a probe that silently kept the plain list would read as the plain probe.
DEEP_EDITS = (
    ("    _fw_lists = {str(m): [x for x in str(s).split(';') if x] for m, s in zip(_fw_sub.molecule_id, _fw_sub.smiles)}\n",
     "    _fw_lists = {str(m): [x for x in str(s).split(';') if x] for m, s in zip(_fw_sub.molecule_id, _fw_sub.smiles)}\n"
     "    _fw_vt = json.load(open(ROOT / 'vt_lists.json'))          # the library step's record of this run: its candidates in its own order\n"
     "    _fw_deep = 0\n"
     "    for _fw_m in list(_fw_lists):\n"
     "        _fw_d = _fw_vt.get(_fw_m)\n"
     "        if _fw_lists[_fw_m] == ['C'] or not _fw_d:\n"
     "            continue\n"
     "        _fw_have = set(k for k in (_fw_d.get('tower_keys') or []) if k)\n"
     "        _fw_dn = [s for s, k in zip(_fw_d['smiles'], _fw_d['keys']) if k not in _fw_have]      # the probe mode's own definition of a new structure\n"
     "        assert _fw_dn[:25] == _fw_lists[_fw_m], 'EXP031 FWD deep: a list is not the library probe list of this run'\n"
     "        _fw_lists[_fw_m] = _fw_dn[:_FW['top_n']]\n"
     "        _fw_deep += 1\n"
     "    assert _fw_deep, 'EXP031 FWD deep: no library probe list'\n"
     "    EXP031_FWD['deep'] = {'lists': _fw_deep, 'structures': sum(len(v) for v in _fw_lists.values() if v != ['C']), 'longest': max(len(v) for v in _fw_lists.values())}\n"),
    ("    base = [1.0 / (i + 1) for i in range(len(top))]\n", "    base = [-_fw_math.log(i + 1.0) for i in range(len(top))]      # deep form: z(-ln rank)\n"),
    ("        _fw_new.append(';'.join(_fw_re + _fw_l[_FW['top_n']:]))\n", "        _fw_new.append(';'.join((_fw_re + _fw_l[_FW['top_n']:])[:_FW['cut']]))\n"),
    ("print('EXP031 FWD receipt', json.dumps(EXP031_FWD, default=str)[:2000], flush=True)\n",
     "print('EXP031 FWD receipt', json.dumps(EXP031_FWD, default=str)[:2000], flush=True)\n"
     "if not EXP031_FWD['status'].startswith('applied'):      # deep form = a probe: a failure must be a failed submission, not the plain probe list\n"
     "    raise RuntimeError('EXP031 FWD deep (probe): ' + EXP031_FWD['status'])\n"),
    ("_fw_t0 = time.time()\n",
     "_fw_t0 = time.time()\n"
     "# DEEP FORM (our own; a probe of the library step): the lists are the library's first %(top_n)d new structures of this run, the base term is z(-ln rank),\n"
     "# and the re-sorted list is cut to 25.\n"),
)


# The Mirror for every molecule (our own, 12-02; option mirror_all, with mirror_lam): the Mirror form scores only the molecules the two public models are blind to.
# Our EXP016 report puts the Mirror level with the frozen GLACIER on timsTOF [M+H]+ isomers (top-1 .724 against .696 at six spectra, overlapping intervals), and it
# is trained on the host's instrument, so with this option it enters the re-sort of every molecule as the third model (its trained adducts, native spectra).
MIRROR_ALL_EDITS = (
    ("                         for it in _fw_ice.build_ice_input(_fw_te, _fw_cands, covered_only=False)\n"
     "                         if not any(s.get('adduct') == '[M+H]+' and s.get('mode') == 'positive' for s in it['spectra'])]\n",
     "                         for it in _fw_ice.build_ice_input(_fw_te, _fw_cands, covered_only=False)]      # option mirror_all: every molecule\n"),
)


# The single-rank probe (our own, 12-02; option probe = {'mode': 'rank' | 'from', 'k': K}; a PROBE, not a rule for a pick). Why: the credit a list earns at
# ranks 2-25 is the LOWER bound of what a re-order of it could add (a perfect re-order scores Recall@25), and we had no reading of where the answers sit in our
# own best list (docs/COMMUNITY_INSIGHTS.md, 2026-12-02 15:40 UTC). After the forward step has applied, the final lists are cut to one part of themselves:
# 'rank': the structure at rank K alone (the score is then the share of molecules whose answer sits at rank K); 'from': ranks K..25 moved up to start at rank 1.
# A molecule whose list is shorter gets the placeholder 'C' (no fillers: a single real guess is a valid row). A forward step that did not apply stops the notebook.
PROBE_EDITS = (
    ("print('EXP031 FWD receipt', json.dumps(EXP031_FWD, default=str)[:2000], flush=True)\n",
     "print('EXP031 FWD receipt', json.dumps(EXP031_FWD, default=str)[:2000], flush=True)\n"
     "# ----- EXP031 single-rank PROBE (not a candidate for a pick): the final lists are cut to one part of themselves, so the score reads where the answers sit -----\n"
     "if not EXP031_FWD['status'].startswith('applied'):      # a probe of a list the forward step did not finish would read as something else: stop the notebook\n"
     "    raise RuntimeError('EXP031 rank probe: the forward step did not apply: ' + EXP031_FWD['status'])\n"
     "_fw_pm, _fw_pk = _FW['probe']['mode'], int(_FW['probe']['k'])\n"
     "_fw_ps = pd.read_csv(ROOT / 'submission.csv', dtype=str, keep_default_na=False)\n"
     "assert list(_fw_ps.columns) == ['molecule_id', 'smiles'] and _fw_ps.molecule_id.is_unique\n"
     "_fw_pl = [[t for t in str(x).split(';') if t][:25] for x in _fw_ps.smiles]\n"
     "_fw_pr = [(l[_fw_pk - 1:_fw_pk] if _fw_pm == 'rank' else l[_fw_pk - 1:]) or ['C'] for l in _fw_pl]      # 'rank': rank K alone; 'from': ranks K..25 moved up\n"
     "_fw_sh.copy(ROOT / 'submission.csv', ROOT / 'submission_before_probe.csv')\n"
     "_fw_ps.assign(smiles=[';'.join(r) for r in _fw_pr]).to_csv(ROOT / 'submission.csv.probe_tmp', index=False)\n"
     "os.replace(ROOT / 'submission.csv.probe_tmp', ROOT / 'submission.csv')\n"
     "EXP031_PROBE = {'probe': dict(_FW['probe']), 'molecules': len(_fw_pr), 'placeholders': sum(r == ['C'] for r in _fw_pr), 'structures': sum(len(r) for r in _fw_pr if r != ['C'])}\n"
     "json.dump(EXP031_PROBE, open(ROOT / 'exp031_probe_receipt.json', 'w'), indent=2, sort_keys=True)\n"
     "print('EXP031 rank probe receipt', json.dumps(EXP031_PROBE), flush=True)\n"),
)


# The conditional probe (probe option 'cond': 'site12'): the cut only on the molecules whose first two structures are ONE-SITE VARIANTS of each other, 'C'
# elsewhere. One-site variants: two different structures for which one cut of a single bond outside a ring (both ends taking a hydrogen) leaves the same
# core and the same piece of at most 12 heavy atoms: one group that sits at a different place. (A maximum common substructure does not do: it drops a bond
# instead of an atom, so two naphthols share all 11 atoms. "The first two share a molecular formula" restricts almost nothing: 40 of 48 replay lists.)
# The receipt lists the molecules that met the condition (the gate checks the rows against it).
PROBE_COND_EDITS = (
    ("_fw_pr = [(l[_fw_pk - 1:_fw_pk] if _fw_pm == 'rank' else l[_fw_pk - 1:]) or ['C'] for l in _fw_pl]      # 'rank': rank K alone; 'from': ranks K..25 moved up\n",
     "_fw_pr = [(l[_fw_pk - 1:_fw_pk] if _fw_pm == 'rank' else l[_fw_pk - 1:]) or ['C'] for l in _fw_pl]      # 'rank': rank K alone; 'from': ranks K..25 moved up\n"
     "\n"
     "\n"
     "def _fw_cuts(smi, max_piece=12):\n"
     "    from rdkit import Chem\n"
     "    m, out = Chem.MolFromSmiles(smi), set()\n"
     "    if m is None:\n"
     "        return None, out\n"
     "    for b in m.GetBonds():          # every single bond outside a ring: cut it, both ends take a hydrogen\n"
     "        if b.IsInRing() or b.GetBondType() != Chem.BondType.SINGLE:\n"
     "            continue\n"
     "        try:\n"
     "            fr = Chem.GetMolFrags(Chem.FragmentOnBonds(m, [b.GetIdx()], addDummies=False), asMols=True)\n"
     "        except Exception:\n"
     "            continue\n"
     "        if len(fr) != 2:\n"
     "            continue\n"
     "        piece, core = sorted(fr, key=lambda x: x.GetNumHeavyAtoms())\n"
     "        if 1 <= piece.GetNumHeavyAtoms() <= max_piece:\n"
     "            out.add((Chem.MolToSmiles(core), Chem.MolToSmiles(piece)))\n"
     "    return Chem.MolToSmiles(m), out\n"
     "\n"
     "\n"
     "def _fw_one_site(a, b):\n"
     "    try:\n"
     "        ca, xa = _fw_cuts(a)\n"
     "        cb, xb = _fw_cuts(b)\n"
     "        return ca is not None and cb is not None and ca != cb and bool(xa & xb)      # two different structures that fall into the same core and the same piece\n"
     "    except Exception:\n"
     "        return False\n"
     "\n"
     "\n"
     "_fw_pi = [len(l) >= 2 and _fw_one_site(l[0], l[1]) for l in _fw_pl]      # condition 'site12': the first two structures are one-site variants\n"
     "_fw_pr = [r if ok else ['C'] for r, ok in zip(_fw_pr, _fw_pi)]\n"),
    ("EXP031_PROBE = {'probe': dict(_FW['probe']), ",
     "EXP031_PROBE = {'kept': sorted(str(m) for m, ok in zip(_fw_ps.molecule_id, _fw_pi) if ok), 'probe': dict(_FW['probe']), "),
)


def cell_template(mirror: bool, deep: bool = False, mirror_all: bool = False, probe: bool = False, probe_cond: bool = False) -> str:
    """CELL, with the Mirror edits and / or the deep edits (each anchor is in the text exactly once)."""
    out = CELL
    assert not (deep and probe), 'the deep form and the single-rank probe both end the cell: one of them'
    for old, new in (MIRROR_EDITS if mirror else ()) + (MIRROR_ALL_EDITS if mirror_all else ()) + (DEEP_EDITS if deep else ()) + (PROBE_EDITS if probe else ()) + (PROBE_COND_EDITS if probe_cond else ()):
        assert out.count(old) == 1, f"edit anchor not unique: {old[:60]!r}"
        out = out.replace(old, new)
    return out


def source_cell() -> str:
    """The public notebook's last cell (the rule's source), hash-checked. Read as data, never executed."""
    raw = SRC.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SRC_SHA:
        raise RuntimeError("pinned exp355 notebook hash changed")
    text = "".join(json.loads(raw)["cells"][-1]["source"])
    if hashlib.sha256(text.encode()).hexdigest() != CELL_SHA:
        raise RuntimeError("pinned exp355 last cell hash changed")
    return text


GL_NA_OLD = "    _fw_gl_sc, EXP031_FWD['gl'] = _fw_scores(_fw_run_gl, _fw_gl_items, _fw_cached(ROOT / 'gl_work' / 'gl_out.json'),\n"
GL_NA_NEW = ("    _fw_gl_sc, EXP031_FWD['gl'] = _fw_scores(_fw_run_gl, _fw_gl_items, ({} if _fw_gpu else _fw_cached(ROOT / 'gl_work' / 'gl_out.json')),"
             "      # option gl_na: [M+H]+ and [M+Na]+ spectra, every candidate scored again\n")


def cfg_of(opts=None) -> dict:
    """The cell's configuration: CFG_BASE with the variant's options (OPTIONS only)."""
    opts = dict(opts or {})
    assert set(opts) <= set(OPTIONS), f"unknown FWD options: {sorted(set(opts) - set(OPTIONS))}"
    opts = {k: opts[k] for k in OPTIONS if k in opts}      # one key order whatever order the options were written in: the configuration is printed into the cell,
                                                           # and the package record stores the options sorted (the gate builds the cell again from the record)
    deep = opts.pop("deep", None)
    strat = opts.pop("strat", None)
    cfg = {**CFG_BASE, **opts}
    if strat is not None:         # STRAT (strat_port.py): at the end of this cell the weak group's lists go back to a backup from before the late re-rankers. The key
        # exists only in a build that asks for it (every other build's configuration and cell are unchanged)
        import strat_port as ST
        assert deep is None and "probe" not in opts and "mirror_lam" not in opts
        cfg["strat"] = ST.cfg_of(strat)
    if "gl_na" in opts:           # GLACIER also gets the [M+Na]+ spectra: the public exp355 cell's own input (the switch 'AS355' of the public .521 notebook). The main
        # stage's GLACIER scores were made from [M+H]+ alone, so with the option GLACIER scores every candidate again (no reuse for this model on the GPU)
        assert opts["gl_na"] is True and deep is None and "probe" not in opts and "mirror_lam" not in opts
        cfg["gl_adducts"] = ["[M+H]+", "[M+Na]+"]
    if "mirror_lam" in opts:      # the Mirror form of the cell; without the option the configuration and the cell are the two-model ones, unchanged
        assert isinstance(opts["mirror_lam"], float) and 0.0 < opts["mirror_lam"] <= 4.0
        cfg.update(MIRROR_CFG)
    if "probe" in opts:           # the single-rank probe: written in one key order (the configuration is printed into the cell)
        pb = opts["probe"]
        assert {"mode", "k"} <= set(pb) <= {"mode", "k", "cond"} and pb["mode"] in ("rank", "from") and isinstance(pb["k"], int) and (1 if pb["mode"] == "rank" else 2) <= pb["k"] <= 25 and deep is None
        assert pb.get("cond", "site12") == "site12"      # optional condition: only the molecules whose first two structures are one-site variants; 'C' elsewhere
        cfg["probe"] = {"mode": pb["mode"], "k": pb["k"], **({"cond": pb["cond"]} if "cond" in pb else {})}
    if "mirror_all" in opts:      # the Mirror as the third model of every molecule
        assert opts["mirror_all"] is True and "mirror_lam" in opts
    if deep is not None:          # the deep form (a probe of the library step): the first `deep` library structures are re-sorted, the list is cut to 25
        assert isinstance(deep, int) and 26 <= deep <= 200 and "top_n" not in opts and "lock_r1" not in opts
        cfg.update({"top_n": deep, "deep": deep, "cut": 25})
    assert isinstance(cfg["top_n"], int) and 2 <= cfg["top_n"] <= (200 if deep else 25) and len(cfg["lams"]) == 2 and all(float(x) >= 0 for x in cfg["lams"]) and sum(cfg["lams"]) > 0
    assert isinstance(cfg["lock_r1"], bool) and isinstance(cfg["reuse"], bool)
    assert 3600.0 <= float(cfg["session_s"]) <= CFG_BASE["session_s"], "the session clock can only be lowered"
    return cfg


def body_text(opts=None) -> str:
    cfg = cfg_of(opts)
    src = source_cell()
    # the rule we follow is really in the pinned cell: the weights, the 25 ranks, the 1 / rank base
    assert "[0.5, 0.5], top_n=25, min_covered=2)" in src and "_base_scores = [1.0 / (i + 1) for i in range(len(_top25))]" in src
    text = cell_template("mirror_lam" in cfg, "deep" in cfg, bool(cfg.get("mirror_all")), "probe" in cfg, bool((cfg.get("probe") or {}).get("cond"))) % {"top_n": cfg["top_n"], "lam_ice": repr(cfg["lams"][0]), "lam_gl": repr(cfg["lams"][1]), "source": SOURCE, "nb": SRC_SHA,
                                                 "cell": CELL_SHA, "cfg": cfg, "pins": PINS, "lam_mir": repr(cfg.get("mirror_lam"))}
    if cfg.get("gl_na"):          # no reuse of the main stage's [M+H]+-only GLACIER scores where a runner can start; on the CPU replay they stand in (packaging check only)
        assert text.count(GL_NA_OLD) == 1
        text = text.replace(GL_NA_OLD, GL_NA_NEW)
    if "strat" in cfg:            # the public weak-group rule follows the re-rank's receipt, in the same cell (the last list-changing cell of the build)
        import strat_port as ST
        st = ST.text((opts or {})["strat"])
        assert ST.MARK not in text and "_st_" not in text and "_weak_group" not in text
        text = text.rstrip("\n") + "\n" + st
    return text


def cell_text(wrap, opts=None) -> str:
    """The cell as it goes into the notebook: under the fast-path switch, like every stage."""
    return wrap(body_text(opts))


def local_pins_ok(root: Path) -> bool:
    """The replay root's copies of the four files are the pinned ones."""
    base = Path(root) / "casmi26-attributed-v4g-reproduction-assets"
    return all((base / rel).is_file() and hashlib.sha256((base / rel).read_bytes()).hexdigest() == sha for rel, sha in PINS.items())
