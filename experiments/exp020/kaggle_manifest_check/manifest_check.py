# EXP020: do the mounted EXP020 datasets pass the notebook's M1 manifest verification (sizes, small-file hashes, manifest hashes)? CPU kernel, no GPU.
import glob, hashlib, json, os, sys
def find_dir(name):
    hits = sorted(set(p for p in glob.glob(f'/kaggle/input/**/{name}', recursive=True) if os.path.isdir(p)), key=len)
    return hits
def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()
EXPECT = {'exp020-universe-v1': '22609aa0c2711ed78ffb121171a58ed4c233795cd77ca0f3c42ca7823b78a895', 'exp020-mirror-v2': '0f6dc57f2760c43b782ef6f8414b7c20421e40a9010a9ba3e7e86767dfa8c16b'}
res = {}
for name, want in EXPECT.items():
    hits = find_dir(name); print(name, hits, flush=True)
    assert len(hits) == 1, hits
    root = hits[0]; got = sha256(os.path.join(root, 'MANIFEST.json')); ok = got == want
    bad = []
    for rel, exp in json.load(open(os.path.join(root, 'MANIFEST.json')))['files'].items():
        if rel == 'dataset-metadata.json': continue
        p = os.path.join(root, rel)
        if not os.path.isfile(p) or os.path.getsize(p) != exp['bytes']: bad.append(('size', rel)); continue
        if os.path.getsize(p) < (1 << 28) and sha256(p) != exp['sha256']: bad.append(('hash', rel))
    res[name] = dict(manifest_sha_ok=ok, manifest_sha=got, bad=bad)
    print(name, res[name], flush=True)
os.makedirs('/kaggle/working', exist_ok=True); json.dump(res, open('/kaggle/working/manifest_check.json', 'w'), indent=1)
print('ALL OK' if all(v['manifest_sha_ok'] and not v['bad'] for v in res.values()) else 'MISMATCH')
