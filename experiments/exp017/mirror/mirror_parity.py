#!/usr/bin/env python
"""EXP017 Mirror parity test: packaged runner (exp017-mirror-v1) vs the EXP016 harness scorer on a FIXED sample of 200
candidate-spectrum pairs.  Run via Slurm on one H100 (slurm_parity.sh); `sample` and `compare` are CPU-only.

  mirror_parity.py sample      build the fixed 200-pair sample from EXP016's ISO v1.1 and corrected-C2 panels
  mirror_parity.py run         (GPU) harness references + packaged-runner configurations -> raw outputs
  mirror_parity.py compare     per-pair comparison -> experiments/exp017/manifests/mirror_parity.json

A "pair" = (panel, qid, candidate key/smiles); its score is the mean over the supported spectra (obs rows) of the qid of the
entropy similarity between the Mirror prediction for the candidate and the spectrum, exactly as in
mirror_ranker.OnlineMirror.score / score_mirror.py.

obs row (EXP016 harness) -> champion `items` spectrum (documented conversion, `obs_to_item_spectrum`):
    mz         <- list(obs.mz)                      (already harness-cleaned peaks, float64)
    it         <- list(obs.inten)                   (float32 values, exactly representable)
    prec       <- obs.precursor_mz
    adduct     <- obs.adduct                        (harness-normalised string)
    mode       <- 'positive' if obs.polarity > 0 else 'negative'
    instrument <- obs.instrument                    (harness instrument_class name: the runner accepts class names as is)
    ce_ev      <- [obs.ce_ev] (mean CE, float64) or null when NaN  (runner: mean(|ce_ev|); NaN -> 30; clip 0..200)
    ce_orig / ce_units <- null / 'eV'               (ignored by the Mirror runner)
one item per qid: {"mid": panel:qid, "spectra": [all obs rows of the qid in spec order], "cands": [sampled smiles]}.
"""
import argparse, hashlib, json, math, os, subprocess, sys, time
from pathlib import Path
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
DATA = Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026')
E16 = DATA / 'CASMI_Experiment_016'
E17 = DATA / 'CASMI_Experiment_017'
PKG = E17 / 'mirror_pkg/exp017-mirror-v1'
WORK = E17 / 'mirror_pkg/parity'
OUT_JSON = REPO / 'experiments/exp017/manifests/mirror_parity.json'
CKPT = E16 / 'models/mirror/best.ckpt'
PY = '/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python'
ICE_SITE = DATA / 'CASMI_Experiment_014/runs/final_full_v2/ice_site'
SITE_NORDKIT = E17 / 'mirror_pkg/site_nordkit'            # pytorch_lightning / einops / torchmetrics only (no rdkit wheel)
EXP009 = Path('/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009')
E009 = DATA / 'CASMI_Experiment_009'
SEED = 20261010
SUPPORTED_NOTE = 'supported = literal key of ms_pred.common.ion2onehot_pos'

PANELS = {'iso': (E16 / 'tmp/iso_v11/pairs.parquet', E16 / 'tmp/iso_v11/obs.parquet'),
          'c2': (E16 / 'fusion_corrected/candidates.parquet', E16 / 'fusion_corrected/obs.parquet')}
TRAINED = ['[M+H]+', '[M+Na]+', '[M+K]+', '[M+NH4]+', '[M-H2O+H]+', '[M]+', '[M-H]-', '[M+Cl]-']


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def supported_adducts():
    """exact key set of the packaged ms_pred.common.ion2onehot_pos (read from the build manifest)."""
    m = json.load(open(PKG / 'MANIFEST.json'))
    return set(m['adducts']['adduct_class_index'])


# -------------------------------------------------------------------------------------------------- sample ---------
def cmd_sample(a):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    sup = supported_adducts()
    rng = np.random.default_rng(SEED)
    pairs, obs = [], []
    for tag, (pf, of) in PANELS.items():
        p = pd.read_parquet(pf); o = pd.read_parquet(of)
        p['panel'] = tag; o['panel'] = tag
        p['qid'] = tag + ':' + p.qid.astype(str); o['qid'] = tag + ':' + o.qid.astype(str)
        pairs.append(p[['panel', 'qid', 'key', 'smiles'] + (['label'] if 'label' in p else [])]); obs.append(o)
    pairs = pd.concat(pairs, ignore_index=True); obs = pd.concat(obs, ignore_index=True)
    obs['supported'] = obs.adduct.isin(sup)
    # qid-level attributes
    g = obs.groupby('qid', sort=False)
    q = pd.DataFrame({
        'n_obs': g.size(), 'n_sup': g.supported.sum(),
        'pos_sup': g.apply(lambda d: bool(((d.polarity > 0) & d.supported).any()), include_groups=False),
        'neg_sup': g.apply(lambda d: bool(((d.polarity < 0) & d.supported).any()), include_groups=False),
        'inst': g.apply(lambda d: d.instrument[d.supported].iloc[0] if d.supported.any() else d.instrument.iloc[0], include_groups=False),
        'nan_ce_sup': g.apply(lambda d: bool((d.ce_ev.isna() & d.supported).any()), include_groups=False),
        'unsup_too': g.apply(lambda d: bool((~d.supported).any() and d.supported.any()), include_groups=False),
        'multi_adduct': g.apply(lambda d: d.adduct[d.supported].nunique() > 1, include_groups=False),
    })
    q['cls'] = np.where(q.n_sup == 0, 'unsupported_only',
                np.where(q.pos_sup & q.neg_sup, 'mixed', np.where(q.neg_sup, 'neg_only', 'pos_only')))
    print(q.cls.value_counts().to_string()); print(q[q.cls != 'unsupported_only'].groupby(['cls', 'inst']).size().to_string())

    def pick_qids(cls, n, require=None, exclude=()):
        d = q[(q.cls == cls) & ~q.index.isin(exclude)]
        if require is not None:
            d = d[require(d)]
        out = []
        groups = {k: list(rng.permutation(v.index.to_numpy())) for k, v in d.groupby('inst')}
        keys = sorted(groups)
        while len(out) < n and any(groups.values()):             # round robin over instrument classes
            for k in keys:
                if groups[k] and len(out) < n:
                    out.append(groups[k].pop())
        return out

    chosen = []      # (qid, role)
    used = set()
    plan = [('neg_only', 20, None), ('neg_only', 4, lambda d: d.nan_ce_sup), ('neg_only', 3, lambda d: d.unsup_too),
            ('pos_only', 24, None), ('pos_only', 8, lambda d: d.nan_ce_sup), ('pos_only', 5, lambda d: d.multi_adduct),
            ('pos_only', 4, lambda d: d.unsup_too), ('mixed', 8, None), ('unsupported_only', 3, None)]
    for cls, n, req in plan:
        qs = pick_qids(cls, n, req, used)
        used |= set(qs); chosen += [(x, cls) for x in qs]
    # candidates: 2-3 per qid until 200 pairs, + 6 invalid candidates (element outside VALID_ATOM_NUM / unparsable) on supported qids
    pool = pairs[pairs.qid.isin([c for c, _ in chosen])]
    rows = []
    by_q = {k: v for k, v in pool.groupby('qid', sort=False)}
    target = 200 - 6
    order = [c for c, _ in chosen]
    per = {c: 0 for c in order}
    ncand = {c: min(len(by_q[c]), 2) for c in order}
    total = sum(ncand.values())
    while total < target:                                        # grow towards 3 per qid, then 4
        grew = False
        for c in order:
            if total < target and ncand[c] < min(len(by_q[c]), 5):
                ncand[c] += 1; total += 1; grew = True
        if not grew:
            break
    for c in order:
        d = by_q[c]
        if 'label' in d and (d.label == 1).any() and ncand[c] > 1:
            first = d[d.label == 1].head(1)
            rest = d[~d.index.isin(first.index)].sample(n=ncand[c] - 1, random_state=int(rng.integers(1 << 31)))
            take = pd.concat([first, rest])
        else:
            take = d.sample(n=ncand[c], random_state=int(rng.integers(1 << 31)))
        rows.append(take)
    sel = pd.concat(rows).drop_duplicates(['qid', 'smiles'])
    if len(sel) < target:                                          # top up (duplicate smiles within a qid were dropped)
        rest = pool[~pool.index.isin(sel.index)].drop_duplicates(['qid', 'smiles'])
        rest = rest[~rest.set_index(['qid', 'smiles']).index.isin(sel.set_index(['qid', 'smiles']).index)]
        sel = pd.concat([sel, rest.sample(n=target - len(sel), random_state=SEED)])
    # invalid candidates: scan the panel candidate pool for SMILES the harness canon() rejects, attach to supported qids
    bad = []
    rejects = ['[Pt](Cl)(Cl)(N)N', 'C[Si](C)(C)O[Si](C)(C)C', 'CC[Hg]Cl', 'not_a_smiles', '[Fe+2].[Cl-].[Cl-]', 'C[As](=O)(O)O']
    sup_qids = [c for c, k in chosen if k != 'unsupported_only']
    for i, smi in enumerate(rejects):
        qd = sup_qids[(i * 7) % len(sup_qids)]
        bad.append(dict(panel=qd.split(':')[0], qid=qd, key=f'INVALID{i}', smiles=smi, **({'label': 0} if 'label' in sel else {})))
    sel = pd.concat([sel, pd.DataFrame(bad)], ignore_index=True)
    assert len(sel) == 200, len(sel)
    sel = sel.sort_values(['panel', 'qid', 'key']).reset_index(drop=True)
    sel['cls'] = sel.qid.map(q.cls); sel['inst'] = sel.qid.map(q.inst)
    # report composition
    comp = {'n_pairs': int(len(sel)), 'n_qids': int(sel.qid.nunique()), 'by_cls': sel.cls.value_counts().to_dict(),
            'by_inst': sel.inst.value_counts().to_dict(), 'by_panel': sel.panel.value_counts().to_dict()}
    print(json.dumps(comp, indent=1))
    sel_obs = obs[obs.qid.isin(sel.qid.unique())].copy()
    sel_obs['ce_nan'] = sel_obs.ce_ev.isna()
    WORK.mkdir(parents=True, exist_ok=True)
    pair_cols = ['panel', 'qid', 'key', 'smiles']
    sel[pair_cols].to_parquet(WORK / 'pairs.parquet', index=False)
    sel_obs.drop(columns=['supported', 'ce_nan']).to_parquet(WORK / 'obs.parquet', index=False)
    lines = ''.join(f'{r.panel}\t{r.qid}\t{r.key}\t{r.smiles}\n' for r in sel.itertuples())
    (WORK / 'pairs.tsv').write_text(lines)
    pairs_sha = hashlib.sha256(lines.encode()).hexdigest()
    # items (champion format)
    items = []
    for qid, d in sel.groupby('qid', sort=False):
        specs = [obs_to_item_spectrum(r) for r in obs[obs.qid == qid].sort_values('spec_idx').itertuples()]
        items.append({'mid': qid, 'spectra': specs, 'cands': d.smiles.tolist()})
    json.dump(items, open(WORK / 'items.json', 'w'))
    so = sel_obs
    sup_o = so[so.supported]
    stats = dict(
        comp, pairs_sha256=pairs_sha,
        n_obs=int(len(so)), n_obs_supported=int(so.supported.sum()),
        obs_by_adduct=so.groupby('adduct').size().to_dict(), supported_obs_by_polarity=sup_o.groupby('polarity').size().to_dict(),
        supported_obs_by_instrument=sup_o.groupby('instrument').size().to_dict(),
        n_supported_obs_nan_ce=int(sup_o.ce_ev.isna().sum()), ce_range_supported=[float(sup_o.ce_ev.min()), float(sup_o.ce_ev.max())],
        ce_values=sorted({round(float(x), 2) for x in sup_o.ce_ev.dropna()})[:40],
        pairs_by_polarity=sel.groupby(sel.qid.map(q.cls)).size().to_dict(),
        n_negative_mode_pairs=int(sel.qid.map(q.neg_sup).sum()), n_negative_only_pairs=int((sel.cls == 'neg_only').sum()),
        n_invalid_candidates=len(bad), seed=SEED, sampler=str(Path(__file__).name))
    json.dump(stats, open(WORK / 'sample_meta.json', 'w'), indent=1, default=str)
    print(json.dumps({k: stats[k] for k in ('pairs_sha256', 'n_pairs', 'n_qids', 'n_negative_mode_pairs', 'n_negative_only_pairs',
                                            'n_supported_obs_nan_ce', 'supported_obs_by_instrument')}, indent=1, default=str))


def obs_to_item_spectrum(r):
    ce = None if (r.ce_ev is None or not np.isfinite(r.ce_ev)) else [float(r.ce_ev)]
    return {'mz': [float(x) for x in r.mz], 'it': [float(x) for x in r.inten], 'prec': float(r.precursor_mz),
            'adduct': r.adduct, 'mode': 'positive' if r.polarity > 0 else 'negative', 'instrument': r.instrument,
            'ce_ev': ce, 'ce_orig': None, 'ce_units': 'eV'}


# ----------------------------------------------------------------------------------------------- harness refs -----
HARNESS_ENV_SNIPPET = r'''
import os, sys, json, time, types
import numpy as np, pandas as pd
sys.path.insert(0, "{repo}"); sys.path.insert(0, "{repo}/experiments/exp016/arm_a")
import mirror_ranker as mr
mode = sys.argv[1]; pairs = pd.read_parquet("{work}/pairs.parquet"); obs = pd.read_parquet("{work}/obs.parquet")
import torch
out = {{}}
if mode in ("online", "online_aligned"):
    om = mr.OnlineMirror("{ckpt}", device="cuda:0")
    t0 = time.time()
    if mode == "online_aligned":
        # warm OnlineMirror's cache with ONE size-sorted request list (same unique jobs and order as the packaged runner in
        # single-chunk mode and score_mirror.py), batch size 64 = OnlineMirror's; score() below then only reads the cache
        reqs = []
        for qid, g in pairs.groupby("qid", sort=False):
            o = obs[obs.qid == qid].sort_values("spec_idx")
            for key, smi in zip(g.key, g.smiles):
                c = om.canon(smi)
                for adduct, inst, ce in zip(o.adduct, o.instrument, o.ce_ev):
                    reqs.append((str(key), c, str(adduct), mr.INST_MAP.get(str(inst), "Unknown"), float(ce) if np.isfinite(ce) else 30.0))
        uniq = sorted({{r for r in reqs if r[1] is not None and r[2] in om.supported}}, key=lambda r: (r[1], r[2], r[3], r[4], r[0]))
        om._predict_missing(uniq)
    for qid, g in pairs.groupby("qid", sort=False):
        o = obs[obs.qid == qid].sort_values("spec_idx")
        q = types.SimpleNamespace(mz=list(o.mz), inten=list(o.inten), adduct=list(o.adduct), instrument=list(o.instrument),
                                  ce_ev=o.ce_ev.to_numpy(dtype=float))
        f32 = om.score(q, list(g.key), list(g.smiles))             # float32, -1 = not scored (as returned by OnlineMirror)
        # same computation with float64 output (reads the cache that score() just filled)
        csmi = [om.canon(s) for s in g.smiles]
        f64 = []
        for key, smi in zip(g.key, csmi):
            sims = []
            for mz, inten, adduct, inst, ce in zip(q.mz, q.inten, q.adduct, q.instrument, q.ce_ev):
                req = (str(key), smi, str(adduct), mr.INST_MAP.get(str(inst), "Unknown"), float(ce) if np.isfinite(ce) else 30.0)
                pred = om.cache.get(req)
                if pred is None: continue
                keep = np.asarray(inten) > 0; order = np.argsort(np.asarray(mz)[keep])
                sims.append(mr.entropy_sim(pred, mr.prep(np.asarray(mz)[keep][order], np.asarray(inten)[keep][order])))
            f64.append(float(np.mean(sims)) if sims else None)
        for key, smi, s32, s64 in zip(g.key, g.smiles, f32, f64):
            out[qid + "|" + smi] = {{"f32": float(s32), "f64": s64}}
    out["__meta__"] = {{"seconds": time.time() - t0, "torch": torch.__version__, "cuda": torch.version.cuda,
                       "gpu": torch.cuda.get_device_name(0)}}
json.dump(out, open(sys.argv[2], "w"))
'''


def harness_env():
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}
    env.update(OMP_NUM_THREADS='8', MKL_NUM_THREADS='8', EXP016_ART=str(E16), CASMI_HARNESS=str(E16 / 'harness_v1.1'),
               PYTHONPATH=':'.join([str(EXP009 / 'compat'), str(EXP009), str(E009 / 'deps'), str(REPO)]))
    return env


def clean_env():
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME', 'ICE_SITE', 'GL_WHEELS')}
    env.update(OMP_NUM_THREADS='8', MKL_NUM_THREADS='8')
    return env


def run_cmd(cmd, env, log):
    t0 = time.time()
    r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (WORK / 'logs').mkdir(exist_ok=True)
    (WORK / 'logs' / f'{log}.log').write_text(r.stdout)
    print(f'[{log}] rc={r.returncode} {time.time() - t0:.0f}s', flush=True)
    if r.returncode != 0:
        print(r.stdout[-3000:], flush=True)
    return r.returncode


def ensure_site_nordkit():
    """site dir with pytorch_lightning / einops / torchmetrics / lightning_* but WITHOUT the rdkit wheel, so a runner using it
    imports the main environment's RDKit (2026.03.3 = the harness's)."""
    SITE_NORDKIT.mkdir(parents=True, exist_ok=True)
    for name in os.listdir(ICE_SITE):
        if name.startswith('rdkit') or name.startswith('.'):
            continue
        dst = SITE_NORDKIT / name
        if not dst.exists():
            os.symlink(ICE_SITE / name, dst)
    (SITE_NORDKIT / '.ice_site_ok').write_text('local parity site: ice_site without rdkit\n')


CONFIGS = {   # name -> (site, extra args)
    # production defaults (atoms batching, deterministic), Kaggle-like RDKit 2025.3.6
    'pkg_kaggle_default': (ICE_SITE, []),
    # production defaults but the harness's RDKit 2026.03.3
    'pkg_harnessrdkit_default': (SITE_NORDKIT, []),
    # harness-like batching (fixed 32, size-sorted, non-deterministic kernels) on the harness's RDKit
    'pkg_harnessrdkit_fixed32': (SITE_NORDKIT, ['--batching', 'fixed', '--bs', '32', '--nondeterministic', '--chunk-jobs', '100000']),
    # same with Kaggle-like RDKit
    'pkg_kaggle_fixed32': (ICE_SITE, ['--batching', 'fixed', '--bs', '32', '--nondeterministic', '--chunk-jobs', '100000']),
    # production batching but non-deterministic kernels (isolates the determinism flag)
    'pkg_harnessrdkit_atoms_nondet': (SITE_NORDKIT, ['--nondeterministic']),
    # batch-composition sensitivity of the model itself: fixed batch 1 (no padding) / 64 (OnlineMirror's batch)
    'pkg_harnessrdkit_fixed1': (SITE_NORDKIT, ['--batching', 'fixed', '--bs', '1', '--nondeterministic', '--chunk-jobs', '100000']),
    'pkg_harnessrdkit_fixed64': (SITE_NORDKIT, ['--batching', 'fixed', '--bs', '64', '--nondeterministic', '--chunk-jobs', '100000']),
    # closest emulation of OnlineMirror.score (one chunk per molecule/query, batch 64)
    'pkg_harnessrdkit_chunk1_fixed64': (SITE_NORDKIT, ['--batching', 'fixed', '--bs', '64', '--nondeterministic', '--chunk-jobs', '1']),
}


def run_package(name, site, extra, budget=900):
    sys.path.insert(0, str(PKG))
    import gl_fuse                                                  # the package's own driver (== champion's)
    items = json.load(open(WORK / 'items.json'))
    wd = WORK / f'run_{name}'
    t0 = time.time()
    (WORK / 'logs').mkdir(exist_ok=True)
    lgf = open(WORK / 'logs' / f'pkg_{name}.log', 'w')

    def lg(x):
        lgf.write((x if isinstance(x, str) else json.dumps(x)) + '\n'); lgf.flush()
    saved = dict(os.environ)
    os.environ.clear(); os.environ.update(clean_env())
    try:
        out = gl_fuse.run_gl(str(PKG), items, workdir=str(wd), device='cuda', budget_s=budget, site=str(site), wheels=None,
                             python=PY, extra_args=extra, log=lg)
    finally:
        os.environ.clear(); os.environ.update(saved)
    meta = json.load(open(wd / 'gl_out.json.meta.json')) if (wd / 'gl_out.json.meta.json').exists() else {}
    print(f'[{name}] {time.time() - t0:.0f}s status={meta.get("status")} rdkit={meta.get("rdkit")}', flush=True)
    return out, meta


def cmd_run(a):
    WORK.mkdir(parents=True, exist_ok=True)
    ensure_site_nordkit()
    snippet = HARNESS_ENV_SNIPPET.format(repo=REPO, work=WORK, ckpt=CKPT)
    (WORK / '_ref_online.py').write_text(snippet)
    results = {}
    # (a1) OnlineMirror twice (determinism of the harness itself), (a2) score_mirror.py on the sample
    if a.refs2:
        run_cmd([PY, str(WORK / '_ref_online.py'), 'online_aligned', str(WORK / 'ref_online_aligned.json')], harness_env(), 'ref_online_aligned')
        run_cmd([PY, str(REPO / 'experiments/exp016/arm_a/score_mirror.py'), '--pairs', str(WORK / 'pairs.parquet'), '--obs', str(WORK / 'obs.parquet'),
                 '--checkpoint', str(CKPT), '--out', str(WORK / 'ref_score_mirror_rerun.parquet'), '--batch', '32', '--workers', '8'],
                harness_env(), 'ref_score_mirror_rerun')
        print('run done (refs2)', flush=True)
        return
    if not a.skip_refs:
      rc = run_cmd([PY, str(WORK / '_ref_online.py'), 'online', str(WORK / 'ref_online.json')], harness_env(), 'ref_online')
      rc2 = run_cmd([PY, str(WORK / '_ref_online.py'), 'online', str(WORK / 'ref_online_rerun.json')], harness_env(), 'ref_online_rerun')
      rc3 = run_cmd([PY, str(REPO / 'experiments/exp016/arm_a/score_mirror.py'), '--pairs', str(WORK / 'pairs.parquet'), '--obs', str(WORK / 'obs.parquet'),
                     '--checkpoint', str(CKPT), '--out', str(WORK / 'ref_score_mirror.parquet'), '--batch', '32', '--workers', '8'],
                    harness_env(), 'ref_score_mirror')
    for name, (site, extra) in CONFIGS.items():
        if a.only and name not in a.only.split(','):
            continue
        out, meta = run_package(name, site, extra)
        json.dump({'out': out, 'meta': meta}, open(WORK / f'pkg_{name}.json', 'w'))
    print('run done', flush=True)


# ------------------------------------------------------------------------------------------------- compare --------
def cmd_compare(a):
    pairs = pd.read_parquet(WORK / 'pairs.parquet'); obs = pd.read_parquet(WORK / 'obs.parquet')
    sup = supported_adducts()
    sample_meta = json.load(open(WORK / 'sample_meta.json'))
    refs = {}
    on = json.load(open(WORK / 'ref_online.json')); on.pop('__meta__', None)
    refs['ref_online_f64'] = {k: v['f64'] for k, v in on.items()}
    refs['ref_online_f32'] = {k: (None if v['f32'] == -1.0 else v['f32']) for k, v in on.items()}
    rr = json.load(open(WORK / 'ref_online_rerun.json')); rr.pop('__meta__', None)
    refs['ref_online_rerun_f64'] = {k: v['f64'] for k, v in rr.items()}
    sm = pd.read_parquet(WORK / 'ref_score_mirror.parquet')
    smm = sm.merge(pairs[['qid', 'key', 'smiles']], on=['qid', 'key'])
    refs['ref_score_mirror_f64'] = {f'{r.qid}|{r.smiles}': (None if not np.isfinite(r.score) else float(r.score)) for r in smm.itertuples()}
    if (WORK / 'ref_online_aligned.json').exists():
        al = json.load(open(WORK / 'ref_online_aligned.json')); al.pop('__meta__', None)
        refs['ref_online_aligned_f64'] = {k: v['f64'] for k, v in al.items()}
    if (WORK / 'ref_score_mirror_rerun.parquet').exists():
        sr = pd.read_parquet(WORK / 'ref_score_mirror_rerun.parquet').merge(pairs[['qid', 'key', 'smiles']], on=['qid', 'key'])
        refs['ref_score_mirror_rerun_f64'] = {f'{r.qid}|{r.smiles}': (None if not np.isfinite(r.score) else float(r.score)) for r in sr.itertuples()}
    keys = [f'{r.qid}|{r.smiles}' for r in pairs.itertuples()]
    qid_cls = {}
    for qid, d in obs.groupby('qid'):
        s = d[d.adduct.isin(sup)]
        qid_cls[qid] = 'none' if not len(s) else 'mixed' if (s.polarity > 0).any() and (s.polarity < 0).any() else 'neg' if (s.polarity < 0).any() else 'pos'
    pol = np.array([qid_cls[r.qid] for r in pairs.itertuples()])
    # stored EXP016 outputs for the same pairs (full-panel batch composition)
    stored = {}
    for tag, f in (('iso', E16 / 'tmp/iso_v11/mirror_scores.parquet'), ('c2', E16 / 'fusion_corrected/mirror_scores.parquet')):
        d = pd.read_parquet(f); d['qid'] = tag + ':' + d.qid.astype(str)
        stored.update({(r.qid, r.key): (None if not np.isfinite(r.score) else float(r.score)) for r in d.itertuples()})
    refs['stored_exp016_f64'] = {f'{r.qid}|{r.smiles}': stored.get((r.qid, r.key)) for r in pairs.itertuples()}

    def stats(a_, b_, mask=None):
        d = []
        n_null_mismatch = 0
        idx = range(len(keys)) if mask is None else np.flatnonzero(mask)
        n = n_exact = 0
        for i in idx:
            x, y = a_.get(keys[i]), b_.get(keys[i])
            if (x is None) != (y is None):
                n_null_mismatch += 1; continue
            n += 1
            if x is None:
                n_exact += 1; continue
            n_exact += int(x == y); d.append(abs(x - y))
        d = np.array(d) if d else np.zeros(0)
        return dict(n=n, n_exact=n_exact, n_null_mismatch=n_null_mismatch, n_scored=int(len(d)),
                    max_abs=float(d.max()) if len(d) else None, mean_abs=float(d.mean()) if len(d) else None,
                    p99_abs=float(np.quantile(d, 0.99)) if len(d) else None, n_gt_1e6=int((d > 1e-6).sum()), n_gt_1e4=int((d > 1e-4).sum()))

    res = {'refs_self_consistency': {}, 'package_vs_ref': {}}
    ref_names = ['ref_online_f64', 'ref_score_mirror_f64', 'stored_exp016_f64'] + [n for n in ('ref_online_aligned_f64',) if n in refs]
    if 'ref_score_mirror_rerun_f64' in refs:
        res['refs_self_consistency']['ref_score_mirror_vs_rerun'] = stats(refs['ref_score_mirror_f64'], refs['ref_score_mirror_rerun_f64'])
    if 'ref_online_aligned_f64' in refs:
        res['refs_self_consistency']['ref_online_vs_ref_online_aligned'] = stats(refs['ref_online_f64'], refs['ref_online_aligned_f64'])
        res['refs_self_consistency']['ref_online_aligned_vs_ref_score_mirror(bs64 vs bs32 compositions)'] = stats(refs['ref_online_aligned_f64'], refs['ref_score_mirror_f64'])
    res['refs_self_consistency']['ref_online_f64_vs_rerun'] = stats(refs['ref_online_f64'], refs['ref_online_rerun_f64'])
    res['refs_self_consistency']['ref_online_f64_vs_ref_score_mirror'] = stats(refs['ref_online_f64'], refs['ref_score_mirror_f64'])
    res['refs_self_consistency']['ref_score_mirror_vs_stored_exp016'] = stats(refs['ref_score_mirror_f64'], refs['stored_exp016_f64'])
    res['refs_self_consistency']['ref_online_f32_vs_f64(float32 rounding of OnlineMirror)'] = stats(
        {k: (None if v is None else float(np.float32(v))) for k, v in refs['ref_online_f64'].items()}, refs['ref_online_f32'])
    metas = {}
    for name in CONFIGS:
        f = WORK / f'pkg_{name}.json'
        if not f.exists():
            continue
        d = json.load(open(f)); metas[name] = d['meta']
        pk = {f'{r.qid}|{r.smiles}': d['out'].get(r.qid, {}).get(r.smiles) for r in pairs.itertuples()}
        res['package_vs_ref'][name] = {}
        for rn in ref_names:
            e = {'all': stats(pk, refs[rn])}
            for pname in ('pos', 'neg', 'mixed', 'none'):
                e[pname] = stats(pk, refs[rn], pol == pname)
            res['package_vs_ref'][name][rn] = e
        res['package_vs_ref'][name]['pkg_float32_cast_vs_ref_online_f32'] = stats(
            {k: (None if v is None else float(np.float32(v))) for k, v in pk.items()}, refs['ref_online_f32'])
    pk_all = {}
    for name in CONFIGS:
        f = WORK / f'pkg_{name}.json'
        if f.exists():
            o = json.load(open(f))['out']
            pk_all[name] = {f'{r.qid}|{r.smiles}': o.get(r.qid, {}).get(r.smiles) for r in pairs.itertuples()}
    res['package_vs_package'] = {f'{x}__vs__{y}': stats(pk_all[x], pk_all[y]) for x, y in (
        ('pkg_kaggle_default', 'pkg_harnessrdkit_default'), ('pkg_kaggle_fixed32', 'pkg_harnessrdkit_fixed32'),
        ('pkg_harnessrdkit_default', 'pkg_harnessrdkit_atoms_nondet'), ('pkg_harnessrdkit_fixed32', 'pkg_harnessrdkit_fixed1'),
        ('pkg_harnessrdkit_fixed32', 'pkg_harnessrdkit_fixed64'), ('pkg_harnessrdkit_fixed1', 'pkg_harnessrdkit_fixed64'),
        ('pkg_harnessrdkit_default', 'pkg_harnessrdkit_fixed32')) if x in pk_all and y in pk_all}
    diag = {}
    for nm, f in (('first_run_with_champion_linsat_shim', WORK / 'diag_champion_linsat_shim/compare_first_run.json'),
                  ('cpu_component_check', E17 / 'mirror_pkg/diag/cpu_component_check.json')):
        if f.exists():
            d = json.load(open(f))
            if nm.startswith('first_run'):
                d = {'package_vs_ref': {k: {rn: v[rn]['all'] for rn in ('ref_online_f64', 'ref_score_mirror_f64')} for k, v in d['results']['package_vs_ref'].items()},
                     'runner_sha256': d.get('runner_sha256')}
            diag[nm] = d
    out = {
        'experiment': 'EXP017 Mirror parity',
        'diagnostics': diag,
        'created': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'sample': {k: sample_meta[k] for k in sample_meta},
        'pairs_sha256': sample_meta['pairs_sha256'],
        'pair_counts_by_polarity_class': {k: int((pol == k).sum()) for k in ('pos', 'neg', 'mixed', 'none')},
        'environments': {
            'gpu': 'NVIDIA H100 80GB HBM3 (Slurm research partition, 1 GPU, 8 CPUs)',
            'harness_reference': {'python': '3.12.3 (CASMI_Experiment_001/.uv-analogue)', 'torch': '2.11.0+cu128', 'numpy': '2.5.3', 'numba': '0.67.0',
                                  'rdkit': '2026.03.3', 'pytorch_lightning': '2.5.6 (EXP009 deps)', 'dgl': '2.1.0 real (EXP009 deps)',
                                  'LinSATNet': '0.1.3 real (EXP009 deps)', 'torch_scatter/pygmtools': 'EXP009 compat modules',
                                  'ms_pred': 'EXP009 sources/ms-pred/src (byte-identical to the package copy)', 'scorers': 'experiments/exp016/arm_a/{mirror_ranker,score_mirror}.py unchanged'},
            'package_kaggle_like': {'rdkit': '2025.3.6 via ice_site (the casmi26-iceberg wheels)', 'pytorch_lightning': '2.6.6', 'einops': '0.8.2', 'torchmetrics': '1.9.0',
                                    'dgl/torch_scatter': 'package pure-torch shims', 'LinSATNet': 'package copy of the real 0.1.3', 'python/torch/numpy/numba': 'same as the harness env'},
            'package_harness_rdkit': {'rdkit': '2026.03.3 (main env; site_nordkit = ice_site without the rdkit wheel)', 'other': 'as package_kaggle_like'},
            'python_3_13': 'not run end-to-end here (the 3.13 venv has no torch); runner + unit checks run under 3.13 (pure-python fallback), py_compile of all package .py files OK',
        },
        'results': res,
        'package_meta': {k: {kk: v.get(kk) for kk in ('status', 'rdkit', 'torch', 'device', 'seconds', 'pred_per_s', 'n_pred', 'batching', 'bs',
                                                       'deterministic', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'by_polarity',
                                                       'n_ce_nan_filled', 'instrument_tokens', 'unsupported_adducts', 'max_mem_gb')} for k, v in metas.items()},
        'ckpt_sha256': {'original_best_ckpt': sha256_file(CKPT), 'package_mirror_pt': sha256_file(PKG / 'ckpt/mirror.pt')},
        'runner_sha256': sha256_file(PKG / 'gl_runner.py'), 'gl_fuse_sha256': sha256_file(PKG / 'gl_fuse.py'),
        'pairs_file_sha256': sha256_file(WORK / 'pairs.tsv'),
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(OUT_JSON, 'w'), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str)[:6000])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('sample', 'run', 'compare'))
    ap.add_argument('--only', default=None)
    ap.add_argument('--skip-refs', action='store_true')
    ap.add_argument('--refs2', action='store_true', help='extra harness references only: OnlineMirror with an aligned (size-sorted) warm-up, score_mirror re-run')
    a = ap.parse_args()
    {'sample': cmd_sample, 'run': cmd_run, 'compare': cmd_compare}[a.cmd](a)
