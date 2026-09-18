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


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def native_runtime(destination):
    """Extract executable definitions, never notebook fitting or output cells."""
    config = yaml.safe_load((ROOT / 'configs/exp002_wrapup.yaml').read_text())
    raw = subprocess.check_output(['git', 'show', f"{config['baseline_commit']}:{config['baseline_notebook']}"], cwd=ROOT)
    notebook = json.loads(raw)
    manifest = json.loads((ROOT / 'manifests/data_manifest.json').read_text())
    train = next(Path(r['path']) for r in manifest['records'] if r.get('role') == 'official_labeled_training')
    base = ROOT / 'data/external/public_analogue/2026-09-17'
    paths = {p.name: str(p.resolve()) for p in (base / 'coconut_candidates').iterdir() if p.is_file()}
    model = json.loads((ROOT / 'manifests/exp002/selection.json').read_text())['selected_model']
    paths['full_hard_negative.joblib'] = model['path']
    header = ('import os, glob, time, pickle, math\n'
              'import numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow as pa\n'
              f'TRAIN={str(train)!r}\nTEST={str(train.parent / "test.parquet")!r}\n'
              f'_PATHS={paths!r}\ndef find(name): return _PATHS[name]\n'
              'HAVE_RDKIT=True\nT0=time.time()\n')
    cells = []
    for index in [2, 6, 7, 10, 12, 14, 15, 16, 17, 18, 20]:
        source = ''.join(notebook['cells'][index]['source'])
        if index == 18:
            source = source.replace("sorted(glob.glob('/kaggle/input/**/fp_model_*.pt', recursive=True))",
                                    repr([str((base / 'fp_model/fp_model_s2.pt').resolve())]))
        cells.append(source)
    path = destination / 'native_runtime.py'
    path.write_text(header + '\n\n'.join(cells))
    spec = importlib.util.spec_from_file_location('exp002_native_runtime', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, hashlib.sha256(raw).hexdigest()


def profile(config, destination):
    import pickle
    import torch
    from numba import set_num_threads
    workers = config['cpu_workers']
    torch.set_num_threads(workers)
    set_num_threads(workers)
    module, notebook_hash = native_runtime(destination)
    setup = {}
    start = time.perf_counter()
    module.load_model()
    setup['encoder_load'] = time.perf_counter() - start
    cache = DATA / ('native_pool_' + notebook_hash[:16] + '.pkl')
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
    payload = {'baseline_notebook_sha256': notebook_hash, 'execution_commit': subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip(),
               'slurm_job_id': os.environ['SLURM_JOB_ID'], 'device': module._MODEL[1],
               'cpu_workers': workers, 'setup_seconds': setup, 'queries': details,
               'stage_seconds': {k: sum(x['seconds'][k] for x in details) for k in details[0]['seconds']},
               'fixture_sha256': digest(destination / 'native_fixtures.npz')}
    (destination / 'profile.json').write_text(json.dumps(payload, indent=2))
    print('PROFILE_COMPLETE', json.dumps(payload['stage_seconds']), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', choices=['profile'], required=True)
    args = parser.parse_args()
    if not os.environ.get('SLURM_JOB_ID'):
        raise RuntimeError('Run this engineering workload in a Slurm allocation')
    config = yaml.safe_load((ROOT / 'configs/exp002_wrapup.yaml').read_text())
    destination = DATA / f"{args.stage}-{os.environ['SLURM_JOB_ID']}"
    destination.mkdir(parents=True, exist_ok=False)
    profile(config, destination)


if __name__ == '__main__':
    main()
