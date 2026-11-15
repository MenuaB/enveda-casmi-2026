"""EXP030 planning measurement (evaluation only, nothing is fitted). RECORD of what the planning session ran on 2026-11-15
(from the session scratchpad; outputs: manifests/plan_measurement_{npx,cat2abs}.json). It executes two cell texts of the pinned public
notebooks after they were read line by line; the executing agent does not re-run this file: Part B / Part C use audited copies of the
cells inside our own scripts (PLAN section 2.3).
On A0's labelled proxy runs (EXP027): A0 MRR@25, truth coverage, the public N-1c network rerank at several LAM,
and the public logistic reranker (coefficients as published) at gate .9 and everywhere."""
import sys, os, json, glob, re, shutil, time
sys.path.insert(0, '/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030')
import numpy as np, pandas as pd
from casmi_harness.identity import official_key
D = '/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027'
SPD = '/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/plan_work'   # the planning run used the session scratchpad
SRC = '/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/sources'
which = sys.argv[1]
run, px = {'npx': ('q4_npx', 'npx'), 'cat2abs': ('q4_cat2abs', 'cat2abs')}[which]
work = f'{SPD}/plan030/work/{which}'; os.makedirs(work, exist_ok=True)
shutil.copy(f'{D}/runs/{run}/submission.csv', f'{work}/submission.csv')
lab = pd.read_parquet(f'{D}/proxy/{px}/labels.parquet'); truth = dict(zip(lab.molecule_id.astype(str), lab.truth_key))
st = pd.read_parquet(f'{D}/proxy/{px}/strata.parquet'); sset = dict(zip(st.molecule_id.astype(str), st['set']))
fi = pd.read_parquet(f'{D}/runs/{run}/neural_candidate_features.parquet').assign(outside=0)
fo = pd.read_parquet(f'{D}/runs/{run}/outsider_neural_features.parquet').assign(outside=1)
f = pd.concat([fi, fo], ignore_index=True); f['molecule_id'] = f.molecule_id.astype(str)
keymap = {}
for s, k in zip(f.smiles, f.metric_key):
    if isinstance(k, str) and len(k) == 14: keymap[s] = k
def key(s):
    if s not in keymap:
        try: keymap[s] = official_key(s, 5)
        except Exception: keymap[s] = None
    return keymap[s]
def rr(lst, t):
    for i, s in enumerate(lst[:25]):
        if key(s) == t: return 1.0 / (i + 1)
    return 0.0
sub = pd.read_csv(f'{work}/submission.csv', dtype=str, keep_default_na=False)
mids = list(sub.molecule_id.astype(str)); base_lists = {m: [x for x in s.split(';') if x] for m, s in zip(mids, sub.smiles)}
base = np.array([rr(base_lists[m], truth[m]) for m in mids])
libmax = fi.assign(molecule_id=fi.molecule_id.astype(str)).groupby('molecule_id').library_max.first()
lm = np.array([float(libmax.get(m, np.nan)) for m in mids])
f['key'] = [k if isinstance(k, str) and len(k) == 14 else key(s) for k, s in zip(f.metric_key, f.smiles)]
cand_keys = f.groupby('molecule_id').key.agg(set)
in_cand = np.array([truth[m] in cand_keys.get(m, set()) for m in mids])
in_list = base > 0; top1 = base == 1.0
sets = np.array([sset[m] for m in mids])
rng = np.random.default_rng(30)
def ci(d):
    if len(d) == 0: return (float('nan'),) * 2
    b = rng.integers(0, len(d), (2000, len(d))); m = d[b].mean(1); return float(np.quantile(m, .025)), float(np.quantile(m, .975))
out = {'which': which, 'n': len(mids)}
def block(name, mask):
    r = {'n': int(mask.sum()), 'A0_mrr': float(base[mask].mean()), 'rank1_share': float(top1[mask].mean()), 'truth_in_top25': float(in_list[mask].mean()),
         'truth_in_candidates': float(in_cand[mask].mean()), 'lib_lt_70': float((lm[mask] < .7).mean()), 'lib_lt_90': float((lm[mask] < .9).mean())}
    out.setdefault('sets', {})[name] = r; return r
masks = {s: sets == s for s in sorted(set(sets))}; masks['ALL'] = np.ones(len(mids), bool)
for n_, mk in masks.items(): block(n_, mk)
def record(tag, lists):
    v = np.array([rr(lists[m], truth[m]) for m in mids]); d = v - base
    for n_, mk in masks.items():
        lo, hi = ci(d[mk])
        out['sets'][n_].setdefault('variants', {})[tag] = {'mrr': float(v[mk].mean()), 'delta': float(d[mk].mean()), 'ci95': [lo, hi],
            'rank1': float((v[mk] == 1).mean()), 'gained': int((d[mk] > 1e-12).sum()), 'lost': int((d[mk] < -1e-12).sum())}
        for bn, bm in (('lib<.7', lm < .7), ('.7<=lib<.9', (lm >= .7) & (lm < .9)), ('lib>=.9', lm >= .9)):
            mm = mk & bm
            if mm.sum(): out['sets'][n_]['variants'][tag].setdefault('by_lib', {})[bn] = {'n': int(mm.sum()), 'delta': float(d[mm].mean())}
# ---- public logistic reranker (published coefficients; nothing fitted here)
nb = json.load(open(glob.glob(SRC + '/mathleteutd__casmi26-0-492-network-rerank-learned-reranker/*.ipynb')[0]))
c17 = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code'][17]
model = json.loads(re.search(r"_RR_MODEL = '(\{.*?\})'\n", c17, flags=re.S).group(1))
g = f.drop_duplicates(['molecule_id', 'key']).copy()
for c in model['ranks']:
    if c in g:
        g[c] = pd.to_numeric(g[c], errors='coerce').fillna(0); g[c + '_log'] = np.where(g[c] > 0, np.log(g[c].clip(lower=1)), 5.0)
for c in model['num']:
    if c in g:
        g[c] = pd.to_numeric(g[c], errors='coerce'); gg = g.groupby('molecule_id')[c]
        g[c + '_z'] = (g[c] - gg.transform('mean')) / (gg.transform('std') + 1e-9)
for c in model['features']:
    if c not in g: g[c] = np.nan
X = g[model['features']].astype(float).to_numpy(); med = np.asarray(model['median'], float); X = np.where(np.isfinite(X), X, med)
g['score'] = X @ np.asarray(model['coef'], float) + model['intercept']
by = {m: d_ for m, d_ in g.groupby('molecule_id')}
def rr_lists(gate):
    res = {}
    for m in mids:
        l = float(libmax.get(m, 1.0)); l = l if np.isfinite(l) else 1.0
        if l >= gate or m not in by: res[m] = base_lists[m]; continue
        lst = []
        for smi in by[m].sort_values('score', ascending=False, kind='stable').smiles:
            if smi not in lst: lst.append(smi)
            if len(lst) == 25: break
        res[m] = lst
    return res
record('pubRR_gate.90', rr_lists(0.9)); record('pubRR_gate.78', rr_lists(0.78)); record('pubRR_everywhere', rr_lists(9.9))
# ---- public N-1c (audited cell text, split so the network is built once)
n488 = json.load(open(glob.glob(SRC + '/alexchilton__casmi26-lb-0-488-peaks-to-structures-network/*.ipynb')[0]))
src = [''.join(c['source']) for c in n488['cells'] if c['cell_type'] == 'code'][14]
body = src.split('\ntry:\n    _n1c()')[0].split('\n')
hdr = [i for i, l in enumerate(body) if l.startswith('def _n1c(')][0]
zi = [i for i, l in enumerate(body) if l.startswith('    z = lambda v:')][0]
p1 = body[hdr + 1:zi]; p2 = body[zi:]
assert p2[-2].startswith("    sub['smiles'] = out; sub.to_csv(sp, index=False)") and p2[-1].lstrip().startswith('print(')
new = ['def _n1c_multi(work, inp, LAMS, TAU=0.6):'] + p1 + ['    RES = {}', '    for LAM in LAMS:'] + ['    ' + l for l in p2[:-2]] + \
      ['        RES[LAM] = (list(out), nch, nt1)', '    return RES, len(K), len(E), sum(len(v) for v in E.values()) // 2']
ns = {}; exec('\n'.join(new), ns)
t0 = time.time(); RES, nk, ne, edges = ns['_n1c_multi'](work, f'{D}/proxy/{px}', [0.15, 0.25, 0.35, 0.50])
out['n1c'] = {'with_spectra': nk, 'with_neighbors': ne, 'edges': edges, 'seconds': round(time.time() - t0)}
for LAM, (ol, nch, nt1) in RES.items():
    lists = {m: [x for x in s.split(';') if x] for m, s in zip(mids, ol)}
    record(f'n1c_LAM{LAM:.2f}', lists); out['n1c'][f'LAM{LAM:.2f}'] = {'changed_lists': int(nch), 'top1_changed': int(nt1)}
json.dump(out, open(f'{SPD}/plan030/measure_{which}.json', 'w'), indent=1)
print(json.dumps(out)[:300])
