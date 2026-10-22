# EXP023: run the generation stage (stage/gen_stage.py, variants V2 and V4) on a Kaggle T4 for 24 dev molecules (truth deleted from the engine lists): Python 3.13 / RDKit 2026.3.3 compatibility and real per-molecule timings (private kernel; not a submission).
import glob, hashlib, json, os, shutil, subprocess, sys, time
t00 = time.time()
def find_dir(name):
    hits = sorted(set(p for p in glob.glob(f'/kaggle/input/**/{name}', recursive=True) if os.path.isdir(p)), key=len)
    return hits[0] if hits else None
def find_file(pat):
    hits = sorted(glob.glob(f'/kaggle/input/**/{pat}', recursive=True), key=len)
    return hits[0] if hits else None
UNIV = find_dir('exp020-universe-v1'); RUNNER = find_dir('exp020-mirror-v2'); ST = find_dir('exp023-stage-test'); GENA = find_dir('exp023-gen-assets')
V3CODE = os.path.dirname(os.path.dirname(find_file('casmi26-v3-models/**/casmi/engine.py') or find_file('casmi/engine.py')))
V3MOD = os.path.dirname(find_file('ranker_0.pkl')); POOL = os.path.dirname(find_file('pool_meta.parquet'))
WHEELS = os.path.dirname(find_file('casmi26-iceberg/**/*.whl.ice') or find_file('*.whl.ice'))
print('UNIV', UNIV, '| RUNNER', RUNNER, '| ST', ST, '| GENA', GENA, '| V3CODE', V3CODE, '| POOL', POOL, '| cpus', len(os.sched_getaffinity(0)), flush=True)
os.system('nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; free -g | head -2')
# RDKit 2026.3.3 for the main env (as the notebook's cell 2) and the isolated forward site (rdkit 2025.3.6 cp313) for the runner
tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
whl = [w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in os.path.basename(w) and '2026' in os.path.basename(w)]
assert len(whl) == 1, whl
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whl[0]], capture_output=True, text=True); print(r.stdout[-300:], r.stderr[-300:])
import rdkit; print('rdkit', rdkit.__version__); assert rdkit.__version__ == '2026.03.3'
def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()
SITE = '/tmp/ice_site'
name = 'rdkit-2025.3.6-cp313-cp313-manylinux_2_28_x86_64.whl'; expected = '8bb52f5fc9f1a93817264dffc0ac8b20cea71091f9b8a253ebd288aeae26032f'
cands = glob.glob('/kaggle/input/**/' + name, recursive=True); m = [p for p in cands if sha256(p) == expected]; assert len(m) == 1, (cands, m)
shutil.rmtree(SITE, ignore_errors=True); tmp = os.path.join(SITE, '.wheels'); os.makedirs(tmp, exist_ok=True)
orig = sorted(glob.glob(os.path.join(WHEELS, '*.whl.ice')) + glob.glob(os.path.join(WHEELS, '*.whl'))); inst = []
for src in orig:
    if os.path.basename(src).startswith('rdkit-'): continue
    dst = os.path.join(tmp, os.path.basename(src)[:-4] if src.endswith('.ice') else os.path.basename(src)); shutil.copyfile(src, dst); inst.append(dst)
dst = os.path.join(tmp, name); shutil.copyfile(m[0], dst); inst.append(dst)
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--no-compile', '--disable-pip-version-check', '--upgrade', '--target', SITE] + inst, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
assert r.returncode == 0, r.stdout[-1500:]
shutil.rmtree(tmp, ignore_errors=True); open(os.path.join(SITE, '.ice_site_ok'), 'w').write('\n'.join(os.path.basename(p) for p in orig))
print('site ready', f'{time.time()-t00:.0f}s', flush=True)
os.makedirs('/kaggle/working', exist_ok=True)
GLAC = find_file('casmi26-glacier/**/glacier.pt')
SETTINGS = json.loads(open(os.path.join(ST, 'settings.json')).read())
results = {}
for variant in ('V2', 'V4'):
    out = f'/tmp/gen_{variant}'
    os.makedirs(out, exist_ok=True)
    cfg = dict(SETTINGS['common'], **SETTINGS.get(variant, {}))
    cfg.update(variant=variant, test=os.path.join(ST, 'test24.parquet'), dump=os.path.join(ST, 'dump24.pkl'), universe=UNIV, keys_sorted=os.path.join(GENA, 'keys_sorted.npy'), np_model=os.path.join(GENA, 'np_model'),
               edit_prior=os.path.join(GENA, 'edit_prior.json'), formula_model=os.path.join(GENA, 'formula_model.json'), fp_bits=os.path.join(POOL, 'fp_bits.npy'), v3code=V3CODE, v3models=V3MOD,
               probe_core=os.path.join(ST, 'probe_core2.py'), runner_pkg=RUNNER, site=SITE, wheels=WHEELS, glacier_ckpt=GLAC, out=out, workers=max(1, len(os.sched_getaffinity(0)) - 1), device='cuda', max_molecules=0, record_pool=False)
    json.dump(cfg, open(f'{out}/cfg.json', 'w'))
    t0 = time.time()
    r = subprocess.run([sys.executable, os.path.join(ST, 'gen_stage.py'), f'{out}/cfg.json'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, PYTHONPATH=ST))
    print(variant, 'stage wall', round(time.time() - t0, 1), 's returncode', r.returncode, flush=True); print(r.stdout[-2500:])
    rec = json.load(open(f'{out}/gen_receipt.json')); print(json.dumps({k: rec.get(k) for k in ('molecules', 'pooled', 'scored', 'failed_open', 'errors', 'phases', 'total_s', 'fatal', 'stopped_by_budget', 'ga')}, indent=1)[:2500])
    results[variant] = {'wall_s': round(time.time() - t0, 1), 'receipt': rec}
    shutil.copyfile(f'{out}/gen_receipt.json', f'/kaggle/working/gen_receipt_{variant}.json')
    if os.path.exists(f'{out}/gen_lists.json'): shutil.copyfile(f'{out}/gen_lists.json', f'/kaggle/working/gen_lists_{variant}.json')
json.dump(dict(total_s=round(time.time() - t00, 1), python=sys.version, cpus=len(os.sched_getaffinity(0)), results={k: {'wall_s': v['wall_s'], 'phases': v['receipt'].get('phases'), 'pooled': v['receipt'].get('pooled')} for k, v in results.items()}), open('/kaggle/working/stage_test_summary.json', 'w'))
print('done', round(time.time() - t00), 's')
