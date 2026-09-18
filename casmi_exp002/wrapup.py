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

from numba import njit


ROOT = Path(__file__).resolve().parents[1]
DATA = Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/wrapup')
RUNTIME_CELL_INDICES = (2, 6, 7, 10, 12, 14, 15, 17, 18, 20)


@njit(cache=True)
def _portable_predict_numba(features, baseline, lengths, leaf, feature, threshold,
                            missing, left, right, value):
    """Numerical equivalent of the notebook's flattened portable HGB scorer."""
    result = np.empty(len(features), dtype=np.float64)
    for row in range(len(features)):
        raw = baseline
        start = 0
        for length in lengths:
            node = 0
            while leaf[start + node] == 0:
                absolute = start + node
                observed = features[row, feature[absolute]]
                if not np.isfinite(observed):
                    go_left = missing[absolute] != 0
                else:
                    go_left = observed <= threshold[absolute]
                node = left[absolute] if go_left else right[absolute]
            raw += value[start + node]
            start += length
        result[row] = 1.0 / (1.0 + np.exp(-raw))
    return result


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


def ranker_parity(profile_dir: Path, destination: Path) -> None:
    """Benchmark the measured ranker bottleneck without changing candidates/features."""
    fixtures_path = profile_dir / 'native_fixtures.npz'
    if not fixtures_path.is_file():
        raise FileNotFoundError(f'Profile fixture is missing: {fixtures_path}')
    module, notebook_hash, provenance = native_runtime(destination)
    portable = module._PORTABLE
    arrays = (
        float(module._BASELINE), np.asarray(module._LENGTHS), np.asarray(portable['leaf']),
        np.asarray(portable['feature']), np.asarray(portable['threshold']),
        np.asarray(portable['missing']), np.asarray(portable['left']),
        np.asarray(portable['right']), np.asarray(portable['value']),
    )
    records = np.load(fixtures_path, allow_pickle=True)['records'].tolist()
    if not records:
        raise RuntimeError('Profile fixture has no records')
    # Compile outside the measured interval so warm-up is recorded separately.
    warmup_started = time.perf_counter()
    _portable_predict_numba(np.asarray(records[0]['features'], dtype=np.float64), *arrays)
    warmup_seconds = time.perf_counter() - warmup_started
    details = []
    for record in records:
        features = np.asarray(record['features'], dtype=np.float64)
        started = time.perf_counter()
        baseline = module.portable_predict_proba(features)
        baseline_seconds = time.perf_counter() - started
        started = time.perf_counter()
        accelerated = _portable_predict_numba(features, *arrays)
        accelerated_seconds = time.perf_counter() - started
        baseline_order = np.argsort(-baseline)
        accelerated_order = np.argsort(-accelerated)
        exact_ranks = bool(np.array_equal(baseline_order, accelerated_order))
        max_abs = float(np.max(np.abs(baseline - accelerated), initial=0.0))
        if not exact_ranks or not np.allclose(baseline, accelerated, rtol=1e-6, atol=1e-6):
            raise RuntimeError(f'Portable ranker parity failed for {record["molecule_id"]}: '
                               f'exact_ranks={exact_ranks}, max_abs={max_abs}')
        details.append({
            'molecule_id': record['molecule_id'],
            'candidate_count': int(len(record['keys'])),
            'candidate_membership_exact': True,
            'rank_order_exact': exact_ranks,
            'max_absolute_probability_difference': max_abs,
            'baseline_seconds': baseline_seconds,
            'accelerated_seconds': accelerated_seconds,
        })
    payload = {
        'baseline_notebook_sha256': notebook_hash,
        'cache_provenance': provenance,
        'execution_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'profile_fixture': str(fixtures_path),
        'profile_fixture_sha256': digest(fixtures_path),
        'numba_compile_seconds': warmup_seconds,
        'queries': details,
        'baseline_seconds': sum(x['baseline_seconds'] for x in details),
        'accelerated_seconds': sum(x['accelerated_seconds'] for x in details),
        'max_absolute_probability_difference': max(x['max_absolute_probability_difference'] for x in details),
        'exact_candidate_membership': all(x['candidate_membership_exact'] for x in details),
        'exact_rank_order': all(x['rank_order_exact'] for x in details),
    }
    (destination / 'ranker_parity.json').write_text(json.dumps(payload, indent=2))
    print('RANKER_PARITY_COMPLETE', json.dumps({
        key: payload[key] for key in ('baseline_seconds', 'accelerated_seconds',
                                       'max_absolute_probability_difference',
                                       'exact_candidate_membership', 'exact_rank_order')
    }), flush=True)


def adduct_parity(destination: Path) -> None:
    """Measure the documented local/notebook all-view adduct difference on development."""
    from casmi_exp001.adducts import AdductError, neutral_mass_from_precursor_mz
    from casmi_exp002.run import _query_rows

    exp002_config = yaml.safe_load((ROOT / 'configs/exp002.yaml').read_text())
    module, notebook_hash, provenance = native_runtime(destination)
    rows = _query_rows(exp002_config, {'development'}, primary_only=False)
    groups = {}
    for row in rows:
        groups.setdefault(str(row['identity']), []).append(row)
    aggregates = {
        'development_groups': len(groups),
        'development_views': len(rows),
        'notebook_supported_groups': 0,
        'local_provider_supported_groups': 0,
        'notebook_supported_but_local_provider_drops_group': 0,
        'mixed_notebook_supported_and_unsupported_views': 0,
    }
    for group in groups.values():
        notebook_masses = module.neutral_mass(
            np.asarray([float(row['precursor_mz']) for row in group], dtype=np.float64),
            np.asarray([row['adduct'] for row in group], dtype=object),
        )
        notebook_valid = np.isfinite(notebook_masses)
        local_valid = []
        for row in group:
            try:
                neutral_mass_from_precursor_mz(float(row['precursor_mz']), row['adduct'])
            except (AdductError, TypeError, ValueError):
                local_valid.append(False)
            else:
                local_valid.append(True)
        notebook_supported = bool(notebook_valid.any())
        local_provider_supported = all(local_valid)
        aggregates['notebook_supported_groups'] += notebook_supported
        aggregates['local_provider_supported_groups'] += local_provider_supported
        aggregates['notebook_supported_but_local_provider_drops_group'] += notebook_supported and not local_provider_supported
        aggregates['mixed_notebook_supported_and_unsupported_views'] += notebook_valid.any() and not notebook_valid.all()

    manifest = json.loads((ROOT / 'manifests/data_manifest.json').read_text())
    test_record = manifest_record(manifest, 'dummy_test_interface_only')
    test = module.pq.read_table(test_record['path'], columns=['adduct', 'instrument_type'])
    test_pairs = {}
    for row in test.to_pylist():
        key = (str(row['adduct']), str(row['instrument_type']))
        test_pairs[key] = test_pairs.get(key, 0) + 1
    payload = {
        'baseline_notebook_sha256': notebook_hash,
        'cache_provenance': provenance,
        'execution_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'cohort': 'development',
        'aggregates': {key: int(value) for key, value in aggregates.items()},
        'dummy_test_adduct_instrument_counts': [
            {'adduct': adduct, 'instrument_type': instrument, 'rows': count}
            for (adduct, instrument), count in sorted(test_pairs.items())
        ],
    }
    (destination / 'adduct_parity.json').write_text(json.dumps(payload, indent=2))
    print('ADDUCT_PARITY_COMPLETE', json.dumps(payload['aggregates']), flush=True)


def prepare_accelerated_notebook() -> Path:
    """Create a private, separately named v7-derived acceleration notebook."""
    source = ROOT / 'kaggle_submission_exp002'
    destination = ROOT / 'kaggle_submission_exp002_wrapup_compiled'
    if destination.exists():
        raise RuntimeError(f'Wrap-up notebook directory already exists: {destination}')
    notebook = json.loads((source / 'exp002_p1_trained_ranker.ipynb').read_text())
    cell = ''.join(notebook['cells'][20]['source'])
    marker = 'def portable_predict_proba(X):'
    prefix, found, _ = cell.partition(marker)
    if not found:
        raise RuntimeError('Could not locate the portable scorer in the v7 notebook')
    scorer = '''from numba import njit
@njit(cache=True)
def _portable_predict_numba(X, baseline, lengths, leaf, feature, threshold, missing, left, right, value):
    out = np.empty(len(X), dtype=np.float64)
    for row in range(len(X)):
        raw = baseline; start = 0
        for length in lengths:
            node = 0
            while leaf[start + node] == 0:
                absolute = start + node; observed = X[row, feature[absolute]]
                if not np.isfinite(observed): go_left = missing[absolute] != 0
                else: go_left = observed <= threshold[absolute]
                node = left[absolute] if go_left else right[absolute]
            raw += value[start + node]; start += length
        out[row] = 1.0 / (1.0 + np.exp(-raw))
    return out
def portable_predict_proba(X):
    return _portable_predict_numba(np.asarray(X, dtype=np.float64), _BASELINE, _LENGTHS,
                                   _PORTABLE['leaf'], _PORTABLE['feature'], _PORTABLE['threshold'],
                                   _PORTABLE['missing'], _PORTABLE['left'], _PORTABLE['right'], _PORTABLE['value'])
print('loaded exact frozen EXP002 model; compiled portable 25-feature predictor ready')
'''
    notebook['cells'][20]['source'] = (prefix + scorer).splitlines(keepends=True)
    notebook['cells'][0]['source'] = (
        '# EXP002 wrap-up — compiled frozen P1 reranker\n\n'
        'Private, preregistered output-preserving acceleration of v7. Model bytes, features, '
        'candidates, and rank semantics are unchanged; the portable tree traversal is compiled.\n'
    ).splitlines(keepends=True)
    notebook.setdefault('metadata', {})['exp002_wrapup'] = {
        'comparator_notebook': 'menoobedrosian/exp002-p1-frozen-trained-reranker/7',
        'intervention': 'Numba compilation of the portable HGB traversal only',
        'local_64_query_rank_parity': 'exact; max probability difference 1.3877787807814457e-17',
        'selected_model_sha256': '965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97',
    }
    destination.mkdir()
    (destination / 'exp002_wrapup_compiled_reranker.ipynb').write_text(json.dumps(notebook, indent=1))
    metadata = json.loads((source / 'kernel-metadata.json').read_text())
    metadata.update({
        'id': 'menoobedrosian/exp002-wrapup-compiled-ranker',
        'title': 'EXP002 Wrap-up Compiled Frozen Reranker',
        'code_file': 'exp002_wrapup_compiled_reranker.ipynb',
        'enable_gpu': True,
        'machine_shape': 'NvidiaTeslaT4',
    })
    (destination / 'kernel-metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
    return destination


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', choices=['adduct-parity', 'compile', 'fixture', 'prepare-notebook', 'profile', 'ranker-parity'], required=True)
    parser.add_argument('--profile-dir', type=Path)
    args = parser.parse_args()
    if args.stage in {'adduct-parity', 'fixture', 'profile', 'ranker-parity'} and not os.environ.get('SLURM_JOB_ID'):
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
    elif args.stage == 'profile':
        profile(config, destination)
    elif args.stage == 'fixture':
        fixture_config = {**config, 'profile_query_count': int(config['fixture_query_count'])}
        profile(fixture_config, destination)
    elif args.stage == 'adduct-parity':
        adduct_parity(destination)
    elif args.stage == 'prepare-notebook':
        notebook = prepare_accelerated_notebook()
        print(f'PREPARE_NOTEBOOK_COMPLETE {notebook}', flush=True)
    else:
        if args.profile_dir is None:
            raise RuntimeError('--profile-dir is required for ranker-parity')
        ranker_parity(args.profile_dir, destination)


if __name__ == '__main__':
    main()
