# EXP020 D: throughput and parity of the Mirror runner v1 vs v2 on a Kaggle T4 (private benchmark kernel; not a competition submission).
import glob, json, os, subprocess, sys, time

def find(pattern):
    hits = sorted(glob.glob(f'/kaggle/input/**/{pattern}', recursive=True), key=len)
    return hits[0] if hits else None

t00 = time.time()
V1 = os.path.dirname(find('exp017-mirror-v1/**/gl_runner.py') or find('gl_runner.py'))
v2c = [p for p in glob.glob('/kaggle/input/**/gl_runner.py', recursive=True) if 'exp020' in p]
V2 = os.path.dirname(v2c[0]) if v2c else None
V1c = [p for p in glob.glob('/kaggle/input/**/gl_runner.py', recursive=True) if 'exp017-mirror' in p]
V1 = os.path.dirname(V1c[0]) if V1c else V1
WHEELS = os.path.dirname(find('casmi26-iceberg/**/*.whl.ice') or find('*.whl.ice'))
ITEMS = find('exp020_bench_items.json')
print('V1', V1, '| V2', V2, '| wheels', WHEELS, '| items', ITEMS, '| cpus', os.cpu_count(), flush=True)
os.system('nvidia-smi --query-gpu=name,memory.total --format=csv,noheader')
items = json.load(open(ITEMS))
n_jobs_est = sum(len(i['cands']) for i in items)
print('items', len(items), 'candidate x spectrum pairs', n_jobs_est, flush=True)
SITE = '/tmp/ice_site'
res_all = []

def sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()

def prepare_site():
    # as the R notebook (cell 7): Kaggle's base interpreter is CPython 3.13 -> the forward site needs the cp313 RDKit 2025.03.6 wheel
    import shutil
    if sys.version_info[:2] != (3, 13):
        return {'status': 'not_required', 'python': '%d.%d' % sys.version_info[:2]}
    name = 'rdkit-2025.3.6-cp313-cp313-manylinux_2_28_x86_64.whl'
    expected = '8bb52f5fc9f1a93817264dffc0ac8b20cea71091f9b8a253ebd288aeae26032f'
    cands = glob.glob('/kaggle/input/**/' + name, recursive=True)
    matches = [p for p in cands if sha256(p) == expected]
    assert len(matches) == 1, (cands, matches)
    shutil.rmtree(SITE, ignore_errors=True)
    tmp = os.path.join(SITE, '.wheels'); os.makedirs(tmp, exist_ok=True)
    orig = sorted(glob.glob(os.path.join(WHEELS, '*.whl.ice')) + glob.glob(os.path.join(WHEELS, '*.whl')))
    inst = []
    for src in orig:
        if os.path.basename(src).startswith('rdkit-'):
            continue
        dst = os.path.join(tmp, os.path.basename(src)[:-4] if src.endswith('.ice') else os.path.basename(src))
        shutil.copyfile(src, dst); inst.append(dst)
    dst = os.path.join(tmp, name); shutil.copyfile(matches[0], dst); inst.append(dst)
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--no-compile', '--disable-pip-version-check', '--upgrade', '--target', SITE] + inst,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert r.returncode == 0, r.stdout[-2000:]
    shutil.rmtree(tmp, ignore_errors=True)
    open(os.path.join(SITE, '.ice_site_ok'), 'w').write('\n'.join(os.path.basename(p) for p in orig))
    return {'status': 'ok', 'python': '3.13', 'wheel': name}

print('site', prepare_site(), flush=True)

def run(label, pkg, extra):
    out = f'/tmp/out_{label}.json'
    inp = '/tmp/in.json'
    if not os.path.exists(inp):
        json.dump(items, open(inp, 'w'))
    cmd = [sys.executable, os.path.join(pkg, 'gl_runner.py'), pkg, inp, out, '--device', 'cuda', '--site', SITE, '--wheels', WHEELS, '--adducts', 'trained', '--quiet'] + extra
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    wall = time.time() - t0
    meta = json.load(open(out + '.meta.json')) if os.path.exists(out + '.meta.json') else {}
    rec = dict(label=label, wall_s=round(wall, 1), status=meta.get('status'), n_pred=meta.get('n_pred'), n_scored=meta.get('n_scored'),
               jobs_per_s=round((meta.get('n_pred') or 0) / wall, 1), **{k: meta.get(k) for k in ('t_pred', 't_feat', 't_gpu', 't_post', 't_wait_features', 't_load', 'workers', 'bs', 'amp', 'torch', 'rdkit')})
    if meta.get('status') != 'ok':
        rec['tail'] = r.stdout[-1500:]
    print(json.dumps(rec), flush=True)
    res_all.append(rec)
    return out

def parity(a, b):
    import numpy as np
    A, B = json.load(open(a)), json.load(open(b))
    x, y = [], []
    for mid, row in A.items():
        for s, v in row.items():
            w = B.get(mid, {}).get(s)
            if v is not None and w is not None:
                x.append(v); y.append(w)
    x, y = np.array(x), np.array(y); d = np.abs(x - y)
    return dict(n=len(x), max_abs=float(d.max()), mean_abs=float(d.mean()), corr=float(np.corrcoef(x, y)[0, 1]))

ref = run('v1', V1, [])
for label, extra in (('v2_w2_bs32', ['--workers', '2', '--bs', '32']), ('v2_w4_bs32', ['--workers', '4', '--bs', '32']), ('v2_w4_bs64', ['--workers', '4', '--bs', '64']),
                     ('v2_w4_bs64_fp16', ['--workers', '4', '--bs', '64', '--amp', 'fp16'])):
    out = run(label, V2, extra)
    res_all[-1]['parity_vs_v1'] = parity(ref, out)
    print('parity', label, res_all[-1]['parity_vs_v1'], flush=True)
res_all.append(dict(total_s=round(time.time() - t00, 1), cpus=os.cpu_count()))
json.dump(res_all, open('/kaggle/working/exp020_t4_bench.json', 'w'), indent=1)
print('done', round(time.time() - t00), 's')
