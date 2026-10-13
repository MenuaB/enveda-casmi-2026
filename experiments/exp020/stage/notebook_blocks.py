"""EXP020 notebook source blocks for the Mirror-first candidates (embedded verbatim by scripts/package_mf.py; the pure-python parts are unit-tested by tests/test_notebook_blocks.py).

The notebook (R = G1 minus the library gate) is patched in three places, all FAIL-OPEN (any failure leaves R's lists untouched, never crashes the run):
  cell 18, start      M1: write the dump (BASE / PC / ENG), run stage/mf_stage.py as a subprocess under a wall budget, read mf_lists.json -> MF_LISTS, MF_THIRD (third-engine lists)
  cell 18, ICE block  the Mirror-first candidates join the forward-model superset (same rule as engine 2's candidates: same-formula groups of >= 2)
  cell 22, fusion     the Mirror-first list is a third reciprocal-rank engine (weight MF_W3) in the metric-identity fusion
The settings below are the ones frozen on half T (manifests/frozen_T.json, frozen_C_integration.json).
"""

SETTINGS = dict(MF_W3=1.5, MF_K=25, MF_LIB_TAU=0.7, nmax=500, a0=1.0, a=0.5, b=4.0, agg="mean", two_step_x=4000, max_spectra=4, budget_s=9000, group=8, forward=True, model='mirror')

M1_BLOCK = '''
    # ---- EXP020 M1: Mirror-first candidates (fail-open; settings frozen on half T) ---------------------------------------------------------------------
    MF_LISTS, MF_THIRD = {}, {}
    MF_RECEIPT = dict(enabled=False)
    MF_W3, MF_K, MF_LIB_TAU = SETTINGS_MF_W3, SETTINGS_MF_K, SETTINGS_MF_LIB_TAU
    try:
        import gc, hashlib, subprocess, pickle as _mfpk
        _mf_t0 = time.time()
        _mf_u = sorted(set(p.resolve() for p in _INPUT_ROOT.glob('**/exp020-universe-v1') if p.is_dir()))
        _mf_v = sorted(set(p.resolve() for p in _INPUT_ROOT.glob('**/exp020-mirror-v2') if p.is_dir()))
        if len(_mf_u) != 1 or len(_mf_v) != 1:
            raise RuntimeError(f'EXP020 datasets not mounted exactly once: {_mf_u} {_mf_v}')
        MF_UNIVERSE, MF_RUNNER = _mf_u[0], _mf_v[0]
        for _root, _expected in ((MF_UNIVERSE, MF_UNIVERSE_MANIFEST_SHA256), (MF_RUNNER, MF_RUNNER_MANIFEST_SHA256)):
            if sha256(_root / 'MANIFEST.json') != _expected:
                raise RuntimeError(f'EXP020 manifest hash mismatch: {_root}')
            for _rel, _exp in json.loads((_root / 'MANIFEST.json').read_text())['files'].items():
                if _rel == 'dataset-metadata.json':
                    continue
                _p = _root / _rel
                if not _p.is_file() or _p.stat().st_size != _exp['bytes']:
                    raise RuntimeError(f'EXP020 asset size mismatch: {_p}')
                if _p.stat().st_size < (1 << 28) and sha256(_p) != _exp['sha256']:     # large arrays: size check only (hashing them every run costs minutes)
                    raise RuntimeError(f'EXP020 asset hash mismatch: {_p}')
        if hashlib.sha256(MF_STAGE_SRC.encode()).hexdigest() != MF_STAGE_SHA256:
            raise RuntimeError('EXP020 stage source hash mismatch')
        os.makedirs('/kaggle/working/mf', exist_ok=True)
        open('/kaggle/working/mf/mf_stage.py', 'w').write(MF_STAGE_SRC)
        open('/kaggle/working/mf/formula_model.json', 'w').write(MF_FORMULA_MODEL)
        _mfpk.dump(dict(BASE={m: (list(BASE[m][0][:60]), list(BASE[m][1][:60]), BASE[m][2]) for m in BASE}, PC=PC, ENG=ENG, FORM={}), open('/kaggle/working/mf/dump.pkl', 'wb'))
        _mf_cfg = dict(test=os.path.join(COMP, 'test.parquet'), dump='/kaggle/working/mf/dump.pkl', universe=str(MF_UNIVERSE), fp_bits=os.path.join(POOL_DIR, 'fp_bits.npy'), v3code=V3CODE,
                       v3models=V3MOD, probe_core='/kaggle/working/probe_core2.py', runner_pkg=str(MF_RUNNER), site='/kaggle/working/ice_site',
                       wheels=os.path.join(os.path.dirname(find('casmi26-iceberg/**/ice_runner.py')), 'wheels'), formula_model='/kaggle/working/mf/formula_model.json', out='/kaggle/working/mf',
                       budget_s=SETTINGS_BUDGET_S, nmax=SETTINGS_NMAX, a0=SETTINGS_A0, a=SETTINGS_A, b=SETTINGS_B, agg=SETTINGS_AGG, two_step_x=SETTINGS_TWO_STEP_X, max_spectra=SETTINGS_MAX_SPECTRA, forward=SETTINGS_FORWARD,
                       workers=max(1, (len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else (os.cpu_count() or 4)) - 1), order='lib_max', max_molecules=0, device='cuda', group=SETTINGS_GROUP, lib_gate=MF_LIB_TAU)
        if SETTINGS_MODEL == 'glacier':      # variant: frozen MassSpecGym GLACIER as the retrieval forward model ([M+H]+ / [M+Na]+ spectra only), same runner and semantics
            _mf_cfg.update(runner_ckpt=find('casmi26-glacier/**/glacier.pt'), runner_adducts=['[M+H]+', '[M+Na]+'])
        json.dump(_mf_cfg, open('/kaggle/working/mf/cfg.json', 'w'))
        gc.collect(); torch.cuda.empty_cache()
        _mf_run = subprocess.run([sys.executable, '/kaggle/working/mf/mf_stage.py', '/kaggle/working/mf/cfg.json'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                 timeout=SETTINGS_BUDGET_S + 900)
        print(_mf_run.stdout[-3000:])
        MF_RECEIPT = json.load(open('/kaggle/working/mf/mf_receipt.json'))
        MF_LISTS = json.load(open('/kaggle/working/mf/mf_lists.json')) if os.path.exists('/kaggle/working/mf/mf_lists.json') else {}
        MF_THIRD = {str(m): list(v['all']['smiles'][:MF_K]) for m, v in MF_LISTS.items() if m in BASE and BASE[m][2] < MF_LIB_TAU and v.get('all', {}).get('smiles')}
        MF_RECEIPT.update(enabled=True, third_engine_molecules=len(MF_THIRD), seconds=round(time.time() - _mf_t0, 1), w3=MF_W3, k=MF_K, lib_tau=MF_LIB_TAU)
        print('EXP020 M1 done', {k: MF_RECEIPT.get(k) for k in ('molecules', 'prepared', 'scored', 'failed_open', 'not_reached', 'seconds', 'third_engine_molecules')}, flush=True)
    except BaseException as _mf_error:      # fail open: R's lists stay (BaseException so that even a SystemExit in a helper cannot end the run)
        if isinstance(_mf_error, KeyboardInterrupt):
            raise
        print('EXP020 M1 failed open ->', repr(_mf_error)[:500], flush=True)
        MF_LISTS, MF_THIRD = {}, {}
        MF_RECEIPT = dict(enabled=False, error=repr(_mf_error)[:500])
'''

# inserted after the ICE_PC block of cell 18 (before `cands = {m: c for m, c in cands.items() if c}`): the Mirror-first candidates join the forward-model superset
ICE_CANDS_BLOCK = '''
        if MF_THIRD:                         # EXP020: Mirror-first third-engine candidates are scored like engine 2's (same-formula groups of >= 2 over the union)
            from rdkit.Chem.rdMolDescriptors import CalcMolFormula as _CMF3
            from rdkit import Chem as _Ch3
            def _f3(s):
                try:
                    return _CMF3(_Ch3.MolFromSmiles(s))
                except Exception:
                    return s
            _n_mf = 0
            for m in mids:
                _mf = MF_THIRD.get(str(m))
                if not _mf:
                    continue
                _pool = list(dict.fromkeys(list(BASE[m][0][:TOPN]) + list((ENG.get(str(m)) or {}).get('smiles', [])[:40]) + list((PC.get(m) or {}).get('pc', [])[:25]) + list(_mf)))
                _extra = [s for s in ice_fuse.ice_candidates(_pool, [_f3(x) for x in _pool], len(_pool)) if s in set(_mf) or s in set(cands.get(m, []))]
                _before = len(cands.get(m, []))
                cands[m] = list(dict.fromkeys(list(cands.get(m, [])) + _extra + [s for s in _mf if s in set(_extra)]))
                _n_mf += len(cands[m]) - _before
            print('EXP020: Mirror-first candidates added to the forward-model input:', _n_mf, flush=True)
'''

FUSION_OLD_FN = "    def metric_fusion(first, second, identity, alpha=0.6, offset=3.0, limit=40):\n        scores, representatives = {}, {}\n        collapsed = 0\n        for candidates, weight in ((first, 1.0), (second, alpha)):\n            seen = set()\n"
FUSION_NEW_FN = ("    def metric_fusion(first, second, identity, alpha=0.6, offset=3.0, limit=40, third=(), w3=0.0):      # EXP020: optional third engine (the Mirror-first list)\n"
                 "        scores, representatives = {}, {}\n        collapsed = 0\n        for candidates, weight in ((first, 1.0), (second, alpha), (third, w3)):\n"
                 "            if not candidates or not weight:\n                continue\n            seen = set()\n")
FUSION_OLD_CALL = ("            e = ENG.get(str(mid))\n            if e and e['smiles']:\n                if G['metric_fusion']:\n"
                   "                    fsm, fsc, _collapsed = metric_fusion(vs, e['smiles'], metric_identity, alpha=ALPHA, offset=KRR, limit=G['window'])\n")
FUSION_NEW_CALL = ("            e = ENG.get(str(mid))\n            _mf3 = MF_THIRD.get(str(mid), [])          # EXP020: Mirror-first third engine (empty -> exactly R)\n"
                   "            if (e and e['smiles']) or _mf3:\n                if not (e and e['smiles']):\n                    e = dict(smiles=[], keys=[])\n                if G['metric_fusion']:\n"
                   "                    fsm, fsc, _collapsed = metric_fusion(vs, e['smiles'], metric_identity, alpha=ALPHA, offset=KRR, limit=G['window'], third=_mf3, w3=MF_W3)\n")

RECEIPT_OLD = "    _receipt['exp019'] = {'arm': 'R', 'g_settings': globals().get('G'), 'lib_tau': LIB_TAU}\n"
RECEIPT_NEW = ("    _receipt['exp019'] = {'arm': 'R', 'g_settings': globals().get('G'), 'lib_tau': LIB_TAU}\n"
               "    _receipt['exp020'] = {'arm': ARM_NAME, 'settings': {'w3': MF_W3, 'k': MF_K, 'lib_tau': MF_LIB_TAU}, 'stage': {k: v for k, v in MF_RECEIPT.items() if k not in ('errors',)},\n"
               "                          'errors_sample': dict(list((MF_RECEIPT.get('errors') or {}).items())[:20]), 'third_engine_molecules': len(MF_THIRD)}\n")
