"""EXP019 U2 as notebook source blocks (embedded verbatim by package_u2.py; unit-tested by tests/test_u2_blocks.py against the replay).

The notebook runs U2 in two places, both FAIL-OPEN (any failure leaves R's list untouched, never crashes the run):
  * cell 18 (after the Mirror stage): `STAGE1` scores, per SPECTRUM, the frozen GLACIER (positive [M+H]+/[M+Na]+) and the Mirror (8 trained adducts) on
    base top-25 + the PubChem channel's 25 + its deep tail (ranks 26-200), for molecules with lib_max < 0.9, and routes them per spectrum (GLACIER where it
    scores, else the Mirror) -> `U2_FWD`.
  * cell 20 (the gated merge): `HOOK` is applied to every molecule's stage-2 list before it is written.
The rule is the one frozen on half T for the base R (manifests/u2_rules.json): gate .9, no confidence cap, tau .25, delta -.05, k 3, insert after rank 1.
HELPERS and HOOK are pure Python (no torch / rdkit); they are executed by the unit test with stand-ins for `ice_fuse` and `chem`.
"""

RULE = {"gate": 0.9, "c_max": None, "tau": 0.25, "delta": -0.05, "k": 3, "place": "after1"}

HELPERS = '''
# ---- EXP019 U2 helpers (pure python) ---------------------------------------------------------------------------------------------------
def _u2_spectrum_items(_te, _cands, _adducts, _positive_only):
    """One runner item per (molecule, spectrum): mid '<molecule_id>|<spectrum_id>', that spectrum alone, the molecule's whole candidate list."""
    _items = []
    for _r in _te.itertuples(index=False):
        _mid = str(_r.molecule_id)
        if _mid not in _cands:
            continue
        _ad = ice_fuse._str(getattr(_r, 'adduct', None))
        _mode = ice_fuse._str(getattr(_r, 'ionization_mode', None))
        if _ad not in _adducts or (_positive_only and _mode != 'positive'):
            continue
        _sp = dict(mz=ice_fuse._flist(_r.ms2_mzs) or [], it=ice_fuse._flist(_r.ms2_normalized_intensities) or [], prec=float(_r.precursor_mz), adduct=_ad,
                   mode=_mode, instrument=ice_fuse._str(getattr(_r, 'instrument_type', None)), ce_ev=ice_fuse._flist(getattr(_r, 'collision_energy_ev', None)),
                   ce_orig=ice_fuse._str(getattr(_r, 'collision_energy_orig', None)), ce_units=ice_fuse._str(getattr(_r, 'collision_energy_orig_units', None)))
        _items.append(dict(mid=f'{_mid}|{_r.spectrum_id}', spectra=[_sp], cands=list(_cands[_mid])))
    return _items


def _u2_routed(_gl_ps, _mir_ps, _te):
    """Per (spectrum, candidate): the frozen GLACIER score where it has one, else the Mirror's; molecule score = mean over its spectra (None-skipping)."""
    _by = {}
    for _r in _te.itertuples(index=False):
        _by.setdefault(str(_r.molecule_id), []).append(f'{_r.molecule_id}|{_r.spectrum_id}')
    _out = {}
    for _mid, _all in _by.items():
        _pids = [_p for _p in _all if _p in _gl_ps or _p in _mir_ps]
        if not _pids:
            continue
        _acc, _cnt, _universe = {}, {}, {}
        for _pid in _pids:
            _rows = [_d.get(_pid) for _d in (_gl_ps, _mir_ps)]
            for _row in _rows:
                if _row:
                    _universe.update(dict.fromkeys(_row))
            for _smi in {_s for _row in _rows if _row for _s in _row}:
                for _row in _rows:
                    _v = _row.get(_smi) if _row else None
                    if _v is not None:
                        _acc[_smi] = _acc.get(_smi, 0.0) + float(_v)
                        _cnt[_smi] = _cnt.get(_smi, 0) + 1
                        break
        _out[_mid] = {_smi: (_acc[_smi] / _cnt[_smi] if _cnt.get(_smi) else None) for _smi in _universe}
    return _out
'''

HOOK = '''
# ---- EXP019 U2 hook (pure python; rule frozen on half T, manifests/u2_rules.json): the gated, deeper PubChem channel ---------------------------------------
U2_RULE = RULE_PLACEHOLDER
U2_STATS = dict(molecules=0, gated=0, no_scores=0, inserted_molecules=0, inserted=0)


def _u2_apply(mid, final_list):
    """Insert at most k PubChem-channel candidates from ranks 26-200 that the forward model rates above the pool and the channel's own top-25."""
    r = U2_RULE
    U2_STATS['molecules'] += 1
    mid = str(mid)
    if not U2_FWD or mid not in BASE:
        return final_list
    lib_max = BASE[mid][2] if mid in BASE else None
    if lib_max is None or lib_max >= r['gate']:
        return final_list
    U2_STATS['gated'] += 1
    sc = U2_FWD.get(mid) or {}
    d = PC_DEEP.get(mid) or {}
    deep = d.get('pc') or []
    if not sc or not deep:
        U2_STATS['no_scores'] += 1
        return final_list
    pool = set(BASE[mid][0][:25])
    pc25 = set((PC.get(mid) or {}).get('pc', [])[:25])
    in_list = set(final_list)
    pool_scores = [sc[x] for x in pool if sc.get(x) is not None]
    pc_scores = [sc[x] for x in pc25 if sc.get(x) is not None]
    pool_best = max(pool_scores) if pool_scores else None
    if r['c_max'] is not None and pool_best is not None and pool_best >= r['c_max']:
        return final_list
    ref = max([v for v in (pool_best, max(pc_scores) if pc_scores else None) if v is not None], default=0.0)
    keys_in = {(chem.score_key(x) or x) for x in final_list if x and x != 'CCO'}
    tail = [(sc[x], i, x) for i, x in enumerate(deep[:200]) if sc.get(x) is not None and x not in in_list and x not in pc25]
    tail.sort(key=lambda t: (-t[0], t[1]))
    pick = []
    for v, _, x in tail:
        if v < r['tau'] or v < ref + r['delta'] or len(pick) >= r['k']:
            break
        kx = chem.score_key(x) or x
        if kx in keys_in:
            continue
        keys_in.add(kx)
        pick.append(x)
    if not pick:
        return final_list
    at = 0 if r['place'] == 'top' else min(1, len(final_list))
    out = list(final_list[:at]) + pick + list(final_list[at:])
    U2_STATS['inserted_molecules'] += 1
    U2_STATS['inserted'] += len(pick)
    return out[:25]
'''.replace('RULE_PLACEHOLDER', repr(RULE))

STAGE1 = '''
    # ---- EXP019 U2 stage 1 (fail-open): per-spectrum forward scores of base top-25 + the PubChem channel's top-25 + its deep tail ---------------------------
    U2_FWD = {}
    U2_RECEIPT = dict(enabled=True)
    try:
        # per-model wall budgets (s). T4 estimate for ~400 hidden molecules, from the H100 BENCH times x 1.7 (T4/H100 on the same forward stages of the visible
        # fixture: 1,890 s vs 1,119 s): GLACIER ~1,700 s, Mirror ~3,800 s. An incomplete runner -> fail-open (R unchanged).
        U2_BUDGET_GL_S, U2_BUDGET_MIR_S, U2_GATE = 3000, 4800, U2_RULE['gate']
        _u2_cands = {}
        for _m in BASE:
            _s, _k, _lm = BASE[_m][:3]       # (smiles, keys, lib_max) -- the pre-rerank tuple also carries scores and formulas
            _p, _d = PC.get(_m), PC_DEEP.get(str(_m))
            if _lm >= U2_GATE or not _p or not _d:
                continue
            _u2_cands[str(_m)] = list(dict.fromkeys(list(_s[:25]) + list(_p['pc'][:25]) + list(_d['pc'][:200])))
        if not _u2_cands:
            U2_RECEIPT.update(note='no molecule below the library gate: U2 not needed')
            print('EXP019 U2: no molecule below the library gate -> nothing to score', flush=True)
        else:
            _u2_items_gl = _u2_spectrum_items(te, _u2_cands, ('[M+H]+', '[M+Na]+'), True)
            _u2_items_mir = _u2_spectrum_items(te, _u2_cands, MIRROR_ADDUCTS, False)
            U2_RECEIPT.update(molecules=len(_u2_cands), candidates=sum(len(v) for v in _u2_cands.values()), gl_items=len(_u2_items_gl), mirror_items=len(_u2_items_mir))
            _u2_t0 = time.time()
            gc.collect(); torch.cuda.empty_cache()
            _u2_gl = gl_fuse.run_gl(GL_PKG, _u2_items_gl, workdir='/kaggle/working/u2_gl_work', device='cuda', budget_s=U2_BUDGET_GL_S,
                                    site='/kaggle/working/ice_site', wheels=os.path.join(ICE_PKG, 'wheels'))
            _u2_gl_meta = json.load(open('/kaggle/working/u2_gl_work/gl_out.json.meta.json'))
            gc.collect(); torch.cuda.empty_cache()
            _u2_mir = gl_fuse.run_gl(MIRROR_PKG, _u2_items_mir, workdir='/kaggle/working/u2_mirror_work', device='cuda', budget_s=U2_BUDGET_MIR_S,
                                     site='/kaggle/working/ice_site', wheels=os.path.join(ICE_PKG, 'wheels'), extra_args=['--adducts', 'trained'])
            _u2_mir_meta = json.load(open('/kaggle/working/u2_mirror_work/gl_out.json.meta.json'))
            for _name, _meta in (('glacier', _u2_gl_meta), ('mirror', _u2_mir_meta)):
                if str(_meta.get('status', '')).lower() != 'ok' or int(_meta.get('n_mols_scored', 0)) < int(_meta.get('n_mols_covered', 0)):
                    raise RuntimeError(f'U2 {_name} stage incomplete: {_meta}')
            U2_FWD = _u2_routed(_u2_gl, _u2_mir, te)
            U2_RECEIPT.update(seconds=round(time.time() - _u2_t0, 1), glacier=dict(n_scored=_u2_gl_meta.get('n_scored'), n_cands=_u2_gl_meta.get('n_cands')),
                              mirror=dict(n_scored=_u2_mir_meta.get('n_scored'), n_cands=_u2_mir_meta.get('n_cands')), molecules_scored=len(U2_FWD))
            print('EXP019 U2 forward stage', U2_RECEIPT, f'{time.time()-T0:.0f}s', flush=True)
    except Exception as _u2_error:
        print('EXP019 U2 forward stage failed -> U2 off, R unchanged:', repr(_u2_error), flush=True)
        U2_FWD = {}
        U2_RECEIPT.update(enabled=False, error=repr(_u2_error)[:400])
    try:
        import pickle as _pk2
        _pk2.dump(dict(U2_FWD=U2_FWD, PC_DEEP=PC_DEEP, receipt=U2_RECEIPT), open('/kaggle/working/exp019_u2_dump.pkl', 'wb'))
    except Exception as _u2_dump_error:
        print('EXP019 U2 dump skipped:', repr(_u2_dump_error))
'''
