#!/usr/bin/env python3
"""Build the private EXP003 notebook and its private deployment-asset dataset.

The generated notebook is deliberately non-submitting.  A separate parity record
is required before a Kaggle push so that notebook edits cannot silently replace
the frozen local shared path.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import shutil
from pathlib import Path

import joblib
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_SOURCE = ROOT / "kaggle_submission_exp002_wrapup_compiled" / "exp002_wrapup_compiled_reranker.ipynb"
NOTEBOOK_DESTINATION = ROOT / "kaggle_submission_exp003"
ASSET_DESTINATION = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003/kaggle_private_deployment_assets")
P0 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/processed/analogue-p0-fp-13cc8a9da01b10a4da1ebc83")
SNAPSHOT = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/processed/audit-9423f90ec08b941a-e3ea00987d0c19b9/p0_source_snapshot.parquet")
ROW_METADATA = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/processed/audit-9423f90ec08b941a-e3ea00987d0c19b9/row_metadata.parquet")
FROZEN_MODEL_DIR = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/models")
AUTHOR_MODEL = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/models/author_derived.joblib")
SHARED = ROOT / "casmi_exp003" / "shared.py"
SHARED_SHA256 = hashlib.sha256(SHARED.read_bytes()).hexdigest()
RUNTIME_SOURCE_FILES = (
    "casmi_exp001/__init__.py", "casmi_exp001/adducts.py",
    "casmi_exp002/__init__.py", "casmi_exp002/spectral.py", "casmi_exp002/fragment.py",
    "casmi_exp002/v2_features.py", "casmi_exp002/reference.py",
    "casmi_exp003/__init__.py", "casmi_exp003/shared.py", "casmi_exp003/reference.py", "casmi_exp003/provider.py",
)


def _link_or_copy(source: Path, destination: Path) -> None:
    if destination.exists():
        if hashlib.sha256(destination.read_bytes()).hexdigest() == hashlib.sha256(source.read_bytes()).hexdigest():
            return
        destination.unlink()
    try:
        os.link(source, destination)
    except OSError:
        shutil.copy2(source, destination)


def _code(source: str) -> list[str]:
    return [line + "\n" for line in source.splitlines()]


def _portable_model_cell(model_path: Path, expected_hash: str, arm: str) -> str:
    """Export one frozen HGB model into the notebook's version-independent scorer.

    Kaggle's scikit-learn version need not deserialize our locally frozen model.
    The portable arrays preserve its fitted tree nodes exactly, and must therefore
    be regenerated per arm rather than inherited from the H2 notebook.
    """
    fitted = joblib.load(model_path)
    trees = [iteration[0].nodes for iteration in fitted._predictors]
    if any(np.any(tree["is_categorical"]) for tree in trees):
        raise ValueError(f"{arm}: portable HGB export only supports numeric trees")
    lengths = np.asarray([len(tree) for tree in trees], dtype=np.int16)
    nodes = np.concatenate(trees)
    portable = io.BytesIO()
    np.savez_compressed(
        portable,
        baseline=np.asarray(fitted._baseline_prediction, dtype=np.float64),
        lengths=lengths,
        value=nodes["value"],
        feature=nodes["feature_idx"].astype(np.int8),
        threshold=nodes["num_threshold"],
        missing=nodes["missing_go_to_left"],
        left=nodes["left"].astype(np.uint8),
        right=nodes["right"].astype(np.uint8),
        leaf=nodes["is_leaf"],
    )
    portable_b64 = base64.b64encode(portable.getvalue()).decode("ascii")
    return f'''# EXP003: hash-checked frozen {arm} model, exported to a portable HGB scorer.
import base64, hashlib, io
MODEL_PATH = find('{model_path.name}')
with open(MODEL_PATH, 'rb') as _h: assert hashlib.sha256(_h.read()).hexdigest() == '{expected_hash}'
_PORTABLE = np.load(io.BytesIO(base64.b64decode({portable_b64!r})))
_BASELINE = float(_PORTABLE['baseline'].ravel()[0]); _LENGTHS = _PORTABLE['lengths']; NFEAT = 25
from numba import njit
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
print('loaded exact frozen EXP003 {arm} model; compiled portable 25-feature predictor ready')
'''


def _build_runtime_source_asset() -> Path:
    """Attach the exact label-free feature/provider implementation for Kaggle parity."""
    code_root = ASSET_DESTINATION / "exp003_runtime_code"
    hashes: dict[str, str] = {}
    for relative in RUNTIME_SOURCE_FILES:
        source = ROOT / relative
        destination = code_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        _link_or_copy(source, destination)
        hashes[relative] = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest_path = ASSET_DESTINATION / "exp003_runtime_code_manifest.json"
    manifest_path.write_text(json.dumps({"files": hashes}, indent=2, sort_keys=True) + "\n")
    archive = ASSET_DESTINATION / "exp003_runtime_code.zip"
    if archive.exists():
        archive.unlink()
    shutil.make_archive(str(archive.with_suffix("")), "zip", root_dir=ASSET_DESTINATION, base_dir="exp003_runtime_code")
    return manifest_path


def _portable_overrides() -> str:
    return r'''
# EXP003 shared deployment semantics. The source module is attached and hash-checked
# above; this notebook implementation is exercised by fixture parity before push.
def _exp003_polarity(value):
    value = str(value or '').strip().lower()
    return value if value in {'positive', 'negative'} else None

def exp003_usable_views(sub):
    kept = []
    for position, row in enumerate(sub.itertuples()):
        try:
            neutral = neutral_mass(np.asarray([float(row.precursor_mz)]), np.asarray([row.adduct], dtype=object))[0]
        except (TypeError, ValueError):
            continue
        mz = np.asarray(row.ms2_mzs, dtype=np.float32)
        intensity = np.nan_to_num(np.asarray(row.ms2_normalized_intensities, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
        polarity = _exp003_polarity(row.ionization_mode)
        if row.adduct not in ADDUCTS or not np.isfinite(neutral) or polarity is None:
            continue
        if mz.ndim != 1 or intensity.ndim != 1 or len(mz) != len(intensity) or not len(mz) or intensity.max(initial=0.0) <= 0:
            continue
        kept.append((position, row.adduct, polarity, str(row.instrument_type or ''), float(neutral)))
    if not kept:
        return sub.iloc[0:0].copy(), None
    _, adduct, polarity, instrument, _ = kept[0]
    positions = [position for position, a, p, ins, _ in kept if a == adduct and p == polarity and ins == instrument]
    selected = sub.iloc[positions].copy()
    selected['_exp003_neutral_mass'] = [item[4] for item in kept if item[1] == adduct and item[2] == polarity and item[3] == instrument]
    return selected, (adduct, polarity, instrument)

def _exp003_group_collision_energy(rows):
    values = []
    for row in rows:
        try:
            array = np.asarray(row.collision_energy_ev, dtype=float).ravel()
            values.extend(array[np.isfinite(array)].tolist())
        except (TypeError, ValueError):
            pass
    return float(np.median(values)) if values else 25.0

def _exp003_view_collision_energy(row):
    try:
        values = np.asarray(row.collision_energy_ev, dtype=float).ravel()
        values = values[np.isfinite(values)]
        return float(np.mean(values)) if len(values) else 25.0
    except (TypeError, ValueError):
        return 25.0

_EXP003_FRAGMENT_CACHE = {}
_EXP003_FRAGMENT_POOL = None

def frag_scores(cand_smiles, specs, mode, workers=4):
    """Exact fragment channel with a thread-persistent, identity-keyed cache."""
    global _EXP003_FRAGMENT_POOL
    if not HAVE_RDKIT:
        return None
    missing = [smiles for smiles in dict.fromkeys(cand_smiles) if smiles not in _EXP003_FRAGMENT_CACHE]
    if missing:
        if _EXP003_FRAGMENT_POOL is None:
            # This is intentionally a thread pool.  Creating a process pool after
            # CUDA/Numba initialization can fork an unsafe runtime in Kaggle.
            from multiprocessing.pool import ThreadPool
            _EXP003_FRAGMENT_POOL = ThreadPool(workers)
        _EXP003_FRAGMENT_CACHE.update(zip(missing, _EXP003_FRAGMENT_POOL.map(_frag_masses, missing, chunksize=8), strict=True))
    peaks = []
    for mz, intensity in specs:
        clean_mz, clean_intensity = _clean(np.asarray(mz, np.float32), np.asarray(intensity, np.float32),
                                            CFG.INT_FLOOR, CFG.MAX_PEAKS, 1.0, False)
        peaks.append((np.asarray(clean_mz, float), np.asarray(clean_intensity, float)))
    return np.asarray([max((explain_score(_EXP003_FRAGMENT_CACHE[smiles], mz, intensity, mode=mode, tol=CFG.MZ_TOL)
                            for mz, intensity in peaks), default=0.0) for smiles in cand_smiles], np.float32)

@torch.no_grad()
def _exp003_logits_from(sub):
    if _MODEL is None:
        return None
    nets, dev, _ = _MODEL
    prepared = []
    for row in sub.itertuples():
        mz, intensity = prep_peaks(row.ms2_mzs, row.ms2_normalized_intensities, float(row.precursor_mz))
        if len(mz):
            prepared.append((row, mz, intensity))
    if not prepared:
        return None
    count, width = len(prepared), max(len(mz) for _, mz, _ in prepared)
    mz = np.zeros((count, width), np.float32); intensity = np.zeros((count, width), np.float32); padding = np.ones((count, width), bool)
    for index, (_, peaks, values) in enumerate(prepared):
        mz[index, :len(peaks)] = peaks; intensity[index, :len(values)] = values; padding[index, :len(peaks)] = False
    tensor = lambda value: torch.as_tensor(value, device=dev)
    rows = [row for row, _, _ in prepared]
    args = (tensor(mz), tensor(intensity), tensor(padding),
            tensor(np.asarray([float(row.precursor_mz) for row in rows], np.float32)),
            tensor(np.asarray([ADDUCT_IX.get(row.adduct, ADDUCT_IX['<unk>']) for row in rows])),
            tensor(np.asarray([instr_family(row.instrument_type) for row in rows])),
            tensor(np.asarray([_exp003_view_collision_energy(row) for row in rows], np.float32)),
            tensor(np.asarray([1.0 if _exp003_polarity(row.ionization_mode) == 'positive' else -1.0 for row in rows], np.float32)))
    return np.mean([network(*args).float().mean(0).cpu().numpy() for network in nets], axis=0)

@torch.no_grad()
def model_logits(sub):
    if _MODEL is None:
        return None
    per_view = _exp003_logits_from(sub)
    if per_view is None:
        return None
    mz, intensity = _merge_peaks(sub)
    anchor = next(sub.itertuples())
    merged = _logits_raw([(mz, intensity)], float(np.median(sub['_exp003_neutral_mass'])), anchor.adduct,
                          anchor.instrument_type, _exp003_group_collision_energy(list(sub.itertuples())),
                          1.0 if _exp003_polarity(anchor.ionization_mode) == 'positive' else -1.0)
    return per_view if merged is None else (per_view + merged) / 2.0

# The parent notebook's rank helper used an unspecified quicksort.  The shared
# path pins a stable merge sort, which matters for tied evidence channels and
# therefore for downstream tree-model leaves.  Keep this full 25-column
# implementation aligned with casmi_exp002.v2_features.rank_features.
def _exp003_rank_norm(values):
    order = np.argsort(-values, kind='mergesort')
    ranks = np.empty(len(values), dtype=np.float32)
    ranks[order] = np.arange(len(values), dtype=np.float32)
    return ranks / max(1, len(values) - 1)

def _exp003_z(values):
    sd = float(values.std())
    return (values - values.mean()) / sd if sd > 1e-9 else np.zeros_like(values)

def rank_features(candidate_fingerprints, direct_library, analogue_fingerprints,
                  analogue_similarity, model_logits, fragment_score):
    cf = np.asarray(candidate_fingerprints, np.float32); nc = len(cf)
    logits = np.asarray(model_logits, np.float32)
    if cf.ndim != 2 or logits.shape != (cf.shape[1],):
        raise RuntimeError('EXP003 candidate fingerprints/logits are incompatible')
    lv = np.asarray(direct_library, np.float32); fr = np.asarray(fragment_score, np.float32)
    if lv.shape != (nc,) or fr.shape != (nc,):
        raise RuntimeError('EXP003 per-candidate evidence is incompatible')
    cs = cf.sum(1); lvmax = float(lv.max()) if nc else 0.0
    if analogue_fingerprints is not None and len(analogue_similarity):
        af = np.asarray(analogue_fingerprints, np.float32); w = np.clip(np.asarray(analogue_similarity, np.float32), 0, None)
        if af.ndim != 2 or af.shape[1] != cf.shape[1] or len(af) != len(w):
            raise RuntimeError('EXP003 analogue evidence is incompatible')
        asum = af.sum(1); inter = cf @ af.T; tan = inter / (cs[:, None] + asum[None, :] - inter + 1e-9); wp = w**3.0
        analogue = (tan * wp[None, :]).max(1); analogue_linear = (tan * w[None, :]).max(1)
        best_tan = tan.max(1); top_tan = tan[:, 0]; mean_tan = (tan * wp[None, :]).sum(1) / (wp.sum() + 1e-9); top_sim = float(w[0])
    else:
        analogue = analogue_linear = best_tan = top_tan = mean_tan = np.zeros(nc, np.float32); top_sim = 0.0
    analogue_max = float(analogue.max()) if nc else 0.0
    raw = cf @ logits; corrected = raw / np.sqrt(np.maximum(cs, 1.0))
    return np.column_stack([
        lv, _exp003_rank_norm(lv), np.full(nc, lvmax), lv - lvmax, (lv > 0).astype(np.float32),
        analogue, _exp003_rank_norm(analogue), np.full(nc, analogue_max), analogue - analogue_max,
        analogue_linear, best_tan, top_tan, mean_tan, np.full(nc, top_sim), np.full(nc, np.log(max(nc, 1))),
        _exp003_z(raw), _exp003_rank_norm(raw), raw - raw.max(), _exp003_z(corrected), _exp003_rank_norm(corrected),
        (raw == raw.max()).astype(np.float32), fr, _exp003_rank_norm(fr), fr - fr.max(), _exp003_z(fr),
    ]).astype(np.float32)
'''


def _run_cell() -> str:
    return r'''
# ===================================================================================
# EXP003 deployment run: dynamic rows, frozen H2, shared physical-state semantics.
# ===================================================================================
load_model()
if not torch.cuda.is_available():
    raise RuntimeError('EXP003 deployment requires an actual CUDA GPU; refusing CPU fallback')
pool = build_pool()
L = load_library(TRAIN)
rep, rep_key, rep_nm = build_rep(L)
te = pq.read_table(TEST).to_pandas()
mols = list(te.groupby('molecule_id', sort=True))
rows, diagnostics = [], []
for group_index, (molecule_id, sub) in enumerate(mols):
    selected, state = exp003_usable_views(sub)
    if selected.empty:
        raise RuntimeError(f'{molecule_id}: no shared-semantics-compatible spectral view')
    target = float(np.median(selected._exp003_neutral_mass))
    specs = [(row.ms2_mzs, row.ms2_normalized_intensities) for row in selected.itertuples()]
    library_hits = lib_sim(L, specs, target)
    analogues = analog_sim(L, specs, target, rep, rep_key, rep_nm)
    candidates = pool.window(target, CFG.PPM_WIN)
    if not len(candidates):
        candidates = pool.window(target, CFG.PPM_FALLBACK)
    if not len(candidates):
        raise RuntimeError(f'{molecule_id}: no candidate after shared 30 ppm fallback')
    candidate_fp = pool.fps(candidates)
    direct = np.asarray([library_hits.get(pool.keys[index], 0.0) for index in candidates], np.float32)
    analogue_indices, analogue_similarity = [], []
    for identity, score in analogues:
        index = pool.k2i.get(identity, -1)
        if index >= 0:
            analogue_indices.append(index); analogue_similarity.append(score)
    analogue_fp = pool.fps(np.asarray(analogue_indices)) if analogue_indices else None
    mode = 1.0 if state[1] == 'positive' else -1.0
    fragment = frag_scores([pool.smiles[index] for index in candidates], specs, mode)
    logits = model_logits(selected)
    if logits is None:
        raise RuntimeError(f'{molecule_id}: encoder did not support retained views')
    features = rank_features(candidate_fp, direct, analogue_fp, np.asarray(analogue_similarity, np.float32), logits, fragment)[:, :NFEAT]
    probability = portable_predict_proba(features)
    order = np.lexsort((pool.keys[candidates].astype(str), -probability))[:CFG.TOPN]
    smiles = [pool.smiles[candidates[index]] for index in order]
    if not smiles or len(set(smiles)) != len(smiles):
        raise RuntimeError(f'{molecule_id}: invalid nonempty deduplicated ranking')
    rows.append((molecule_id, ';'.join(smiles)))
    diagnostics.append((molecule_id, target, len(candidates), state))
    if group_index % 50 == 0:
        print(f'{group_index}/{len(mols)} {time.time()-T0:.0f}s', flush=True)

submission = pd.DataFrame(rows, columns=['molecule_id', 'smiles'])
sample = pd.read_csv(SAMPLE)
submission = sample[['molecule_id']].merge(submission, on='molecule_id', how='left')
assert submission.molecule_id.tolist() == sample.molecule_id.tolist()
assert not submission.molecule_id.duplicated().any()
assert submission.smiles.notna().all() and submission.smiles.str.len().gt(0).all()
assert submission.smiles.str.split(';').map(len).between(1, CFG.TOPN).all()
submission.to_csv('submission.csv', index=False)
print(f'wrote submission.csv {submission.shape}; elapsed {time.time()-T0:.0f}s')
'''


def _diagnostics_cell() -> str:
    return r'''
# EXP003 post-run diagnostics.  The deployment run records physical state rather
# than the legacy library/analogue/probability tuple, so do not reuse EXP002's cell.
diagnostics_frame = pd.DataFrame(
    diagnostics,
    columns=['molecule_id', 'neutral_mass', 'n_candidates', 'physical_state'],
)
print(diagnostics_frame[['n_candidates']].describe().round(3).to_string())
print(f'physical-state groups: {diagnostics_frame.physical_state.nunique()}')
'''


def _exact_shared_run_cell(runtime_code_manifest_sha256: str, model_file: str, model_hash: str) -> str:
    return rf'''
# EXP003 exact shared deployment run: use the attached local provider/reference
# modules rather than inherited EXP002 retrieval helpers. Encoder logits are
# calculated from the dynamically supplied rows; never use a visible-test cache.
import glob, hashlib, json, sys
runtime_manifest = find('exp003_runtime_code_manifest.json')
assert hashlib.sha256(open(runtime_manifest, 'rb').read()).hexdigest() == '{runtime_code_manifest_sha256}'
provider_paths = glob.glob(os.path.join(os.path.dirname(runtime_manifest), '**', 'casmi_exp003', 'provider.py'), recursive=True)
assert len(provider_paths) == 1, provider_paths
runtime_root = os.path.dirname(os.path.dirname(provider_paths[0]))
runtime_files = json.load(open(runtime_manifest))['files']
for relative, expected_hash in runtime_files.items():
    with open(os.path.join(runtime_root, relative), 'rb') as handle:
        assert hashlib.sha256(handle.read()).hexdigest() == expected_hash, relative
sys.path.insert(0, runtime_root)
from casmi_exp003.provider import features_for_query
from casmi_exp003.reference import IndexedReferenceLibrary
from casmi_exp003.shared import stable_ranked_identities, usable_views as shared_usable_views

if not torch.cuda.is_available():
    raise RuntimeError('EXP003 deployment requires an actual CUDA GPU; refusing CPU fallback')
assert hashlib.sha256(open(find('{model_file}'), 'rb').read()).hexdigest() == '{model_hash}'
load_model()
if _MODEL is None:
    raise RuntimeError('EXP003 deployment requires the attached frozen fingerprint encoder')

def _exact_shared_pool():
    coconut_dir = os.path.dirname(find('coco_fp.npy')); p0_dir = os.path.dirname(find('exp003_p0_packed.npy'))
    coco_meta = pickle.load(open(os.path.join(coconut_dir, 'coco_meta.pkl'), 'rb'))
    coco_fp = np.load(os.path.join(coconut_dir, 'coco_fp.npy')); coco_mass = np.load(os.path.join(coconut_dir, 'coco_mass.npy'))
    p0_meta = pq.read_table(os.path.join(p0_dir, 'exp003_p0_metadata.parquet')).to_pylist()
    snapshot = pq.read_table(os.path.join(p0_dir, 'exp003_p0_snapshot.parquet'), columns=['identity', 'canonical_tautomer_smiles']).to_pylist()
    p0_smiles = {{str(row['identity']): str(row['canonical_tautomer_smiles']) for row in snapshot if row['canonical_tautomer_smiles']}}
    coconut_ids = np.asarray(coco_meta['keys'], dtype=object); seen = set(coconut_ids.tolist())
    keep = [index for index, row in enumerate(p0_meta) if row['identity'] not in seen and not seen.add(row['identity'])]
    p0_fp = np.load(os.path.join(p0_dir, 'exp003_p0_packed.npy'), mmap_mode='r')[keep]
    identities = np.concatenate([coconut_ids, np.asarray([p0_meta[index]['identity'] for index in keep], dtype=object)])
    smiles = np.concatenate([np.asarray(coco_meta['smiles'], dtype=object), np.asarray([p0_smiles[str(p0_meta[index]['identity'])] for index in keep], dtype=object)])
    masses = np.concatenate([coco_mass, np.asarray([p0_meta[index]['neutral_mass'] for index in keep], dtype=np.float64)])
    sources = np.empty(len(identities), dtype=object); sources[:len(coconut_ids)] = None
    for offset, index in enumerate(keep, start=len(coconut_ids)):
        sources[offset] = tuple(json.loads(p0_meta[index]['sources_json']))
    order = np.argsort(masses, kind='mergesort')
    return {{'packed': np.concatenate([coco_fp, p0_fp])[order], 'mass': masses[order], 'identity': identities[order],
             'smiles': smiles[order], 'sources': sources[order], 'nbits': int(coco_meta['nbits']),
             'identity_to_index': {{str(identity): index for index, identity in enumerate(identities[order])}}}}

pool = _exact_shared_pool()
library = IndexedReferenceLibrary.load(train_path=TRAIN, row_metadata_path=find('exp003_row_metadata.parquet'))
test = pq.read_table(TEST).to_pandas(); sample = pd.read_csv(SAMPLE)

# Keep the frozen encoder's batching identical to the local deployment encoder:
# the same globally sorted 32-spectrum batches, not one GPU kernel per molecule.
# This is dynamic with respect to the supplied interface; no molecule IDs/logits
# are persisted in the notebook.
def _exact_encoder_prep(mz, intensity, precursor):
    mz = np.asarray(mz, dtype=float); intensity = np.nan_to_num(np.asarray(intensity, dtype=float), nan=0., posinf=0., neginf=0.)
    keep = mz <= float(precursor) + 1.5; mz, intensity = mz[keep], intensity[keep]
    if not len(mz) or intensity.max() <= 0: return np.zeros(0, np.float32), np.zeros(0, np.float32)
    keep = intensity >= 1e-3 * intensity.max(); mz, intensity = mz[keep], intensity[keep]
    if len(mz) > 128:
        order = np.argsort(-intensity); selected = []; counts = {{}}
        for index in order:
            bucket = int(mz[index] // 50.)
            if counts.get(bucket, 0) < 8: counts[bucket] = counts.get(bucket, 0) + 1; selected.append(int(index))
        if len(selected) < 128: selected.extend(int(index) for index in order if int(index) not in set(selected))
        selected = np.asarray(selected[:128]); mz, intensity = mz[selected], intensity[selected]
    order = np.argsort(mz); mz, intensity = mz[order], intensity[order]
    return mz.astype(np.float32), np.sqrt(intensity / intensity.max()).astype(np.float32)

def _exact_encoder_forward(entries):
    nets, device, _ = _MODEL; prepared = []
    for key, row in entries:
        mz, intensity = _exact_encoder_prep(row['ms2_mzs'], row['ms2_normalized_intensities'], row['precursor_mz'])
        if not len(mz): raise RuntimeError(f'{{key}}: frozen encoder retained no peaks')
        prepared.append((key, row, mz, intensity))
    output = {{}}
    for start in range(0, len(prepared), 32):
        chunk = prepared[start:start + 32]; width = max(len(item[2]) for item in chunk)
        mz = np.zeros((len(chunk), width), np.float32); intensity = np.zeros_like(mz); padding = np.ones((len(chunk), width), bool)
        for index, (_, _, peaks, values) in enumerate(chunk): mz[index, :len(peaks)] = peaks; intensity[index, :len(values)] = values; padding[index, :len(peaks)] = False
        tensor = lambda value: torch.as_tensor(value, device=device)
        args = (tensor(mz), tensor(intensity), tensor(padding),
                tensor(np.asarray([float(item[1]['precursor_mz']) for item in chunk], np.float32)),
                tensor(np.asarray([ADDUCT_IX.get(str(item[1]['adduct']), ADDUCT_IX['<unk>']) for item in chunk])),
                tensor(np.asarray([instr_family(item[1]['instrument_type']) for item in chunk])),
                tensor(np.asarray([_exp003_view_collision_energy(type('R', (), item[1])) for item in chunk], np.float32)),
                tensor(np.asarray([1. if _exp003_polarity(item[1]['ionization_mode']) == 'positive' else -1. for item in chunk], np.float32)))
        value = np.mean([network(*args).float().detach().cpu().numpy() for network in nets], axis=0)
        output.update({{key: row.astype(np.float32) for (key, _, _, _), row in zip(chunk, value, strict=True)}})
    return output

def _exact_merged_row(views):
    anchor = views[0]; mz = np.concatenate([np.asarray(view['ms2_mzs'], float) for view in views]); intensity = np.concatenate([np.asarray(view['ms2_normalized_intensities'], float) / max(float(np.asarray(view['ms2_normalized_intensities'], float).max()), 1e-9) for view in views])
    order = np.argsort(mz, kind='mergesort'); mz, intensity = mz[order], intensity[order]; keep = np.ones(len(mz), bool)
    for index in range(1, len(mz)):
        if mz[index] - mz[index - 1] < 0.005: keep[index - 1 if intensity[index] >= intensity[index - 1] else index] = False
    return {{**anchor, 'ms2_mzs': mz[keep], 'ms2_normalized_intensities': intensity[keep], 'precursor_mz': float(np.median([view['precursor_mz'] for view in views])), 'collision_energy_ev': _exp003_group_collision_energy([type('R', (), view) for view in views])}}

groups = []
per_view_entries = []; merged_entries = []; view_keys = {{}}
for molecule_id, sub in test.groupby('molecule_id', sort=True):
    query_rows = []
    for view_rank, row in enumerate(sub.itertuples(index=False)):
        value = row._asdict(); value.update(identity=str(molecule_id), query_source='__hidden_deployment__', row_index=view_rank, view_rank=view_rank)
        query_rows.append(value)
    views, audit = shared_usable_views(query_rows)
    if not views:
        raise RuntimeError(f'{{molecule_id}}: no shared-semantics-compatible spectral view')
    keys = []
    for index, view in enumerate(views):
        key = f'{{molecule_id}}:view:{{index}}'; keys.append(key); per_view_entries.append((key, view))
    view_keys[str(molecule_id)] = keys; merged_entries.append((f'{{molecule_id}}:merged', _exact_merged_row(views))); groups.append((str(molecule_id), query_rows, audit))
per_view_logits = _exact_encoder_forward(per_view_entries); merged_logits = _exact_encoder_forward(merged_entries)
dynamic_logits = {{molecule_id: (np.mean(np.stack([per_view_logits[key] for key in view_keys[molecule_id]]), axis=0) + merged_logits[f'{{molecule_id}}:merged']) / 2. for molecule_id, _, _ in groups}}

rows, diagnostics = [], []
for group_index, (molecule_id, query_rows, audit) in enumerate(groups):
    logits = dynamic_logits[molecule_id]
    identities, features, detail = features_for_query(pool=pool, library=library, query_source='__hidden_deployment__',
        query_rows=query_rows, logits=logits, reference_excluded_identities=set(), query_content_hashes=set())
    if detail.get('status') != 'supported' or not len(identities):
        raise RuntimeError(f'{{molecule_id}}: no shared candidate after fallback')
    ranked = stable_ranked_identities(identities, portable_predict_proba(features), top_k=CFG.TOPN)
    smiles = [str(pool['smiles'][pool['identity_to_index'][identity]]) for identity in ranked]
    if not smiles or len(set(smiles)) != len(smiles):
        raise RuntimeError(f'{{molecule_id}}: invalid nonempty deduplicated ranking')
    rows.append((molecule_id, ';'.join(smiles))); diagnostics.append((molecule_id, audit['neutral_mass'], len(identities), (audit['anchor_adduct'], audit['anchor_polarity'], audit['anchor_instrument'])))
    if group_index % 50 == 0:
        print(f'{{group_index}}/{{len(sample)}} {{time.time()-T0:.0f}}s', flush=True)
submission = sample[['molecule_id']].merge(pd.DataFrame(rows, columns=['molecule_id', 'smiles']), on='molecule_id', how='left')
assert submission.molecule_id.tolist() == sample.molecule_id.tolist() and not submission.molecule_id.duplicated().any()
assert submission.smiles.notna().all() and submission.smiles.str.len().gt(0).all() and submission.smiles.str.split(';').map(len).between(1, CFG.TOPN).all()
submission.to_csv('submission.csv', index=False)
print(f'wrote submission.csv {{submission.shape}}; elapsed {{time.time()-T0:.0f}}s')
'''


def main() -> None:
    for required in (P0 / "packed.npy", P0 / "metadata.parquet", SNAPSHOT, ROW_METADATA, AUTHOR_MODEL, SHARED):
        if not required.is_file():
            raise FileNotFoundError(required)
    ASSET_DESTINATION.mkdir(parents=True, exist_ok=True)
    for source, name in ((P0 / "packed.npy", "exp003_p0_packed.npy"), (P0 / "metadata.parquet", "exp003_p0_metadata.parquet"),
                         (SNAPSHOT, "exp003_p0_snapshot.parquet"), (ROW_METADATA, "exp003_row_metadata.parquet"),
                         (AUTHOR_MODEL, "author_derived.joblib"),
                         (SHARED, "exp003_shared.py")):
        _link_or_copy(source, ASSET_DESTINATION / name)
    runtime_manifest = _build_runtime_source_asset()
    runtime_manifest_sha256 = hashlib.sha256(runtime_manifest.read_bytes()).hexdigest()
    asset_metadata = {
        "title": "CASMI EXP003 private deployment assets",
        "id": "menoobedrosian/casmi-exp003-deployment-assets-v1",
        "licenses": [{"name": "other"}], "isPrivate": True,
        "subtitle": "Pinned P0 candidate and shared-semantics assets; not public",
        "description": "Generated locally. Upload only after verifying all hashes and notebook fixture parity.",
    }
    (ASSET_DESTINATION / "dataset-metadata.json").write_text(json.dumps(asset_metadata, indent=2) + "\n")

    notebook = json.loads(NOTEBOOK_SOURCE.read_text())
    notebook["cells"][0]["source"] = _code("# EXP003 — shared-path frozen MODEL reranker\n\nPrivate, non-submitting package. It runs only one frozen model with the EXP003 physical-state and deterministic ranking semantics. Kaggle push is prohibited until local-versus-notebook fixture parity is recorded.")
    notebook["cells"][10]["source"] = _code(r'''
# EXP003 candidate pool: pinned COCONUT representatives plus pinned P0 identities.
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')
BITS = np.load(find('fp_bits.npy'))
class Pool:
    def __init__(s, fp, mass, keys, smiles, nbits):
        order = np.argsort(mass, kind='mergesort'); s._fp = fp[order]; s.mass = mass[order]
        s.keys = np.asarray(keys, dtype=object)[order]; s.smiles = np.asarray(smiles, dtype=object)[order]; s.nbits = nbits
        s.k2i = {key: index for index, key in enumerate(s.keys)}
    def window(s, target, ppm):
        return np.arange(np.searchsorted(s.mass, target*(1-ppm/1e6), 'left'), np.searchsorted(s.mass, target*(1+ppm/1e6), 'right'))
    def fps(s, index): return np.unpackbits(np.asarray(s._fp[index]), axis=1)[:, :s.nbits]
def build_pool():
    coconut_dir = os.path.dirname(find('coco_fp.npy')); p0_dir = os.path.dirname(find('exp003_p0_packed.npy'))
    coco_meta = pickle.load(open(os.path.join(coconut_dir, 'coco_meta.pkl'), 'rb'))
    coco_fp, coco_mass = np.load(os.path.join(coconut_dir, 'coco_fp.npy')), np.load(os.path.join(coconut_dir, 'coco_mass.npy'))
    p0_meta = pq.read_table(os.path.join(p0_dir, 'exp003_p0_metadata.parquet')).to_pandas()
    snapshot = pq.read_table(os.path.join(p0_dir, 'exp003_p0_snapshot.parquet'), columns=['identity', 'canonical_tautomer_smiles']).to_pandas()
    smiles_by_identity = dict(zip(snapshot.identity.astype(str), snapshot.canonical_tautomer_smiles.astype(str)))
    coconut_ids = np.asarray(coco_meta['keys'], dtype=object); seen = set(coconut_ids.tolist())
    keep = [index for index, identity in enumerate(p0_meta.identity.astype(str)) if identity not in seen and not seen.add(identity)]
    p0_fp = np.load(os.path.join(p0_dir, 'exp003_p0_packed.npy'), mmap_mode='r')[keep]
    p0_ids = p0_meta.identity.astype(str).values[keep]
    p0_smiles = np.asarray([smiles_by_identity[value] for value in p0_ids], dtype=object)
    return Pool(np.concatenate([coco_fp, p0_fp]), np.concatenate([coco_mass, p0_meta.neutral_mass.values[keep]]),
                np.concatenate([coconut_ids, p0_ids]), np.concatenate([np.asarray(coco_meta['smiles'], dtype=object), p0_smiles]), coco_meta['nbits'])
''')
    original_encoder_cell = notebook["cells"][18]["source"]
    if not isinstance(original_encoder_cell, str):
        original_encoder_cell = "".join(original_encoder_cell)
    notebook["cells"][18]["source"] = _code(original_encoder_cell + "\n" + _portable_overrides())
    notebook["cells"][21]["source"] = _code(_exact_shared_run_cell(runtime_manifest_sha256, "full_hard_negative.joblib", "965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97"))
    notebook["cells"].insert(21, {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": _code(f"import hashlib\nassert hashlib.sha256(open(find('exp003_shared.py'), 'rb').read()).hexdigest() == '{SHARED_SHA256}'\nprint('EXP003 shared source hash verified')")})
    for cell in notebook["cells"]:
        source = cell.get("source", "")
        source = source if isinstance(source, str) else "".join(source)
        if "pd.DataFrame(diag" in source:
            cell["source"] = _code(_diagnostics_cell())
    frozen_models = {
        "H2": (NOTEBOOK_DESTINATION, "exp003_shared_h2_reranker.ipynb", "menoobedrosian/exp003-shared-h2-reranker", "EXP003 Shared H2 Reranker", "full_hard_negative.joblib", "965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97"),
        "H2 cached": (ROOT / "kaggle_submission_exp003_h2_cached", "exp003_shared_h2_cached_reranker.ipynb", "menoobedrosian/exp003-shared-h2-cached-reranker", "EXP003 Shared H2 Cached Reranker", "full_hard_negative.joblib", "965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97"),
        "A": (ROOT / "kaggle_submission_exp003_a", "exp003_shared_a_reranker.ipynb", "menoobedrosian/exp003-shared-a-reranker", "EXP003 Shared A Reranker", "author_derived.joblib", "0e250528200f1bf73ca9f0b73c505b59d4cd1db214ff0ece6377e1e0762f87d5"),
    }
    for arm, (destination, filename, kernel_id, title, model_file, model_hash) in frozen_models.items():
        rendered = json.loads(json.dumps(notebook))
        rendered["cells"][0]["source"] = _code("# EXP003 — shared-path frozen " + arm + " reranker\n\nPrivate, non-submitting package. Kaggle push is prohibited until local-versus-notebook fixture parity is recorded.")
        rendered["cells"][20]["source"] = _code(_portable_model_cell(
            FROZEN_MODEL_DIR / model_file,
            model_hash,
            arm,
        ))
        rendered["cells"][22]["source"] = _code(_exact_shared_run_cell(runtime_manifest_sha256, model_file, model_hash))
        destination.mkdir(parents=True, exist_ok=True)
        output = destination / filename
        output.write_text(json.dumps(rendered, indent=1) + "\n")
        kernel_metadata = {
            "code_file": output.name, "competition_sources": ["enveda-CASMI26-molecule-id-mass-spectra"],
            "dataset_sources": ["prvsiyan/casmi26-fp-model-best", "prvsiyan/coconut-casmi26-candidates", "prvsiyan/rdkit-wheel-offline", "menoobedrosian/casmi-exp002-ranker-v1", "menoobedrosian/casmi-exp003-deployment-assets-v1"],
            "enable_gpu": True, "enable_internet": False, "enable_tpu": False,
            "id": kernel_id, "is_private": True,
            "kernel_sources": [], "kernel_type": "notebook", "language": "python", "keywords": [],
            "machine_shape": "NvidiaTeslaT4", "model_sources": [], "title": title,
        }
        (destination / "kernel-metadata.json").write_text(json.dumps(kernel_metadata, indent=2) + "\n")
        print(output)
    print(ASSET_DESTINATION)


if __name__ == "__main__":
    main()
