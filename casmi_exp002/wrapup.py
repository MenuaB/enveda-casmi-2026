"""Engineering checks against the immutable EXP002 v7 notebook.

Runs only under an explicit Slurm allocation. Dummy queries exercise inference;
their scores are never used as accuracy evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import yaml


ROOT = Path(__file__).resolve().parents[1]
DATA = Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/wrapup')
RUNTIME_CELL_INDICES = (2, 6, 7, 10, 12, 14, 15, 17, 18, 20)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def manifest_record(manifest, role):
    records = [record for record in manifest['records'] if record.get('role') == role]
    if len(records) != 1:
        raise RuntimeError(f'Expected exactly one {role!r} record, found {len(records)}')
    record = records[0]
    path = Path(record['path'])
    if not path.is_file():
        raise FileNotFoundError(f'{role} path is missing: {path}')
    return record


def runtime_provenance(notebook_hash, manifest, paths):
    """Inputs that make a cached candidate pool reusable."""
    train = manifest_record(manifest, 'official_labeled_training')
    payload = {
        'baseline_notebook_sha256': notebook_hash,
        'train_release_sha256': train['sha256'],
        'catalog_sha256': {
            name: digest(path)
            for name, path in sorted(paths.items())
            if name in {'coco_fp.npy', 'coco_mass.npy', 'coco_meta.pkl', 'fp_bits.npy'}
        },
        'environment_freeze_sha256': digest(ROOT / 'manifests/analogue_environment_freeze.txt'),
    }
    payload['cache_key'] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()
    ).hexdigest()
    return payload


def native_runtime(destination):
    """Extract executable definitions, never notebook fitting or output cells."""
    config = yaml.safe_load((ROOT / 'configs/exp002_wrapup.yaml').read_text())
    raw = subprocess.check_output(['git', 'show', f"{config['baseline_commit']}:{config['baseline_notebook']}"], cwd=ROOT)
    notebook = json.loads(raw)
    manifest = json.loads((ROOT / 'manifests/data_manifest.json').read_text())
    train = Path(manifest_record(manifest, 'official_labeled_training')['path'])
    test = Path(manifest_record(manifest, 'dummy_test_interface_only')['path'])
    base = ROOT / 'data/external/public_analogue/2026-09-17'
    paths = {p.name: str(p.resolve()) for p in (base / 'coconut_candidates').iterdir() if p.is_file()}
    model = json.loads((ROOT / 'manifests/exp002/selection.json').read_text())['selected_model']
    paths['full_hard_negative.joblib'] = model['path']
    header = ('import os, glob, time, pickle, math\n'
              'import numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow as pa\n'
              f'TRAIN={str(train)!r}\nTEST={str(test)!r}\n'
              f'_PATHS={paths!r}\ndef find(name): return _PATHS[name]\n'
              'HAVE_RDKIT=True\nT0=time.time()\n')
    cells = []
    for index in RUNTIME_CELL_INDICES:
        if notebook['cells'][index]['cell_type'] != 'code':
            raise RuntimeError(f'Notebook cell {index} must be code, got {notebook["cells"][index]["cell_type"]}')
        source = ''.join(notebook['cells'][index]['source'])
        if index == 18:
            source = source.replace("sorted(glob.glob('/kaggle/input/**/fp_model_*.pt', recursive=True))",
                                    repr([str((base / 'fp_model/fp_model_s2.pt').resolve())]))
        cells.append(source)
    path = destination / 'native_runtime.py'
    path.write_text(header + '\n\n'.join(cells))
    compile(path.read_text(), str(path), 'exec')
    spec = importlib.util.spec_from_file_location('exp002_native_runtime', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    notebook_hash = hashlib.sha256(raw).hexdigest()
    return module, notebook_hash, runtime_provenance(notebook_hash, manifest, paths)


def profile(config, destination):
    import pickle
    import torch
    from numba import set_num_threads
    workers = config['cpu_workers']
    torch.set_num_threads(workers)
    set_num_threads(workers)
    module, notebook_hash, provenance = native_runtime(destination)
    setup = {}
    start = time.perf_counter()
    module.load_model()
    setup['encoder_load'] = time.perf_counter() - start
    cache = DATA / ('native_pool_' + provenance['cache_key'][:16] + '.pkl')
    start = time.perf_counter()
    if cache.exists():
        pool = object.__new__(module.Pool)
        pool.__dict__.update(pickle.loads(cache.read_bytes()))
    else:
        pool = module.build_pool()
        temporary = cache.with_suffix('.partial')
        with temporary.open('wb') as f:
            pickle.dump(pool.__dict__, f, protocol=5)
        temporary.replace(cache)
    setup['pool_load_or_build'] = time.perf_counter() - start
    start = time.perf_counter()
    library = module.load_library(module.TRAIN)
    reps = module.build_rep(library)
    setup['reference_load'] = time.perf_counter() - start
    test = module.pq.read_table(module.TEST).to_pandas()
    test['nm'] = module.neutral_mass(test.precursor_mz.values.astype(np.float64), test.adduct.values)
    groups = sorted(test.groupby('molecule_id'), key=lambda p: hashlib.sha256(f"{config['seed']}:{p[0]}".encode()).digest())[:config['profile_query_count']]
    print('PROFILE_SETUP', json.dumps(setup), flush=True)
    details = []
    fixtures = []
    for mid, sub in groups:
        timings = {}
        target = float(np.median(sub.nm.values[np.isfinite(sub.nm.values)]))
        specs = [(r.ms2_mzs, r.ms2_normalized_intensities) for r in sub.itertuples()]
        start = time.perf_counter()
        direct = module.lib_sim(library, specs, target)
        timings['direct'] = time.perf_counter() - start
        start = time.perf_counter()
        analogues = module.analog_sim(library, specs, target, *reps)
        timings['analogue'] = time.perf_counter() - start
        candidates = pool.window(target, module.CFG.PPM_WIN)
        if not len(candidates): candidates = pool.window(target, module.CFG.PPM_FALLBACK)
        if not len(candidates): raise RuntimeError('Engineering fixture unexpectedly has no candidates')
        bits = pool.fps(candidates)
        direct_values = np.array([direct.get(pool.keys[c], 0.) for c in candidates], np.float32)
        analogues = [(pool.k2i[k], s) for k, s in analogues if k in pool.k2i]
        analogue_bits = pool.fps(np.array([i for i, _ in analogues])) if analogues else None
        similarity = np.array([s for _, s in analogues], np.float32)
        mode = float(np.mean([1. if m == 'positive' else -1. for m in sub.ionization_mode]))
        start = time.perf_counter()
        fragments = module.frag_scores(pool.smiles[candidates], specs, mode, workers=workers)
        timings['fragment'] = time.perf_counter() - start
        start = time.perf_counter()
        logits = module.model_logits(sub)
        timings['encoder'] = time.perf_counter() - start
        start = time.perf_counter()
        features = module.rank_features(bits, direct_values, analogue_bits, similarity, logits, fragments)
        timings['features'] = time.perf_counter() - start
        start = time.perf_counter()
        probabilities = module.portable_predict_proba(features)
        timings['ranker'] = time.perf_counter() - start
        order = np.argsort(-probabilities)[:25]
        entry = {'molecule_id': mid, 'views': len(sub), 'candidates': len(candidates), 'seconds': timings}
        details.append(entry)
        fixtures.append({'molecule_id': mid, 'bits': bits, 'direct': direct_values,
                         'analogue_bits': analogue_bits, 'similarity': similarity,
                         'logits': logits, 'fragments': fragments, 'features': features,
                         'probabilities': probabilities, 'keys': pool.keys[candidates],
                         'ranked_smiles': pool.smiles[candidates][order]})
        print('PROFILE_QUERY', json.dumps(entry), flush=True)
        (destination / 'profile.partial.json').write_text(json.dumps(details, indent=2))
    np.savez_compressed(destination / 'native_fixtures.npz', records=np.array(fixtures, dtype=object))
    payload = {'baseline_notebook_sha256': notebook_hash, 'cache_provenance': provenance,
               'execution_commit': subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip(),
               'slurm_job_id': os.environ['SLURM_JOB_ID'], 'device': module._MODEL[1],
               'cpu_workers': workers, 'setup_seconds': setup, 'queries': details,
               'stage_seconds': {k: sum(x['seconds'][k] for x in details) for k in details[0]['seconds']},
               'fixture_sha256': digest(destination / 'native_fixtures.npz')}
    (destination / 'profile.json').write_text(json.dumps(payload, indent=2))
    print('PROFILE_COMPLETE', json.dumps(payload['stage_seconds']), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', choices=['compile', 'profile'], required=True)
    args = parser.parse_args()
    if args.stage == 'profile' and not os.environ.get('SLURM_JOB_ID'):
        raise RuntimeError('Run this engineering workload in a Slurm allocation')
    config = yaml.safe_load((ROOT / 'configs/exp002_wrapup.yaml').read_text())
    suffix = os.environ.get('SLURM_JOB_ID', f'local-{os.getpid()}')
    destination = DATA / f"{args.stage}-{suffix}"
    destination.mkdir(parents=True, exist_ok=False)
    if args.stage == 'compile':
        _, notebook_hash, provenance = native_runtime(destination)
        (destination / 'compile.json').write_text(json.dumps({
            'baseline_notebook_sha256': notebook_hash,
            'cache_provenance': provenance,
            'execution_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        }, indent=2))
        print(f'COMPILE_COMPLETE {destination}', flush=True)
    else:
        profile(config, destination)


if __name__ == '__main__':
    main()
