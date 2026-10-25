"""EXP023: build the dump notebook (dev R + observation) and the probe kernels from the packaged R notebook (exp019-r v1).

    build_notebooks.py dump  --out DIR                            R + engine-1 analogue capture + simulated-absence hook + cell 25 (state dump only; submission.csv stays R's)
    build_notebooks.py final --fixtures DIR --out DIR [--variants V1,V2,...] [--set key=value ...]
                                                                  one kernel per variant: R + analogue capture + cell 25 (generation stage + probe rows)

R's notebook is changed in four places only (asserted cell by cell):
  cell 0   one header line,
  cell 5   the fast-path guard: the fixture dataset is `exp023-probe-assets`, the fixture file is `probe_{EXP023_PROBE}.csv`, and the one constant `EXP023_PROBE`,
  cell 16  engine 1: its analogue-library structures are captured (Engine.analogs is wrapped read-only; R's lists are unchanged); in the dump notebook only, a simulated-absence hook
           hides each dev molecule's truth (library spectra, analogue channel, pool entry) from engine 1,
  cell 25  NEW: the EXP023 stage (genlib.py, mf_stage.py and gen_stage.py embedded verbatim, hash checked) and the probe rows as submission.csv.
A probe never changes R's lists: its rows hold only novel generated candidates, or the placeholder `C`.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
D23 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023")
R_DIR = D19 / "package/r_final"
R_NB = R_DIR / "kaggle/exp019_r.ipynb"
R_FIXTURE = R_DIR / "fixture_r/fixture_R.csv"
STAGE = REPO / "experiments/exp023/stage"
SOURCES = ("genlib.py", "mf_stage.py", "gen_stage.py", "integrate.py", "detector_features.py")
PROBE_DATASET = "exp023-probe-assets"
GEN_DATASET = "exp023-gen-assets"
VARIANT_NAMES = {"V1": "FWD-R", "V2": "REV-NP", "V3": "REV-ALL", "V4": "GA", "V5": "UNION-2", "DISP": "DISPLACEMENT", "ITAIL": "I-TAIL", "IGATE": "I-GATE", "V2B": "REV-NP-V11", "EDITG1": "EDIT-GROUP-GENERIC", "EDITG2": "EDIT-GROUP-DECORATION", "DISP2": "DISPLACEMENT-Q92"}
GEN_PROBES = ("V1", "V2", "V3", "V4", "V5", "V2B", "EDITG1", "EDITG2")
GENERIC_EDITS = ["hydroxylation", "O-methylation", "N-methylation", "C-methylation", "hydrogenation", "dehydrogenation"]
DECORATION_EDITS = ["hexosylation", "pentosylation", "deoxyhexosylation", "acetylation", "malonylation", "coumaroylation", "galloylation", "O-prenylation", "C-prenylation", "sulfation", "dehydration", "lactonisation"]
PROBE_SETTINGS = {"V2B": dict(mode="gen", gen_variant="V2", edits="v1.1"), "EDITG1": dict(mode="edit_group", gen_variant="V2", edit_group_members=GENERIC_EDITS),
                  "EDITG2": dict(mode="edit_group", gen_variant="V2", edit_group_members=DECORATION_EDITS), "DISP2": dict(mode="disp"), "ITAIL": dict(mode="itail", gen_variant="V2"), "IGATE": dict(mode="igate", gen_variant="V2", promote_gap=-10.0)}
PROBE_DETECTOR_Q = {"DISP": 0.85, "DISP2": 0.92, "IGATE": 0.92}

SETTINGS = dict(n_gen=400, n_pre=700, max_spectra=2, budget_s=9000, run_cap_s=int(6.4 * 3600), group=8, runner_workers=2, mol_budget_s=240, glacier_k=100, edits="v1.0",
                weights=dict(mirror=1.0, glacier=0.0, fz=4.0, np=0.0, edit=0.5))   # n_gen 400 (plan: ~1,000) from the T4 timing budget; group 8 / 2 runner workers cut the stage's peak memory by ~4 GB (round-1 V2-V5 submitted R's lists: the stage most likely ran out of memory); weights fixed on the dev sets (Part B): GLACIER lowered dev MRR@25 and the NP prior carried no signal

VARIANT_SETTINGS = {"V4": dict(ga_n0=300, ga_children=60, ga_generations=2, ga_parents=20)}   # V4: ~420 Mirror evaluations per molecule; the T4 stage test (24 molecules, 3 generations of ~75) took ~30 s per molecule, which would be ~3.3 h for 400

CELL16_ANCHORS = [
    ("    BASE, n_err = {}, 0\n",
     "    BASE, n_err = {}, 0\n"
     "    EXP023_AN, EXP023_AN_ERRORS, EXP023_LAST = {}, [], {}   # EXP023 observation (read-only capture of engine 1's analogue structures)\n"
     "    try:\n"
     "        _an_orig23 = E.analogs\n"
     "        def _an_rec23(*_a, **_k):\n"
     "            _r = _an_orig23(*_a, **_k)\n"
     "            EXP023_LAST.setdefault('r', _r)   # the first call of a molecule\n"
     "            return _r\n"
     "        E.analogs = _an_rec23\n"
     "    except Exception as _e23:\n"
     "        EXP023_AN_ERRORS.append(('init', repr(_e23)))\n"),
    ("                C, X, F, names, info = V.run(spectra, target)\n",
     "                EXP023_LAST.clear()\n"
     "                C, X, F, names, info = V.run(spectra, target)\n"
     "                try:\n"
     "                    EXP023_AN[str(mid)] = [[float(_a[1]), str(L.struct_smiles[_a[0]])] for _a in (EXP023_LAST.get('r') or [])[:12]]\n"
     "                except Exception as _e23:\n"
     "                    EXP023_AN_ERRORS.append((str(mid), repr(_e23)))\n"),
]
# dump notebook only: simulated absence (the dev molecule's truth and key twins are hidden from engine 1: library spectra, analogue channel, pool entry)
CELL16_SIM_INIT = (
    "    EXP023_SIM = json.load(open(os.environ['EXP023_SIM_PATH'])) if os.environ.get('EXP023_SIM_PATH') else {}   # mid -> official keys to hide (dev only)\n"
    "    _k2s23 = {}\n"
    "    for _i23, _k23 in enumerate(L.struct_key):\n"
    "        _k2s23.setdefault(str(_k23), []).append(_i23)\n"
    "    _pk2p23 = {}\n"
    "    for _i23, _k23 in enumerate(P.key):\n"
    "        _pk2p23.setdefault(str(_k23), []).append(_i23)\n"
    "    EXP023_SIM_LOG = {}\n"
    "    def EXP023_SIM_KW(_mid):\n"
    "        _keys = EXP023_SIM.get(str(_mid))\n"
    "        if not _keys:\n"
    "            return {}\n"
    "        _sids = sorted({s for k in _keys for s in _k2s23.get(k, [])})\n"
    "        _pids = sorted({p for k in _keys for p in _pk2p23.get(k, [])})\n"
    "        EXP023_SIM_LOG[str(_mid)] = {'hidden_structures': len(_sids), 'hidden_pool_entries': len(_pids)}\n"
    "        return dict(exclude=np.isin(L.sid, np.asarray(_sids, np.int64)) if _sids else None, exclude_sid=int(_sids[0]) if _sids else -1, drop_pid=int(_pids[0]) if _pids else -1)\n"
)
CELL16_ANCHOR_SIM_CALL = ("                C, X, F, names, info = V.run(spectra, target)\n",
                          "                C, X, F, names, info = V.run(spectra, target, **EXP023_SIM_KW(mid))\n")

PROBE_CELL = r'''if not EXP017_FAST_COMMIT:
    # EXP023 stage. R's final lists (cells 2-24) are complete and validated before this cell (submission_R.csv, a copy of submission.csv). In a probe kernel this cell runs the class-3
    # generation stage (fail open) and writes the variant's novel candidates (placeholder `C` where none) as submission.csv; R's lists are never touched. In the dump notebook it only
    # writes the state the stage reads (exp023_dump.pkl) and leaves submission.csv equal to R's.
    import gc as _gc23, subprocess as _sp23, pickle as _pk23, shutil as _sh23, resource as _res23
    _t23 = time.time()
    json.dump(EXP023_AN, open('exp023_analogues.json', 'w'))   # first thing: engine 1's analogue structures survive any later failure of this cell
    def _rss23():
        for _l in open('/proc/self/status'):
            if _l.startswith('VmRSS'):
                return int(_l.split()[1]) // 1024
    EXP023_SETTINGS = __SETTINGS__
    EXP023_SOURCES = __SOURCES__
    EXP023_SOURCES_SHA256 = __SOURCE_HASHES__
    EXP023_GEN_MANIFEST_SHA256 = '__GEN_MANIFEST_SHA__'
    EXP023_DETECTOR = __DETECTOR__
    import math
    _mode23 = EXP023_SETTINGS.get('mode') or {'V1': 'gen', 'V2': 'gen', 'V3': 'gen', 'V4': 'gen', 'V5': 'gen', 'DISP': 'disp', 'ITAIL': 'itail', 'IGATE': 'igate', 'DUMP': 'dump'}[EXP023_PROBE]
    EXP023_DUMMIES = ['C', 'CC', 'CCC', 'CCCC', 'CCCCC', 'CCCCCC', 'CCCCCCC', 'CCCCCCCC', 'CO', 'CCO', 'CCCO', 'CCCCO', 'CCCCCO', 'CC=O', 'CCC=O', 'CC(C)=O', 'CN', 'CCN', 'CCCN', 'CCCCN', 'CC(=O)O', 'CCC(=O)O', 'CCCC(=O)O', 'OCCO', 'C1CC1']   # distinct molecules under 157 Da: never an answer (hidden neutral masses start at 157 Da); they keep a masked row's slots
    for _n, _src in EXP023_SOURCES.items():
        if hashlib.sha256(_src.encode()).hexdigest() != EXP023_SOURCES_SHA256[_n]:
            raise RuntimeError(f'EXP023 source hash mismatch: {_n}')
    _ids23 = [str(m) for m in pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id]
    _r23 = pd.read_csv('submission_R.csv')
    if sha256('submission_R.csv') != sha256('submission.csv') or [str(m) for m in _r23.molecule_id] != _ids23:
        raise RuntimeError('EXP023: submission.csv is not the validated R output')
    _rows23 = {str(m): [x for x in str(s).split(';') if x] for m, s in zip(_r23.molecule_id, _r23.smiles)}
    def _prog23(msg):
        open('exp023_progress.log', 'a').write(f'{time.time() - T0:.0f}s {msg}\n')
    _prog23('cell 25 start')
    if _mode23 in ('gen', 'disp', 'edit_group'):
        # a probe never carries R's lists: if anything below fails or the run is cut short, the file left behind is all placeholders (score 0), not R's output (round 1: V2-V5 ended with R's lists in the file)
        pd.DataFrame({'molecule_id': _ids23, 'smiles': 'C'}).to_csv('submission.csv', index=False)
    if EXP023_AN_ERRORS:
        print('EXP023 analogue capture errors', EXP023_AN_ERRORS[:3], flush=True)
    _mem23 = {'rss_mb_at_start': _rss23()}
    if os.environ.get('EXP023_DEBUG_GLOBALS'):      # local debugging only (never set on Kaggle): what the notebook process still holds
        import sys as _sys23
        def _deep23(o, depth=0):
            try:
                if hasattr(o, 'nbytes') and not isinstance(o, (list, dict)):
                    return int(o.nbytes)
                if hasattr(o, 'memory_usage'):
                    return int(o.memory_usage(deep=True).sum())
                size = _sys23.getsizeof(o)
                if depth < 2 and isinstance(o, dict) and o:
                    ks = list(o)[:200]
                    return size + int(sum(_deep23(k, depth + 1) + _deep23(o[k], depth + 1) for k in ks) * len(o) / len(ks))
                if depth < 2 and isinstance(o, (list, tuple)) and o:
                    sm = o[:200]
                    return size + int(sum(_deep23(x, depth + 1) for x in sm) * len(o) / len(sm))
                return size
            except Exception:
                return 0
        _gl23 = sorted(((_deep23(v), k, type(v).__name__) for k, v in list(globals().items()) if not k.startswith('__')), reverse=True)[:40]
        json.dump([[sz // (1 << 20), k, t] for sz, k, t in _gl23], open('exp023_globals.json', 'w'))
    for _n in ('E', 'V', 'L', 'bank', 'RK', 'RK_B', 'tfp'):
        globals().pop(_n, None)
    _gc23.collect()
    try:
        torch.cuda.empty_cache()
    except Exception:
        pass
    _mem23['rss_mb_after_free'] = _rss23()
    _rec23 = {'experiment': 'EXP023', 'probe': EXP023_PROBE, 'mode': _mode23, 'variant_name': __VARIANT_NAMES__.get(EXP023_PROBE, 'dump only'), 'settings': EXP023_SETTINGS, 'sources_sha256': EXP023_SOURCES_SHA256,
              'r_output_sha256': sha256('submission_R.csv'), 'gen_manifest_sha256': EXP023_GEN_MANIFEST_SHA256, 'analogue_molecules': len(EXP023_AN), 'analogue_errors': len(EXP023_AN_ERRORS), 'sim_log': globals().get('EXP023_SIM_LOG')}
    _gdir23 = '/kaggle/working/gen'
    os.makedirs(_gdir23, exist_ok=True)
    for _n, _src in EXP023_SOURCES.items():
        open(os.path.join(_gdir23, _n), 'w').write(_src)
    _fwd23 = {}
    for _m in _ids23:      # forward-model fit (ICEBERG, GLACIER) of R's own final candidates: detector features
        try:
            _ice = (ICE_SCORES.get(_m, {}) if isinstance(ICE_SCORES, dict) else {}) or {}
            _gl = gl_of(_m) or {}
            _fwd23[_m] = {s: (_ice.get(s), _gl.get(s)) for s in _rows23[_m]}
        except Exception as _e:
            _fwd23[_m] = {}
    _dump23 = dict(BASE={m: (list(BASE[m][0][:60]), list(BASE[m][1][:60]), BASE[m][2]) for m in BASE}, PC=PC, ENG=ENG, FORM={}, R=_rows23, AN=EXP023_AN, FWD=_fwd23)
    _pk23.dump(_dump23, open(os.path.join(_gdir23, 'dump.pkl'), 'wb'))
    for _n in ('P', 'ICE_SCORES', 'GL_SCORES', 'te', '_te', 'mols', 'POOL_POP', 'gl_of'):      # what the stage and the rows no longer need (their content is in the dump): less memory next to the stage's workers
        globals().pop(_n, None)
    _gc23.collect()
    _mem23['rss_mb_after_dump_free'] = _rss23()
    _prog23('dump written, notebook memory freed (rss %d MB)' % _mem23['rss_mb_after_dump_free'])
    _lists23, _stage_fatal23 = {}, None
    _prog23('before stage')
    _gv23 = EXP023_SETTINGS.get('gen_variant', EXP023_PROBE)      # the generator variant an integration candidate (ITAIL / IGATE) uses
    if _mode23 not in ('dump', 'disp'):
        try:    # FAIL OPEN: any failure of the stage leaves every molecule at the placeholder
            _u23 = sorted(set(p.resolve() for p in _INPUT_ROOT.glob('**/exp020-universe-v1') if p.is_dir()))
            _v23 = sorted(set(p.resolve() for p in _INPUT_ROOT.glob('**/exp020-mirror-v2') if p.is_dir()))
            _g23 = sorted(set(p.resolve() for p in _INPUT_ROOT.glob('**/' + '__GEN_DATASET__') if p.is_dir()))
            if len(_u23) != 1 or len(_v23) != 1 or len(_g23) != 1:
                raise RuntimeError(f'EXP023 datasets not mounted exactly once: {_u23} {_v23} {_g23}')
            for _root, _expected in ((_g23[0], EXP023_GEN_MANIFEST_SHA256),):
                if sha256(_root / 'MANIFEST.json') != _expected:
                    raise RuntimeError(f'EXP023 manifest hash mismatch: {_root}')
                for _rel, _exp in json.loads((_root / 'MANIFEST.json').read_text())['files'].items():
                    _p = _root / _rel
                    if not _p.is_file() or _p.stat().st_size != _exp['bytes']:
                        raise RuntimeError(f'EXP023 asset size mismatch: {_p}')
                    if _p.stat().st_size < (1 << 28) and sha256(_p) != _exp['sha256']:
                        raise RuntimeError(f'EXP023 asset hash mismatch: {_p}')
            _elapsed23 = time.time() - T0
            _budget23 = int(min(EXP023_SETTINGS['budget_s'], EXP023_SETTINGS['run_cap_s'] - _elapsed23 - 600))      # the whole notebook must end inside the run cap (6.4 h = the longest hidden run known to complete), whatever R's own run time was
            _rec23.update(notebook_elapsed_before_stage_s=round(_elapsed23), stage_budget_s=_budget23)
            if _budget23 < 900:
                raise RuntimeError(f'EXP023: only {_budget23} s of stage budget left after R ({_elapsed23:.0f} s elapsed): placeholders')
            _cfg23 = dict(EXP023_SETTINGS)
            _cfg23['budget_s'] = _budget23
            _cfg23.update(variant=_gv23, test=os.path.join(COMP, 'test.parquet'), dump=os.path.join(_gdir23, 'dump.pkl'), universe=str(_u23[0]), keys_sorted=str(_g23[0] / 'keys_sorted.npy'),
                          np_model=str(_g23[0] / 'np_model'), edit_prior=str(_g23[0] / 'edit_prior.json'), formula_model=str(_g23[0] / 'formula_model.json'), fp_bits=os.path.join(POOL_DIR, 'fp_bits.npy'),
                          v3code=V3CODE, v3models=V3MOD, probe_core='/kaggle/working/probe_core2.py', runner_pkg=str(_v23[0]), site='/kaggle/working/ice_site',
                          wheels=os.path.join(os.path.dirname(find('casmi26-iceberg/**/ice_runner.py')), 'wheels'), glacier_ckpt=find('casmi26-glacier/**/glacier.pt'), out=_gdir23,
                          workers=max(1, (len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else (os.cpu_count() or 4)) - 1), device='cuda', order='lib_max', max_molecules=0, record_pool=False)
            json.dump(_cfg23, open(os.path.join(_gdir23, 'cfg.json'), 'w'))
            _gc23.collect(); torch.cuda.empty_cache()
            _run23 = _sp23.run([sys.executable, os.path.join(_gdir23, 'gen_stage.py'), os.path.join(_gdir23, 'cfg.json')], stdout=_sp23.PIPE, stderr=_sp23.STDOUT, text=True, timeout=_budget23 + 900)
            print(_run23.stdout[-3000:])
            _lists23 = json.load(open(os.path.join(_gdir23, 'gen_lists.json'))) if os.path.exists(os.path.join(_gdir23, 'gen_lists.json')) else {}
            _rec23['stage_receipt'] = json.load(open(os.path.join(_gdir23, 'gen_receipt.json')))
        except BaseException as _e23:
            if isinstance(_e23, KeyboardInterrupt):
                raise
            _stage_fatal23 = repr(_e23)[:500]
            _rec23['stage_fatal'] = _stage_fatal23
            print('EXP023 stage failed open ->', _stage_fatal23, flush=True)
    _prog23('after stage')
    # rows. V1-V5: the variant's top-25 novel candidates, never one of R's final 25 (checked again with the notebook's own identity), else the placeholder. DISP: R's list on detector-selected molecules only.
    # ITAIL / IGATE: R's lists with generated candidates in the tail (and, on detector-selected molecules, slots 2-5).
    _ns23 = {}
    for _n, _src in EXP023_SOURCES.items():
        if _n in ('integrate.py', 'detector_features.py'):
            exec(compile(_src, _n, 'exec'), _ns23.setdefault(_n, {}))
    _I23, _DF23 = _ns23['integrate.py'], _ns23['detector_features.py']
    _keyof23 = lambda s: (metric_identity(s) or (None,))[0]
    _out23, _stats23 = [], {'real_rows': 0, 'placeholder_rows': 0, 'candidates': 0, 'dropped_r_key': 0, 'dropped_dup': 0, 'dropped_bad': 0}
    _det23 = {}
    if _mode23 in ('disp', 'igate'):
        _D = EXP023_DETECTOR
        for _m in _ids23:
            try:
                _f = _DF23['features'](_m, _dump23, _keyof23, _lists23.get(_m))
                _z = [(_f[k] - mu) / sd for k, mu, sd in zip(_D['features'], _D['mean'], _D['scale'])]
                _det23[_m] = 1.0 / (1.0 + math.exp(-(sum(c * x for c, x in zip(_D['coef'], _z)) + _D['intercept'])))
            except Exception as _e:
                _det23[_m] = 0.0
        _stats23['detector_selected'] = sum(1 for v in _det23.values() if v >= _D['threshold'])
    for _m in _ids23:
        _gen = list((_lists23.get(_m) or {}).get('smiles', []))
        if _mode23 in ('gen', 'dump'):
            _rk = {(metric_identity(s) or (None,))[0] for s in _rows23[_m]}
            _keep, _seen = [], set()
            for _s in _gen:
                if len(_keep) >= 25:
                    break
                _mi = metric_identity(_s)
                if _mi is None:
                    _stats23['dropped_bad'] += 1
                elif _mi[0] in _rk:
                    _stats23['dropped_r_key'] += 1
                elif _mi[0] in _seen:
                    _stats23['dropped_dup'] += 1
                else:
                    _seen.add(_mi[0]); _keep.append(_s)
            _stats23['candidates'] += len(_keep)
            _stats23['real_rows' if _keep else 'placeholder_rows'] += 1
            _out23.append((_m, ';'.join(_keep) if _keep else 'C'))
        elif _mode23 == 'edit_group':      # the generator's own top-25 (V2), candidates of the other edit group replaced by dummies that keep every slot: attributes the probe's credit to an edit group
            _grp = set(EXP023_SETTINGS['edit_group_members'])
            _e = _lists23.get(_m) or {}
            _rk = {(metric_identity(s) or (None,))[0] for s in _rows23[_m]}
            _keep, _seen = [], set()
            for _s, _ed in zip(_e.get('smiles', []), _e.get('edit', [])):
                if len(_keep) >= 25:
                    break
                _mi = metric_identity(_s)
                if _mi is None or _mi[0] in _rk or _mi[0] in _seen:
                    continue
                _seen.add(_mi[0]); _keep.append(_s if _ed in _grp else None)
            _dm = iter(EXP023_DUMMIES)
            _nreal = sum(1 for x in _keep if x)
            _stats23['candidates'] += _nreal
            _stats23['real_rows' if _nreal else 'placeholder_rows'] += 1
            _out23.append((_m, ';'.join(x if x else next(_dm) for x in _keep) if _nreal else 'C'))
        elif _mode23 == 'disp':
            _row = _I23['displacement_rows'](_rows23[_m], _det23.get(_m, 0.0) >= EXP023_DETECTOR['threshold'])
            _stats23['real_rows' if _row != ['C'] else 'placeholder_rows'] += 1
            _out23.append((_m, ';'.join(_row)))
        else:      # ITAIL / IGATE
            _sel = _mode23 == 'igate' and _det23.get(_m, 0.0) >= EXP023_DETECTOR['threshold']
            _e = _lists23.get(_m) or {}
            _prom = bool(_sel and EXP023_SETTINGS.get('promote_gap') is not None and (_e.get('gen_mirror_top') and _e.get('r_mirror') and _e['gen_mirror_top'][0] is not None and _e['r_mirror'][0] is not None
                                                                                   and _e['gen_mirror_top'][0] - _e['r_mirror'][0] >= EXP023_SETTINGS['promote_gap']))
            _row = _I23['merge_gate'](_rows23[_m], _gen, _keyof23, _sel, _prom)
            _stats23['real_rows'] += 1
            _stats23['candidates'] += len([s for s in _row if s not in set(_rows23[_m])])
            _stats23['gate_selected'] = _stats23.get('gate_selected', 0) + int(_sel)
            _stats23['promoted_to_slot_1'] = _stats23.get('promoted_to_slot_1', 0) + int(_prom)
            _out23.append((_m, ';'.join(_row)))
    _probe23 = pd.DataFrame(_out23, columns=['molecule_id', 'smiles'])
    _prog23('rows built')
    if _mode23 != 'dump':
        _probe23.to_csv(f'probe_{EXP023_PROBE}.csv', index=False)
        _sh23.copyfile(f'probe_{EXP023_PROBE}.csv', 'submission.csv')
    _chk23 = pd.read_csv('submission.csv')
    if list(_chk23.columns) != ['molecule_id', 'smiles'] or [str(m) for m in _chk23.molecule_id] != _ids23 or not all(1 <= len([x for x in str(s).split(';') if x]) <= 25 for s in _chk23.smiles):
        raise RuntimeError('EXP023: submission.csv failed validation')
    if _mode23 == 'dump' and sha256('submission.csv') != sha256('submission_R.csv'):
        raise RuntimeError('EXP023: the dump notebook changed R output')
    _mem23['rss_mb_at_end'] = _rss23(); _mem23['peak_self_mb'] = round(_res23.getrusage(_res23.RUSAGE_SELF).ru_maxrss / 1024)
    _rec23.update(status='ok', path='full', probe_stats=_stats23, submission_sha256=sha256('submission.csv'), memory_mb=_mem23, seconds=round(time.time() - _t23, 1), epoch_start=_t23, epoch_end=time.time(),
                  asset_manifest_sha256=EXP017_ASSET_MANIFEST_SHA256)
    json.dump(_rec23, open('exp023_probe_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
    print('EXP023 receipt', json.dumps(_rec23, indent=2, sort_keys=True, default=str)[:5000])
'''


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"{what}: expected one match, found {text.count(old)}: {old[:60]!r}")
    return text.replace(old, new)


def write_probe_assets(out: Path, fixtures: Path | None, variants: list) -> tuple[Path, str]:
    """The private probe-asset dataset: probe_V*.csv (the fast-commit fixtures) and FIXTURE_MANIFEST.json."""
    folder = out / PROBE_DATASET
    folder.mkdir(parents=True, exist_ok=True)
    for v in variants + ["DUMP"]:
        source = (fixtures / f"probe_{v}.csv") if (fixtures and v != "DUMP") else R_FIXTURE
        shutil.copyfile(source, folder / f"probe_{v}.csv")
    files = {p.name: {"bytes": p.stat().st_size, "sha256": digest(p)} for p in sorted(folder.iterdir()) if p.name not in ("FIXTURE_MANIFEST.json", "dataset-metadata.json")}
    manifest = {"schema": "exp017-fixture-v1", "experiment": "EXP023", "kind": "final" if fixtures else "bootstrap-placeholder",
                "source_run": str(fixtures) if fixtures else f"placeholder: R's visible output copied to every probe ({R_FIXTURE})", "files": files}
    (folder / "FIXTURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    (folder / "dataset-metadata.json").write_text(json.dumps({
        "title": "EXP023 probe assets", "id": f"menoobedrosian/{PROBE_DATASET}", "subtitle": "Private EXP023 probe fast-commit fixtures (visible only)", "licenses": [{"name": "other"}],
        "description": "Private EXP023 assets: each probe's own output on the visible fixture, used only for the quota-saving fast commit. Not predictions for hidden data."}, indent=2) + "\n")
    return folder, digest(folder / "FIXTURE_MANIFEST.json")


DETECTORS: dict = {}   # quantile -> detector (manifests/detector.json) for the DISP / IGATE kernels, filled by main()


def build_notebook(probe: str, manifest_sha: str, gen_manifest_sha: str, settings: dict, header_note: str, sim: bool) -> dict:
    nb = json.loads(R_NB.read_text())
    if len(nb["cells"]) != 25:
        raise RuntimeError("unexpected R notebook cell count")
    cells = nb["cells"]

    def edit(index: int, pairs: list, regexes: list = ()) -> None:
        text = "".join(cells[index]["source"])
        for old, new in pairs:
            text = once(text, old, new, f"cell {index}")
        for pattern, new in regexes:
            text, n = re.subn(pattern, new, text)
            if n != 1:
                raise RuntimeError(f"cell {index}: regex {pattern!r} matched {n} times")
        ast.parse(text)
        cells[index]["source"] = text

    edit(5, [('EXP017_ARM = "R"\n', f'EXP023_PROBE = "{probe}"   # the only line that differs between the probe kernels\nEXP017_ARM = "R-" + EXP023_PROBE\n'),
             ("'**/exp019-fixture-r'", f"'**/{PROBE_DATASET}'"),
             ("EXP017_ASSET_ROOT / 'fixture_R.csv'", "EXP017_ASSET_ROOT / f'probe_{EXP023_PROBE}.csv'")],
         [(r'EXP017_ASSET_MANIFEST_SHA256 = "[0-9a-f]{64}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{manifest_sha}"')])
    anchors = list(CELL16_ANCHORS)
    if sim:
        anchors[0] = (anchors[0][0], anchors[0][1] + CELL16_SIM_INIT)
        anchors[1] = (anchors[1][0], anchors[1][1].replace("V.run(spectra, target)", "V.run(spectra, target, **EXP023_SIM_KW(mid))"))
    edit(16, anchors)
    sources = {name: (STAGE / name).read_text() for name in SOURCES}
    for name, src in sources.items():
        ast.parse(src)
    cell = (PROBE_CELL.replace("__SETTINGS__", repr(settings)).replace("__SOURCES__", repr(sources)).replace("__SOURCE_HASHES__", repr({n: hashlib.sha256(s.encode()).hexdigest() for n, s in sources.items()}))
            .replace("__GEN_MANIFEST_SHA__", gen_manifest_sha).replace("__DETECTOR__", repr(DETECTORS.get(PROBE_DETECTOR_Q.get(probe), {}))).replace("__VARIANT_NAMES__", repr(VARIANT_NAMES)).replace("__GEN_DATASET__", GEN_DATASET))
    ast.parse(cell)
    cells.append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": cell})
    head = "".join(cells[0]["source"]) if cells[0]["cell_type"] == "markdown" else ""
    label = f"{'generation probe' if probe in GEN_PROBES else 'integration kernel'} {probe} ({VARIANT_NAMES[probe]})" if probe in VARIANT_NAMES else "dump notebook (DUMP: submission.csv stays R's)"
    cells[0]["source"] = f"# EXP023 {label}: R (exp019-r) + class-3 generation stage on novel candidates only. {header_note}\n\n---\n\n" + head
    return nb


def package(mode: str, out: Path, fixtures: Path | None, variants: list, settings: dict, gen_manifest_sha: str) -> dict:
    record = json.loads((R_DIR / "package_record.json").read_text())
    if digest(R_NB) != record["notebook_sha256"]:
        raise RuntimeError("R notebook changed since EXP019")
    assets, manifest_sha = write_probe_assets(out / "assets", fixtures, variants)
    meta = json.loads((R_DIR / "kaggle/kernel-metadata.json").read_text())
    sources = [s for s in meta["dataset_sources"] if s != "menoobedrosian/exp019-fixture-r"] + [f"menoobedrosian/{PROBE_DATASET}", f"menoobedrosian/{GEN_DATASET}", "menoobedrosian/exp020-universe-v1",
                                                                                                "menoobedrosian/exp020-mirror-v2"]
    built = {}
    for probe in (["DUMP"] if mode == "dump" else variants):
        nb = build_notebook(probe, manifest_sha, gen_manifest_sha, {**settings, **VARIANT_SETTINGS.get(probe, {}), **PROBE_SETTINGS.get(probe, {})}, "Bootstrap (placeholder fixtures)." if mode == "dump" else "Hidden-set generation probe (EXP023).", sim=(mode == "dump"))
        folder = out / "kaggle" / probe.lower()
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"exp023_{probe.lower()}.ipynb"
        path.write_text(json.dumps(nb, indent=1) + "\n")
        title = f"EXP023 {probe} {VARIANT_NAMES.get(probe, 'DUMP')}"
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        kernel = dict(meta, id=f"menoobedrosian/{slug}", title=title, code_file=path.name, dataset_sources=sources)
        (folder / "kernel-metadata.json").write_text(json.dumps(kernel, indent=2) + "\n")
        built[probe] = {"notebook": str(path), "notebook_sha256": digest(path), "kernel": kernel["id"], "title": title, "metadata_sha256": digest(folder / "kernel-metadata.json")}
    base = json.loads(R_NB.read_text())
    first = json.loads(Path(next(iter(built.values()))["notebook"]).read_text())
    changed = [i for i, (x, y) in enumerate(zip(base["cells"], first["cells"])) if "".join(x["source"]) != "".join(y["source"])]
    if changed != [0, 5, 16] or len(first["cells"]) != 26:
        raise RuntimeError(f"unexpected changed cells vs R: {changed}")
    c16 = "".join(first["cells"][16]["source"])
    for old, new in CELL16_ANCHORS:
        c16 = c16.replace(new, old)
    if mode != "dump" and c16 != "".join(base["cells"][16]["source"]):
        raise RuntimeError("cell 16 differs from R beyond the EXP023 capture")
    normal = set()
    for probe, row in built.items():
        text = Path(row["notebook"]).read_text()
        text = text.replace(f'EXP023_PROBE = \\"{probe}\\"', 'EXP023_PROBE = \\"__PROBE__\\"')
        text = re.sub(r"# EXP023 .*?: R \(exp019-r\)", "# EXP023 __HEADER__: R (exp019-r)", text)
        text = re.sub(r"EXP023_DETECTOR = \{[^{}]*\}\\n", "EXP023_DETECTOR = __DETECTOR__\\n", text)
        text = re.sub(r"EXP023_SETTINGS = \{.*?\}\\n", "EXP023_SETTINGS = __SETTINGS__\\n", text)      # per-variant settings (V4's GA budget) are the only other difference
        normal.add(hashlib.sha256(text.encode()).hexdigest())
    if len(normal) != 1:
        raise RuntimeError("probe notebooks differ beyond the probe constant and header")
    result = {"mode": mode, "r_notebook_sha256": record["notebook_sha256"], "changed_cells_vs_r": changed, "appended_cells": 1, "assets": str(assets), "assets_manifest_sha256": manifest_sha,
              "source_sha256": {n: digest(STAGE / n) for n in SOURCES}, "normalised_notebook_sha256": next(iter(normal)), "builds": built, "dataset_sources": sources, "settings": settings,
              "gen_manifest_sha256": gen_manifest_sha}
    (out / "package_record.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("dump", "final"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, default=None, help="directory with the visible run's probe_V*.csv (final only)")
    parser.add_argument("--variants", default="V1,V2,V3,V4,V5")
    parser.add_argument("--gen-manifest-sha", default="0" * 64, help="sha256 of the exp023-gen-assets MANIFEST.json (final)")
    parser.add_argument("--set", action="append", default=[], help="key=python-literal overrides of SETTINGS")
    parser.add_argument("--gen-variant", default=None, help="ITAIL / IGATE: the generator variant (V1-V5) whose stage feeds the integration")
    args = parser.parse_args()
    if (args.mode == "final") != (args.fixtures is not None):
        raise SystemExit("final needs --fixtures; dump must not have it")
    settings = json.loads(json.dumps(SETTINGS))
    for kv in args.set:
        k, v = kv.split("=", 1)
        settings[k] = ast.literal_eval(v)
    det = json.loads((REPO / "experiments/exp023/manifests/detector.json").read_text())
    for q in sorted(set(PROBE_DETECTOR_Q.values())):
        row = min(det["operating_points"], key=lambda r: abs(r["quantile"] - q))
        DETECTORS[q] = dict(features=det["features"], threshold=row["final_threshold"], quantile=row["quantile"], **det["final_model"])
    if args.gen_variant:
        settings["gen_variant"] = args.gen_variant
    print(json.dumps(package(args.mode, args.out, args.fixtures, args.variants.split(","), settings, args.gen_manifest_sha), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
