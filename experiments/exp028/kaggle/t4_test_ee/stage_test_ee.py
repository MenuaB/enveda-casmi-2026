# EXP028 Part C (final assets): the selected generator (EE = E1 + E2 fp32, G-B, threshold .3) at the deployed settings (50 attempts, 1 hypothesis, <= 2 spectra) on a Kaggle T4
# (original A6b test: stage_test.py, released MIST + G-A). The generation stage on a Kaggle T4 (private kernel; not a submission). Measures MIST featurisation + DLM sampling per molecule under the Kaggle image
# (Python 3.13, torch 2.11, numpy 2.1.3) with the vendored wheels, on (V) visible-fixture molecules with mass-enumerated formula hypotheses and (P) hidden-like proxy
# molecules with the stage's real hypotheses. Output: /kaggle/working/t4_timing.json
import ctypes, glob, hashlib, json, os, sys, tarfile, time, traceback
t00 = time.time()
IN = os.environ.get('EXP028_INPUT', '/kaggle/input'); OUT = os.environ.get('EXP028_OUT', '/kaggle/working'); DEV = os.environ.get('EXP028_DEVICE', 'cuda'); MAXMOL = int(os.environ.get('EXP028_MAXMOL', '0')); PRECISION = os.environ.get('EXP028_PRECISION', 'fp32'); BUDGET = int(os.environ.get('EXP028_BUDGET', str(24 * 60))); NV = int(os.environ.get('EXP028_NV', '14')); NP = int(os.environ.get('EXP028_NP', '14')); NREQ = int(os.environ.get('EXP028_NREQ', '10')); MAXATT = int(os.environ.get('EXP028_MAXATT', '50')); os.makedirs(OUT, exist_ok=True)
def find_dir(name):
    hits = sorted(set(p for p in glob.glob(f'{IN}/**/{name}', recursive=True) if os.path.isdir(p)), key=len)
    return hits[0] if hits else None
A = find_dir('exp028-gen-assets')
assert A, os.listdir(IN)
print('assets', A, os.listdir(A), flush=True)
T = os.environ.get('EXP028_TMP', '/tmp/exp028'); os.makedirs(T, exist_ok=True)
for name in ('code.tar.bin', 'vendor_site.tar.bin', 'hf_hub.tar.bin', 'extra_lib.tar.bin'):
    with tarfile.open(os.path.join(A, name)) as tf:
        tf.extractall(T)
print('extracted', round(time.time() - t00, 1), 's', os.listdir(T), flush=True)
sys.path[:0] = [f'{T}/vendor_site', f'{T}/code/frigid_src', f'{T}/code/exp028/prep', f'{T}/code/exp028/gen', f'{T}/code']
os.environ.update(HF_HOME=f'{T}/hf_hub', HF_HUB_CACHE=f'{T}/hf_hub', HF_HUB_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
summary = {'python': sys.version, 'errors': {}, 'precision': PRECISION}
for lib in ('libXau.so.6', 'libXdmcp.so.6', 'libxcb.so.1', 'libX11.so.6', 'libXext.so.6', 'libXrender.so.1'):
    try:
        ctypes.CDLL(lib, mode=ctypes.RTLD_GLOBAL)
    except OSError:
        try:
            ctypes.CDLL(f'{T}/extra_lib/{lib}', mode=ctypes.RTLD_GLOBAL)
        except OSError as e:
            summary['errors'][f'preload {lib}'] = repr(e)[:150]
import numpy as np, pandas as pd, torch
summary.update(torch=torch.__version__, numpy=np.__version__, cuda=torch.cuda.is_available(), gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)
import transformers, rdkit
summary.update(transformers=transformers.__version__, rdkit=rdkit.__version__)
print(json.dumps(summary), flush=True)
os.system('nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; free -g | head -2; nproc')
import gen_lib as G, subform as S
from casmi_harness import identity
MASS = {'[M+H]+': -1.007276, '[M+Na]+': -22.989218, '[M+K]+': -38.963158, '[M+NH4]+': -18.033823, '[M-H2O+H]+': 18.010565 - 1.007276, '[M-2H2O+H]+': 36.02113 - 1.007276, '[M]+': 0.000549}
MONO = dict(C=12.0, H=1.00782503207, N=14.0030740048, O=15.99491461956, S=31.972071, P=30.97376163, Cl=34.96885268)
def hill(c, h, n, o, s, p, cl):
    parts = [('C', c), ('H', h), ('Cl', cl), ('N', n), ('O', o), ('P', p), ('S', s)]
    return ''.join(f'{e}{k if k != 1 else ""}' for e, k in parts if k)
def enum_formulas(nm, ppm=10.0, k=2):
    """timing stand-in for the stage's formula hypotheses (visible fixture has no A0 dump here): nearest CHNOPS(Cl) formulas with plausible H/C."""
    out = []
    tol = nm * ppm * 1e-6
    for c in range(1, 61):
        for n in range(0, 9):
            for o in range(0, 16):
                for s in range(0, 3):
                    for p in range(0, 3):
                        for cl in range(0, 3):
                            base = c * MONO['C'] + n * MONO['N'] + o * MONO['O'] + s * MONO['S'] + p * MONO['P'] + cl * MONO['Cl']
                            h = int(round((nm - base) / MONO['H']))
                            if h < 1 or h > 2 * c + n + p + 3 or not (0.4 <= h / c <= 2.4):
                                continue
                            m = base + h * MONO['H']
                            if abs(m - nm) > tol:
                                continue
                            rdbe = c - (h + cl) / 2 + (n + p) / 2 + 1
                            if rdbe < 0 or abs(rdbe - round(rdbe * 2) / 2) > 1e-6 or (rdbe * 2) % 2:
                                continue
                            out.append((abs(m - nm), hill(c, h, n, o, s, p, cl)))
    out.sort()
    return [f for _, f in out[:k]]
gen = G.Generator(f'{A}/weights/mist_ours.pt', f'{A}/weights/dlm_gb1_inference.ckpt', f'{A}/weights/ngb_corpus.joblib', 0.3, device=DEV, enc_kw=G.OURS_ENC_KW, precision=PRECISION,
                  encoder='ee', e2_ckpt=f'{A}/weights/e2_best.pt', e2_precision='fp32')
summary['load_s'] = round(time.time() - t00, 1)
print('generator ready', summary['load_s'], flush=True)
def one(mid, rows, formulas, per):
    ts = time.time(); rec = {'mid': mid, 'formulas': formulas, 'runs': []}
    rows = rows[[S.ion_name(x) is not None for x in rows.adduct]].copy()
    rows['_pri'] = rows.adduct.map(G.ADDUCT_PRIORITY).fillna(9); rows['_ord'] = np.arange(len(rows))
    rows = rows.sort_values(['_pri', '_ord'], kind='mergesort').head(2)
    rec['n_spectra'] = int(len(rows))
    runs = []
    for hr, form in enumerate(formulas):
        t = time.time(); items = []
        for r in rows.itertuples(index=False):
            it = gen.spectrum_item(form, np.asarray(r.ms2_mzs, float), np.asarray(r.ms2_normalized_intensities, float), r.precursor_mz, r.adduct, r.instrument_type)
            if it is not None: items.append(it)
        per['featurise_s'] += time.time() - t; t = time.time()
        fps = gen.predict_fp(items); (torch.cuda.synchronize() if DEV == 'cuda' else None); per['mist_s'] += time.time() - t
        for j, fp in enumerate(fps):
            t = time.time()
            smis, info = gen.run(fp, form, seed=1000 * hr + j, n_required=NREQ, max_attempts=MAXATT)
            (torch.cuda.synchronize() if DEV == 'cuda' else None); dt = time.time() - t
            per['dlm_s'] += dt; info['secs'] = round(dt, 2); rec['runs'].append(info); runs.append((hr, smis))
    t = time.time(); rank = G.pool_rank(runs, lambda s: identity.official_key(s, timeout_s=20)); per['key_s'] += time.time() - t
    rec['n_cands'] = len(rank); rec['secs'] = round(time.time() - ts, 2)
    return rec
results = {'V': [], 'P': []}
_tp = [p for p in glob.glob(f'{IN}/**/test.parquet', recursive=True) if 'exp028-gen-assets' not in p]
te = pd.read_parquet(_tp[0]) if _tp else None
for group in ('V', 'P'):
    per = dict(featurise_s=0.0, mist_s=0.0, dlm_s=0.0, key_s=0.0)
    if group == 'V' and te is not None:
        mids = sorted(set(te.molecule_id))[:(MAXMOL or NV)]
        jobs = []
        for mid in mids:
            rows = te[te.molecule_id == mid]
            ok = rows[rows.adduct.isin(MASS)]
            if not len(ok): continue
            r0 = ok.iloc[0]; nm = float(r0.precursor_mz) - MASS[r0.adduct]
            jobs.append((mid, rows, enum_formulas(nm)[:1]))
    else:
        pt = pd.read_parquet(f'{A}/testdata/proxy_test.parquet'); hy = json.load(open(f'{A}/testdata/proxy_hyp.json'))
        jobs = [(m, pt[pt.molecule_id == m], [h['formula'] for h in hy[m]['hyps'][:1]]) for m in list(dict.fromkeys(pt.molecule_id)) if hy.get(m, {}).get('hyps')]
        jobs = jobs[:(MAXMOL or NP)]
    for mid, rows, forms in jobs:
        if time.time() - t00 > BUDGET: summary['errors']['budget'] = f'stopped in group {group}'; break
        if not forms: continue
        try:
            results[group].append(one(mid, rows, forms, per))
        except Exception:
            summary['errors'][f'{group}:{mid}'] = traceback.format_exc()[-400:]
        if len(results[group]) % 4 == 0: print(group, len(results[group]), 'molecules', round(time.time() - t00), 's', flush=True)
    summary[f'per_stage_{group}'] = {k: round(v, 1) for k, v in per.items()}
for g in results:
    secs = np.array([r['secs'] for r in results[g]]) if results[g] else np.array([np.nan])
    rr = [x['secs'] for r in results[g] for x in r['runs']]
    summary[f'{g}_summary'] = {'molecules': len(results[g]), 'mean_s': float(np.nanmean(secs)), 'median_s': float(np.nanmedian(secs)), 'p90_s': float(np.nanpercentile(secs, 90)), 'mean_run_s': float(np.mean(rr)) if rr else None,
                               'runs': len(rr), 'mean_spectra': float(np.mean([r['n_spectra'] for r in results[g]])) if results[g] else None}
summary['total_s'] = round(time.time() - t00, 1)
summary['peak_gpu_gb'] = round(torch.cuda.max_memory_allocated() / 2**30, 2) if DEV == 'cuda' else None
json.dump(dict(summary=summary, results=results), open(f'{OUT}/t4_timing.json', 'w'), indent=1)
print(json.dumps(summary, indent=1))
