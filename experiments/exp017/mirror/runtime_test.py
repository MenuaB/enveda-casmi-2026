#!/usr/bin/env python
"""EXP017 Mirror runtime test on the VISIBLE fixture (the only permitted use of the visible molecules): the packaged runner,
driven exactly like the notebook does (`gl_fuse.run_gl(PKG, items, ...)`), on the candidate lists of the champion's
final_full_v2 `ice_in.json` (item order kept) with items rebuilt by `fuse.build_ice_input(test_df, cands, covered_only=False)`
so negative-mode and other-adduct spectra are present.

  runtime_test.py plan      CPU: item statistics + job counts (champion GLACIER set vs full Mirror set), writes plan json
  runtime_test.py run       run_gl on the H100 (Slurm) -> runtime json
usage: runtime_test.py {plan|run} [--budget S] [--tag NAME] [--extra "args"]
"""
import argparse, json, math, os, sys, time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DATA = Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026')
E17 = DATA / 'CASMI_Experiment_017'
PKG = E17 / 'mirror_pkg/exp017-mirror-v1'
RUNS = E17 / 'mirror_pkg/runtime'
FINAL = DATA / 'CASMI_Experiment_014/runs/final_full_v2'
TEST = E17 / 'kaggle_served_competition/test.parquet'
ICE_FUSE = DATA / 'CASMI_Experiment_012/assets/casmi26-iceberg/fuse.py'
ICE_SITE = FINAL / 'ice_site'
PY = '/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python'
OUT_DIR = REPO / 'experiments/exp017/manifests'


def build_items():
    import importlib.util
    import pandas as pd
    spec = importlib.util.spec_from_file_location('ice_fuse', ICE_FUSE)
    fuse = importlib.util.module_from_spec(spec); spec.loader.exec_module(fuse)
    te = pd.read_parquet(TEST)
    ice_in = json.load(open(FINAL / 'ice_work/ice_in.json'))
    cands = {it['mid']: it['cands'] for it in ice_in}             # dict preserves the champion's item order
    return fuse.build_ice_input(te, cands, covered_only=False), ice_in


def stats_from_items(items):
    sys.path.insert(0, str(PKG))
    import gl_runner as g
    import types
    # the runner's own planning functions; RDKit/ms_pred valid atoms from the package (CPU import through setup_env)
    ns = types.SimpleNamespace(pkg=str(PKG), site=str(ICE_SITE), wheels=None, strict_rdkit=False)
    g.setup_env(ns, lambda *a: None)
    import ms_pred.common as common
    sup = set(common.ion2onehot_pos)
    valid = set(common.chem_utils.VALID_ATOM_NUM)
    st = dict(n_spectra=0, n_spectra_bad=0, n_spectra_empty=0, unsupported={}, errors=[])
    allj, hplus_j = set(), set()
    mol_c, cand_c, cand_h = 0, set(), set()
    canon_cache = {}
    per_adduct = Counter(); per_pol = Counter()
    mols_by_adduct, cands_by_adduct = {}, {}
    for it in items:
        plan = g.molecule_plan(it, sup, None, st)
        if not plan:
            continue
        mol_c += 1
        cs = {c: canon_cache.setdefault(c, g.canon(c, valid)) for c in dict.fromkeys(it['cands'])}
        cs = {k: v for k, v in cs.items() if v is not None}
        for p in plan:
            per_adduct[p['adduct']] += 1; per_pol[p['pol']] += 1
            mols_by_adduct.setdefault(p['adduct'], set()).add(it['mid'])
            cands_by_adduct.setdefault(p['adduct'], set()).update((it['mid'], c) for c in cs)
            for c in set(cs.values()):
                allj.add(g.job_key(c, p))
        for c, cc in cs.items():
            cand_c.add((it['mid'], c))
            if any(p['adduct'] == '[M+H]+' for p in plan):
                cand_h.add((it['mid'], c))
        for p in plan:
            if p['adduct'] == '[M+H]+':
                for c in set(cs.values()):
                    hplus_j.add(g.job_key(c, p))
    # champion GLACIER recipe: [M+H]+ / [M+Na]+ positive mode only, CE bucketed to 5 eV (jobs differ from Mirror's: counted separately)
    return dict(
        n_items=len(items), n_cands=sum(len(it['cands']) for it in items),
        n_spectra=st['n_spectra'], unsupported_adducts=st['unsupported'], n_mols_covered=mol_c,
        covered_spectra_by_adduct=dict(per_adduct), covered_spectra_by_polarity=dict(per_pol),
        mols_by_adduct={k: len(v) for k, v in mols_by_adduct.items()}, cands_by_adduct={k: len(v) for k, v in cands_by_adduct.items()},
        n_mol_cand_pairs_all_supported=len(cand_c), n_mol_cand_pairs_with_hplus=len(cand_h),
        n_unique_jobs_all_supported=len(allj), n_unique_jobs_hplus_only=len(hplus_j),
        n_unique_canonical_smiles=len({v for v in canon_cache.values() if v}))


def cmd_plan(a):
    items, ice_in = build_items()
    RUNS.mkdir(parents=True, exist_ok=True)
    json.dump(items, open(RUNS / 'items_fixture_all_spectra.json', 'w'))
    s = stats_from_items(items)
    # champion's own GL set (gl_in.json: [M+H]+ only)
    gl_in = json.load(open(FINAL / 'gl_work/gl_in.json'))
    gl_meta = json.load(open(FINAL / 'gl_work/gl_out.json.meta.json'))
    s['champion_glacier'] = dict(n_mols=len(gl_in), n_cands=sum(len(x['cands']) for x in gl_in), n_pred=gl_meta['n_pred'],
                                 t_pred=gl_meta['t_pred'], seconds=gl_meta['seconds'], pred_per_s=gl_meta['pred_per_s'], device='H100 (local rehearsal)')
    kg = E17 / 'kaggle_outputs/c_v1/gl_work/gl_out.json.meta.json'
    if kg.exists():
        m = json.load(open(kg))
        s['champion_glacier_kaggle_T4'] = {k: m.get(k) for k in ('n_mols', 'n_cands', 'n_pred', 't_pred', 'seconds', 'pred_per_s', 'device')}
    json.dump(s, open(RUNS / 'plan_stats.json', 'w'), indent=1, default=str)
    print(json.dumps(s, indent=1, default=str))


def cmd_run(a):
    sys.path.insert(0, str(PKG))
    import gl_fuse
    items = json.load(open(RUNS / 'items_fixture_all_spectra.json'))
    wd = RUNS / f'run_{a.tag}'
    log = open(RUNS / f'run_{a.tag}.log', 'w')
    env0 = dict(os.environ)
    for k in ('PYTHONPATH', 'PYTHONHOME', 'ICE_SITE', 'GL_WHEELS'):
        os.environ.pop(k, None)
    t0 = time.time()
    out = gl_fuse.run_gl(str(PKG), items, workdir=str(wd), device='cuda', budget_s=a.budget, site=str(ICE_SITE), wheels=None,
                         python=PY, extra_args=a.extra.split() if a.extra else (), log=lambda x: log.write((x if isinstance(x, str) else json.dumps(x)) + '\n'))
    wall = time.time() - t0
    log.close()
    meta = json.load(open(wd / 'gl_out.json.meta.json'))
    res = dict(tag=a.tag, wall_s_run_gl=round(wall, 1), extra_args=a.extra, budget_s=a.budget, meta=meta,
               n_mols_with_any_score=sum(1 for v in out.values() if any(x is not None for x in v.values())),
               n_nonnull=sum(1 for v in out.values() for x in v.values() if x is not None))
    json.dump(res, open(RUNS / f'runtime_{a.tag}.json', 'w'), indent=1)
    print(json.dumps({k: v for k, v in meta.items() if k not in ('log_tail', 'adducts_supported')}, indent=1)[:5000])
    print('wall', wall)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('plan', 'run'))
    ap.add_argument('--budget', type=float, default=3000.0)
    ap.add_argument('--tag', default='default')
    ap.add_argument('--extra', default='')
    a = ap.parse_args()
    {'plan': cmd_plan, 'run': cmd_run}[a.cmd](a)
