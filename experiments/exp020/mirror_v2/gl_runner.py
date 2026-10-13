#!/usr/bin/env python
"""Mirror (bipolar fine-tuned GLACIER) isomer re-scorer -- self-contained subprocess runner for the CASMI26 notebook.

    python gl_runner.py <package_dir> <in.json> <out.json> [--device cuda] [--budget SEC] [--site DIR|none]
                        [--wheels DIR] ...

Drop-in replacement for casmi26-glacier/gl_runner.py (SAME CLI, SAME `items` input, SAME `{mid: {smiles: score|null}}`
output, SAME out.json.meta.json keys + per-adduct / per-polarity counts), so the champion notebook's
`gl_fuse.run_gl(PKG, items, workdir=..., device='cuda', budget_s=..., site=..., wheels=...)` and
`gl_fuse.rerank_multi(...)` work UNCHANGED (gl_fuse.py is byte-identical to the champion's).

Only the SCORING SEMANTICS differ: the champion's GLACIER job construction / query preparation / scoring are replaced by
the EXP016 harness semantics (experiments/exp016/arm_a/mirror_ranker.py::OnlineMirror.score + score_mirror.py, with the
numba prep / entropy_sim of casmi_harness/entropy.py):

  checkpoint   : ckpt/mirror.pt = EXP016 models/mirror/best.ckpt (sha256 7dbf47c4...), re-saved as {hyper_parameters,
                 state_dict, source} (tensors bit-identical, fp32; proof in MANIFEST.json).  Loaded exactly like the
                 champion loads glacier.pt (torch.load weights_only=True -> JointModel(**hp) -> load_state_dict strict).
  supported    : a spectrum is scored iff its adduct (after casmi_harness.adducts.normalise) is a key of
                 ms_pred.common.ion2onehot_pos (the adducts the model can encode, POSITIVE AND NEGATIVE mode; see
                 meta.adducts_supported; those with training data in EXP016: meta.adducts_trained_exp016).  Other
                 spectra are ignored (counted in meta.unsupported_adducts); a molecule without a supported spectrum
                 (or with an empty `spectra` list) gets all-null scores -- never an error.
  instrument   : raw `instrument` string -> harness instrument_class (build_spectra_store.inst_class: timsTOF, Orbitrap,
                 QTOF, QqQ, IonTrap, other; the class names themselves are accepted as is) -> INST_MAP
                 {timsTOF: QTOF, QTOF: QTOF, Orbitrap: Orbitrap, IonTrap: IT-FT, IT-FT: IT-FT}, anything else
                 (QqQ, other, missing) -> 'Unknown'.   (champion: Orbitrap-or-QTOF only)
  collision E. : ce = mean(|x| for x in ce_ev) in eV (harness spectra store: abs value, mean of the list; NaN if the
                 list is empty/missing -> fallback: item field `ce` if finite, else NaN); NaN -> 30.0; clipped to
                 [0, 200] (score_mirror.py).  NO 5 eV bucketing, NO NCE parsing (`ce_orig` / `ce_units` are ignored;
                 the harness only used the competition's `collision_energy_ev`).
  query peaks  : the harness's spectra-store / packed cleaning (NOT the champion's clean_peaks / prep_query): float32
                 intensities, sorted by m/z, divided by the base peak, keep >= 0.5 % of the base peak, at most the 128
                 strongest, sorted by m/z (casmi_harness.packed._clean + build_spectra_store.finish).  Idempotent on
                 spectra that already went through it; then `keep = inten > 0`, argsort(mz), prep().
  candidate    : harness canon(): MolFromSmiles ok, <= 100 heavy atoms, every atom in VALID_ATOM_NUM, MolToSmiles(
                 RemoveHs(mol)); rejected -> null.
  prediction   : GraphormerFeatDataset item semantics (TreeProcessor.featurize_tree, per-(smiles, adduct) feature cache,
                 adduct one-hot, precursor 0.0, instrument one-hot, float32 CE) -> IntenDataset.collate_fn ->
                 JointModel.predict_inten_frag_batch_sparse(batch, sparse_k=200) -> keep inten > 0 -> sort by m/z ->
                 prep()  (no merging of equal m/z, no top-100, no max-normalisation beyond prep's sum-normalisation).
  similarity   : harness entropy_sim(pred, observed), numba two-pointer matching at 0.02 Da (no ppm term), float64;
                 score(candidate) = float(np.mean(sims)) over the molecule's supported spectra, in input order.
  batching     : jobs = unique (canonical smiles, adduct, instrument token, CE); sorted by (n_atoms, smiles, adduct,
                 instrument, CE) like GraphormerFeatDataset(sort_for_batching=True); `--batching atoms` (default) =
                 batch min(bs, bs*1600//N^2) (T4-safe, champion's rule); `--batching fixed` = exactly bs per batch (the
                 harness: score_mirror.py --batch 32 / OnlineMirror 64) -- used for the parity test.

in.json  : [{"mid": str, "cands": [smiles, ...],
             "spectra": [{"mz": [...], "it": [...], "prec": float, "adduct": "[M+H]+", "mode": "positive" | "negative" | +1 | -1,
                          "instrument": raw instrument_type string (optional), "ce_ev": [...] (collision_energy_ev list),
                          "ce_orig": str, "ce_units": str   (accepted, ignored),
                          "ce": float | null   (already-resolved CE in eV, used only when ce_ev is absent/empty)}]}]
           (= casmi26-iceberg fuse.build_ice_input(test_df, cands, covered_only=False); items are processed IN ORDER in
            chunks, so put the highest-priority molecules first; a budget stop leaves the rest null)
out.json : {mid: {smiles: score or null}}   (null = no supported spectrum / prediction failed / not reached)
out.json.meta.json : status, n_mols, n_mols_covered, n_mols_scored, n_cands, n_scored, seconds, pred_per_s, device, rdkit,
           max_mem_gb (champion keys) + n_spectra*, by_adduct, by_polarity, unsupported_adducts, adducts_supported, ...

Robustness (unchanged from the champion's runner): out.json is written all-null before anything heavy happens and
rewritten after every chunk, so a crash / kill / budget stop always leaves a valid file; exit code 0 whenever out.json was
written; fail-fast when the first FAILFAST_N predictions all fail; no network; own process with its own sys.path
(package shim + ms_pred src + the --site dir holding rdkit / pytorch_lightning / einops / torchmetrics).
"""
import os, sys, json, time, re, math, argparse, traceback, subprocess, glob, types, importlib
import multiprocessing as mp
from collections import OrderedDict
sys.dont_write_bytecode = True          # never write __pycache__ into the (read-only on Kaggle) package dir

RUNNER_VERSION = 'exp020-mirror-v2'   # = exp017-mirror-v1 scoring semantics; parallel adduct-independent featurisation, pipelined chunks, optional bigger batches
# adducts with training data in the EXP016 Mirror fine-tune (adduct in ion2onehot_pos AND present in the 500k subset)
TRAINED_ADDUCTS = ('[M+H]+', '[M+Na]+', '[M+K]+', '[M+NH4]+', '[M-H2O+H]+', '[M]+', '[M-H]-', '[M+Cl]-')
INST_MAP = {'timsTOF': 'QTOF', 'QTOF': 'QTOF', 'Orbitrap': 'Orbitrap', 'IonTrap': 'IT-FT', 'IT-FT': 'IT-FT'}
HARNESS_INST_CLASSES = ('timsTOF', 'Orbitrap', 'QTOF', 'QqQ', 'IonTrap', 'other')
DEFAULT_CE = 30.0                       # score_mirror.py: ce_ev.fillna(30.0)
CE_LO, CE_HI = 0.0, 200.0               # score_mirror.py: .clip(0, 200)
SPARSE_K = 200                          # predict_inten_frag_batch_sparse(sparse_k=200)
TOL = 0.02                              # casmi_harness.entropy.entropy_sim tol (Da)
MAX_ATOMS = 100                         # harness canon()
RDKIT_REQ = '2025.03'                   # the Kaggle site's RDKit; the harness used 2026.03.3 (see meta.rdkit / parity)
ATOM_BUDGET_PER_BS = 40 * 40            # champion batch_size_for: B * N^2 <= bs * 1600
FAILFAST_N = 64                         # this many predictions, ALL failed -> abort (status error) instead of burning the budget
PCACHE_MAX = 250_000                    # LRU cap of the (canonical, adduct, instrument, ce) -> prepped-prediction cache


# ----------------------------------------------------------------------------------------------------------- io ----
def write_json(path, obj):
    tmp = f'{path}.tmp{os.getpid()}'
    with open(tmp, 'w') as f:
        json.dump(obj, f, allow_nan=False)
    os.replace(tmp, path)


class Log:
    def __init__(self, quiet=False):
        self.quiet = quiet; self.lines = []; self.t0 = time.time()

    def __call__(self, *a):
        s = f'[gl {time.time() - self.t0:7.1f}s] ' + ' '.join(str(x) for x in a)
        self.lines.append(s)
        if not self.quiet:
            print(s, file=sys.stderr, flush=True)


# ------------------------------------------------------------------------------------------------- environment -----
def find_wheels(pkg, explicit=None):
    """Wheel dir: --wheels, <pkg>/wheels, env GL_WHEELS, then the casmi26-iceberg dataset on Kaggle."""
    cands = [explicit, os.path.join(pkg, 'wheels'), os.environ.get('GL_WHEELS')]
    cands += sorted(glob.glob('/kaggle/input/**/casmi26-iceberg/**/wheels', recursive=True), key=len)
    for d in cands:
        if d and os.path.isdir(d) and (glob.glob(os.path.join(d, '*.whl.ice')) or glob.glob(os.path.join(d, '*.whl'))):
            return d
    return None


def install_site(wdir, site, log):
    """= ice_runner.install_site with the wheel dir as argument: offline install of <wdir>/*.whl.ice (= *.whl renamed
    so that the notebook's own `rdkit-*.whl` glob can never pick them up) into `site` with pip --no-index --no-deps
    --target; idempotent via the SAME marker file as ice_runner (a site the ICE runner filled is reused as is)."""
    import shutil
    mark = os.path.join(site, '.ice_site_ok')
    src = sorted(glob.glob(os.path.join(wdir, '*.whl.ice')) + glob.glob(os.path.join(wdir, '*.whl'))) if wdir else []
    if not src:
        if os.path.exists(mark):
            log('no wheel dir found; reusing the existing site', site)
            return
        raise RuntimeError(f'no wheels found (--wheels / <pkg>/wheels / GL_WHEELS / casmi26-iceberg) and no ready site {site}')
    want = '\n'.join(os.path.basename(w) for w in src)
    if os.path.exists(mark) and open(mark).read() == want:
        log('site ready (marker matches):', site)
        return
    tmpd = os.path.join(site, '.wheels')
    os.makedirs(tmpd, exist_ok=True)
    whl = []
    for w in src:
        dst = os.path.join(tmpd, os.path.basename(w)[:-4] if w.endswith('.ice') else os.path.basename(w))
        shutil.copyfile(w, dst)
        whl.append(dst)
    cmd = [sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--no-compile', '--disable-pip-version-check',
           '--upgrade', '--target', site] + whl
    log('installing wheels', wdir, '->', site)
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0:
        raise RuntimeError('pip install failed: ' + r.stdout[-2000:])
    shutil.rmtree(tmpd, ignore_errors=True)
    with open(mark, 'w') as f:
        f.write(want)


class _Anything:
    """Permissive placeholder returned by stub modules (import-time use only)."""
    def __init__(self, *a, **k): pass
    def __call__(self, *a, **k): return _Anything()
    def __getattr__(self, k):
        if k.startswith('__'):
            raise AttributeError(k)
        return _Anything()
    def __getitem__(self, k): return _Anything()
    def __setitem__(self, k, v): pass
    def __iter__(self): return iter(())
    def __bool__(self): return False


class _StubModule(types.ModuleType):
    def __getattr__(self, k):
        if k.startswith('__'):
            raise AttributeError(k)
        v = type(k, (_Anything,), {}) if k[:1].isupper() else _Anything()
        setattr(self, k, v)
        return v


class _StubFinder:
    """Meta-path finder serving stub modules (and any submodule) for the given roots."""
    def __init__(self, roots):
        self.roots = set(roots)

    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] not in self.roots:
            return None
        import importlib.machinery as im
        return im.ModuleSpec(name, self, is_package=True)

    def create_module(self, spec):
        m = _StubModule(spec.name); m.__path__ = []; m.__ice_stub__ = True
        return m

    def exec_module(self, module):
        pass


# modules ms_pred imports at module level but never uses on the GLACIER predict path (pygmtools: sinkhorn / hungarian
# in the training losses only)
OPTIONAL = ('pygmtools', 'h5py', 'multiprocess', 'platformdirs')
SHIMMED = ('rdkit', 'dgl', 'torch_scatter', 'LinSATNet', 'ms_pred')


def setup_env(a, log):
    pkg = os.path.abspath(a.pkg)
    paths = [os.path.join(pkg, 'shim'), os.path.join(pkg, 'src')]
    if a.site.lower() != 'none':
        install_site(find_wheels(pkg, a.wheels), a.site, log)
        paths.append(os.path.abspath(a.site))
    for p in reversed(paths):
        while p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
    for k in [k for k in sys.modules if k.split('.')[0] in SHIMMED]:
        del sys.modules[k]
    importlib.invalidate_caches()
    import warnings
    warnings.filterwarnings('ignore', category=SyntaxWarning)       # invalid escapes in ms_pred regex literals
    warnings.filterwarnings('ignore', category=DeprecationWarning)
    # ms_pred modules that are training / plotting only: empty placeholders, so ray / matplotlib / seaborn /
    # rdkit.Chem.Draw are never imported (whether or not they are installed)
    for name in ('ms_pred.common.plot_utils', 'ms_pred.nn_utils.tune_utils', 'ms_pred.nn_utils.base_hyperopt'):
        mod = types.ModuleType(name); mod.__ice_placeholder__ = True
        sys.modules[name] = mod
    for f in ('plot_mol_as_vector', 'plot_compare_ms', 'plot_ms'):
        setattr(sys.modules['ms_pred.common.plot_utils'], f, lambda *x, **k: None)
    missing = []
    for m in OPTIONAL:
        try:
            importlib.import_module(m)
        except BaseException:
            for k in [k for k in sys.modules if k.split('.')[0] == m]:
                del sys.modules[k]
            missing.append(m)
    if missing:
        sys.meta_path.insert(0, _StubFinder(missing))
    log('stubbed (absent) modules:', missing)
    import rdkit
    if not rdkit.__version__.startswith(RDKIT_REQ):
        if a.strict_rdkit:
            raise RuntimeError(f'rdkit {rdkit.__version__} at {rdkit.__file__}; --strict-rdkit requires {RDKIT_REQ}.x')
        log(f'note: rdkit {rdkit.__version__} (the Kaggle site provides {RDKIT_REQ}.x; the EXP016 harness used 2026.03.3)')
    return rdkit.__version__


# ------------------------------------------------------------------------------------ harness spectral kernels ------
# verbatim: casmi_harness/entropy.py (prep, _sim, entropy_sim) -- numba two-pointer matching at 0.02 Da, no fastmath.
# Pure-python fallback (identical arithmetic with math.log) when numba is absent.
import numpy as np
try:
    from numba import njit
    HAVE_NUMBA = True
except Exception:                                      # pragma: no cover
    HAVE_NUMBA = False

    def njit(*a, **k):
        if a and callable(a[0]):
            return a[0]
        return lambda f: f


def prep(mz, inten):
    """Weight low-entropy spectra (w = 0.25 + 0.25*S for S<3) and normalise to sum 1."""
    mz = np.asarray(mz, dtype=np.float64); it = np.asarray(inten, dtype=np.float64)
    if len(it) == 0: return mz, it
    it = it / it.sum()
    S = -(it * np.log(it)).sum()
    if S < 3:
        it = it ** (0.25 + 0.25 * S); it = it / it.sum()
    return mz, it


@njit(cache=False)
def _sim(am, ai, bm, bi, tol):
    i = j = 0; sab = 0.0; sa = 0.0; sb = 0.0
    for k in range(len(ai)): sa += -ai[k] * np.log(ai[k]) if ai[k] > 0 else 0.0
    for k in range(len(bi)): sb += -bi[k] * np.log(bi[k]) if bi[k] > 0 else 0.0
    while i < len(am) and j < len(bm):
        d = am[i] - bm[j]
        if abs(d) <= tol:
            v = (ai[i] + bi[j]) / 2.0
            sab += -v * np.log(v) if v > 0 else 0.0; i += 1; j += 1
        elif d < 0:
            v = ai[i] / 2.0; sab += -v * np.log(v) if v > 0 else 0.0; i += 1
        else:
            v = bi[j] / 2.0; sab += -v * np.log(v) if v > 0 else 0.0; j += 1
    while i < len(am):
        v = ai[i] / 2.0; sab += -v * np.log(v) if v > 0 else 0.0; i += 1
    while j < len(bm):
        v = bi[j] / 2.0; sab += -v * np.log(v) if v > 0 else 0.0; j += 1
    return 1.0 - (2 * sab - sa - sb) / np.log(4.0)


def entropy_sim(a, b, tol=TOL):
    """a, b: output of prep()."""
    if len(a[0]) == 0 or len(b[0]) == 0: return 0.0
    return float(_sim(a[0], a[1], b[0], b[1], tol))


# ------------------------------------------------------------------------------------------ query conditions -------
# casmi_harness.adducts.normalise (abbreviation expansion; the test adducts are already in long form)
_ABBR = {"FA": "CH2O2", "Hac": "C2H4O2", "HAc": "C2H4O2", "MeOH": "CH4O", "ACN": "C2H3N", "DMSO": "C2H6OS", "IsoProp": "C3H8O"}


def normalise_adduct(name):
    if not isinstance(name, str):
        return name
    for k, v in _ABBR.items():
        name = re.sub(rf"(?<![A-Za-z]){k}(?![a-z])", v, name)
    return name


def inst_class(s):
    """= experiments/exp015/scripts/build_spectra_store.py::inst_class (harness instrument_class)."""
    s = (s or "").lower()
    if "tims" in s: return "timsTOF"
    if any(x in s for x in ("orbitrap", "qft", "itft", "hybrid ft", "q-exactive", "exactive", "ft-")): return "Orbitrap"
    if any(x in s for x in ("tof", "maxis")): return "QTOF"
    if any(x in s for x in ("qqq", "qq", "triple")): return "QqQ"
    if any(x in s for x in ("trap", "it")): return "IonTrap"
    return "other"


def instr_token(sp):
    """raw instrument string (or harness class name) -> model instrument token (OnlineMirror INST_MAP.get(., 'Unknown'))."""
    raw = sp.get('instrument')
    if raw is None or (isinstance(raw, float) and math.isnan(raw)):
        cls = 'other'
    else:
        raw = str(raw)
        cls = raw if raw in INST_MAP or raw in HARNESS_INST_CLASSES else inst_class(raw)
    return INST_MAP.get(cls, 'Unknown')


def spectrum_ce(sp):
    """-> (ce used by the model, nan_filled, clipped).  mean(|ce_ev|) (harness store) -> fallback `ce` -> NaN -> 30 -> clip."""
    ce = float('nan')
    v = sp.get('ce_ev')
    if isinstance(v, (int, float)):
        v = [v]
    if v is not None and len(v):
        vals = [abs(float(x)) for x in v if x is not None and math.isfinite(float(x))]
        if vals:
            ce = float(np.mean(vals))
    if not math.isfinite(ce):
        c = sp.get('ce')
        try:
            ce = abs(float(c)) if c is not None and math.isfinite(float(c)) else float('nan')
        except (TypeError, ValueError):
            ce = float('nan')
    filled = not math.isfinite(ce)
    if filled:
        ce = DEFAULT_CE
    clipped = ce < CE_LO or ce > CE_HI
    return float(min(max(ce, CE_LO), CE_HI)), filled, clipped


def harness_peaks(mz, it, min_rel=0.005, max_peaks=128):
    """raw peaks -> harness spectra-store cleaning (build_spectra_store.finish + packed._clean): float32 intensities,
    sorted by m/z, / base peak, >= 0.5 % of the base peak, <= 128 strongest, sorted by m/z.  Idempotent."""
    mz = np.asarray(mz, dtype=np.float64); it = np.asarray(it, dtype=np.float32)
    if len(mz) != len(it):
        raise ValueError(f'mz/it length mismatch {len(mz)} vs {len(it)}')
    ok = np.isfinite(mz) & np.isfinite(it)
    if not ok.all():
        mz, it = mz[ok], it[ok]
    if len(mz) and np.any(np.diff(mz) < 0):
        o = np.argsort(mz); mz, it = mz[o], it[o]
    if len(it) and it.max() > 0:
        it = it / it.max()
    if len(it) == 0:
        return mz, it
    m = it >= min_rel * it.max()
    mz, it = mz[m], it[m]
    if len(it) > max_peaks:
        top = np.argsort(-it)[:max_peaks]; top.sort(); mz, it = mz[top], it[top]
    return mz, it


def adduct_polarity(adduct, mode=None):
    if isinstance(adduct, str) and adduct and adduct[-1] in '+-':
        return 'positive' if adduct[-1] == '+' else 'negative'
    if mode in (1, '1', '+') or (isinstance(mode, str) and mode.lower() in ('positive', 'pos')):
        return 'positive'
    if mode in (-1, '-1', '-') or (isinstance(mode, str) and mode.lower() in ('negative', 'neg')):
        return 'negative'
    return 'unknown'


def prepare_spectrum(sp, supported, allowed):
    """-> ('ok', plan) | ('unsupported', adduct) | ('empty', adduct).  plan = (qpreparsed, adduct, token, ce, polarity)."""
    adduct = normalise_adduct(sp.get('adduct'))
    pol = adduct_polarity(adduct, sp.get('mode'))
    if not isinstance(adduct, str) or adduct not in supported or (allowed is not None and adduct not in allowed):
        return 'unsupported', str(adduct)
    mz, it = harness_peaks(sp['mz'], sp['it'])
    keep = it > 0
    mz, it = mz[keep], it[keep]
    if len(mz) == 0:
        return 'empty', adduct
    order = np.argsort(mz)
    q = prep(mz[order], it[order])
    ce, filled, clipped = spectrum_ce(sp)
    return 'ok', dict(q=q, adduct=adduct, token=instr_token(sp), ce=ce, pol=pol, ce_filled=filled, ce_clipped=clipped)


# --------------------------------------------------------------------------------------------- prediction ----------
def batch_size_for(n_atoms, bs_max=32, budget=40 * 40 * 32):
    """champion rule: rows of the reachability / edge_input tensors scale with B * N^2."""
    return int(max(1, min(bs_max, budget // max(1, n_atoms * n_atoms))))


def check_onehot_tables(sd):
    """ms_pred.common's adduct / instrument one-hot tables must match the checkpoint's embedder buffers exactly."""
    import ms_pred.common as common
    n_i, n_a = len(set(common.instrument2onehot_pos.values())), len(set(common.ion2onehot_pos.values()))
    if 'instrument_embedder' in sd and sd['instrument_embedder'].shape[0] != n_i:
        raise RuntimeError(f'instrument_embedder has {sd["instrument_embedder"].shape[0]} slots, ms_pred.common has {n_i}')
    if 'adduct_embedder' in sd and sd['adduct_embedder'].shape[0] != n_a:
        raise RuntimeError(f'adduct_embedder has {sd["adduct_embedder"].shape[0]} rows, ms_pred.common has {n_a} adduct types')


def load_model(pkg, dev, log, ckpt=None):
    import torch, tempfile
    import ms_pred.common.chem_utils as cu
    # chem_utils imports platformdirs.user_cache_dir at module level (tautomer-transform file of the InChI round trip;
    # not on the GLACIER path) -> point it at a writable temp dir as ice_runner does (platformdirs itself not needed)
    cache_root = os.path.join(tempfile.gettempdir(), 'ice_ms_pred_cache')
    cu.user_cache_dir = lambda name, *x, **k: os.path.join(cache_root, name)
    from ms_pred.glacier import joint_model as gl_jm
    c = torch.load(ckpt or os.path.join(pkg, 'ckpt', 'mirror.pt'), map_location='cpu', weights_only=True)
    sd = c['state_dict']
    hp = {k: v for k, v in dict(c['hyper_parameters']).items() if not str(k).startswith('_')}
    check_onehot_tables(sd)
    m = gl_jm.JointModel(**hp)
    m.load_state_dict(sd, strict=True)
    m = m.to(dev).eval()
    m.freeze()
    m._predict_prepared = True
    log('Mirror loaded:', f'{sum(p.numel() for p in m.parameters()):,} params', str(c.get('source', ''))[:120])
    return m


def canon(smi, valid_atoms):
    """= OnlineMirror.canon / score_mirror.canon: None = rejected (invalid SMILES, > 100 heavy atoms, element outside
    VALID_ATOM_NUM)."""
    from rdkit import Chem
    try:
        m = Chem.MolFromSmiles(smi)
        if m is None or m.GetNumHeavyAtoms() > MAX_ATOMS: return None
        if any(a.GetAtomicNum() not in valid_atoms for a in m.GetAtoms()): return None
        return Chem.MolToSmiles(Chem.RemoveHs(m))
    except Exception:
        return None


def _batch_to_device(batch, device):
    """= ms_pred.glacier.predict_smis_joint._batch_to_device."""
    import torch
    for k in batch:
        v = batch[k]
        if isinstance(v, torch.Tensor):
            batch[k] = v.to(device, non_blocking=True)
        elif k == 'graphormer_input' and v is not None:
            for gk in v:
                v[gk] = v[gk].to(device, non_blocking=True)
    return batch


def _to_np(x):
    """tensors -> numpy (cheap, picklable without torch shared-memory handles); dicts / lists recursed."""
    import torch
    if isinstance(x, torch.Tensor):
        return ('__t__', x.numpy())
    if isinstance(x, dict):
        return {k: _to_np(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)) and x and any(isinstance(v, torch.Tensor) for v in x):
        return type(x)(_to_np(v) for v in x)
    return x


def _from_np(x):
    import torch
    if isinstance(x, tuple) and len(x) == 2 and x[0] == '__t__':
        return torch.from_numpy(x[1])
    if isinstance(x, dict):
        return {k: _from_np(v) for k, v in x.items()}
    return x


_WORKER = {}


def _worker_init(model_hp, valid_atoms):
    """pool worker: its own TreeProcessor (CPU only, one thread); the featurisation is adduct-independent except `adduct_mass_shift`, so a '[M+H]+' tree stands for all adducts."""
    import torch
    torch.set_num_threads(1)
    from ms_pred.glacier import dataset as gl_ds
    _WORKER['tp'] = gl_ds.TreeProcessor(pe_embed_k=model_hp['pe_embed_k'], root_encode='graphormer', embed_elem_group=model_hp['embed_elem_group'],
                                        multi_hop_max_dist=model_hp['multi_hop_max_dist'])
    _WORKER['valid'] = valid_atoms
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')


def _featurize_one(raw):
    """raw SMILES -> (raw, canonical | None, features | None); canon() and Featurizer's featurize_tree, executed in a worker."""
    c = canon(raw, _WORKER['valid']) if isinstance(raw, str) and raw else None
    if c is None:
        return raw, None, None
    try:
        feat = _WORKER['tp'].featurize_tree({'root_canonical_smiles': c, 'adduct': '[M+H]+', 'collision_energy': 0.0}, include_inten_targs=False, include_frag_targs=False)
        return raw, c, _to_np(feat)
    except Exception as e:
        return raw, c, 'ERR ' + repr(e)[:160]


class Featurizer:
    """v2: features are cached per CANONICAL SMILES (adduct-independent: `adduct_mass_shift` is the only adduct-dependent field of featurize_tree and is rebuilt per job);
    featurisation runs in a worker pool (`submit` / `collect`), the main process only assembles items and collates."""

    def __init__(self, model, hp, valid_atoms, workers, cache=60000):
        from ms_pred.glacier import dataset as gl_ds
        import ms_pred.common as common
        self.common = common
        self.collate = gl_ds.IntenDataset.collate_fn
        self.cache = OrderedDict(); self.cap = cache
        self.workers = workers
        self.hp = {k: hp[k] for k in ('pe_embed_k', 'embed_elem_group', 'multi_hop_max_dist')}
        self.valid = valid_atoms
        self.pool = None
        self.tp = None
        if workers > 0:
            self.pool = mp.get_context('fork').Pool(workers, initializer=_worker_init, initargs=(self.hp, valid_atoms))
        else:
            _worker_init(self.hp, valid_atoms)
        self.n_feat = 0

    def close(self):
        if self.pool is not None:
            self.pool.close(); self.pool.join(); self.pool = None

    def submit(self, raws):
        """async featurisation of raw SMILES: returns a handle for `collect`."""
        raws = list(raws)
        if self.pool is None:
            return ('sync', raws)
        return ('async', self.pool.map_async(_featurize_one, raws, chunksize=max(1, min(64, len(raws) // (4 * self.workers) or 1))))

    def collect(self, handle):
        """-> {raw: canonical | None}; fills the feature cache (feature failures are stored as None)."""
        kind, h = handle
        res = h.get() if kind == 'async' else [_featurize_one(r) for r in h]
        canon_of = {}
        for raw, c, feat in res:
            canon_of[raw] = c
            if c is None:
                continue
            if isinstance(feat, str) or feat is None:
                self.cache[c] = None
            else:
                self.cache[c] = feat
            self.n_feat += 1
        while len(self.cache) > self.cap:
            self.cache.popitem(last=False)
        return canon_of

    def have(self, c):
        return c in self.cache

    def n_atoms_of(self, c):
        f = self.cache.get(c)
        return int(f['masses'][1].shape[0]) if f else 0

    def item(self, smi_c, adduct, ce, instr, name=''):
        common = self.common
        feat = self.cache.get(smi_c)
        if feat is None:
            raise KeyError(f'no features for {smi_c[:60]}')
        feat = dict(_from_np(feat))
        feat['adduct_mass_shift'] = np.array([common.ion2mass[adduct], -common.ELECTRON_MASS if common.is_positive_adduct(adduct) else common.ELECTRON_MASS])
        feat['collision_energy'] = ce
        it = {'name': name, 'adduct': common.ion2onehot_pos[adduct], 'precursor': 0.0,
              'instrument': common.instrument2onehot_pos.get(instr, common.instrument2onehot_pos.get('Orbitrap', 0))}
        it.update(feat)
        return it


class Predictor:
    def __init__(self, model, dev, bs, log, batching='atoms', featurizer=None, amp='none'):
        self.m, self.dev, self.bs, self.log, self.batching = model, dev, bs, log, batching
        self.fz = featurizer
        self.amp = amp
        self.prefetch = True
        self.pcache = OrderedDict()   # (canonical, adduct, token, ce) -> prep()-ed prediction (mz f64, it f64) | None
        self.n_pred = 0; self.n_fail = 0; self.n_feat_fail = 0; self.n_hit = 0
        self.t_pred = 0.0; self.t_feat = 0.0; self.t_gpu = 0.0; self.t_post = 0.0; self.last_err = ''

    def n_atoms(self, c):
        return self.fz.n_atoms_of(c)

    def _prepare(self, keys):
        """CPU part of a batch (thread-safe): assemble items from the feature cache and collate. -> (items_idx, collated batch | None, n_feat_fail)"""
        items, idx, nfail = [], [], 0
        for n, (c, ad, ins, ce) in enumerate(keys):
            try:
                items.append(self.fz.item(c, ad, float(ce), ins)); idx.append(n)
            except Exception as e:                       # no features (featurisation failure) -> that job only
                nfail += 1
                if nfail + self.n_feat_fail <= 5:
                    self.log('no features', c[:80], ad, repr(e)[:160])
        batch = self.fz.collate(items) if items else None
        return idx, batch, nfail

    def _run(self, keys, prepared=None):
        import torch
        outs = [None] * len(keys)
        t0 = time.time()
        idx, batch, nfail = prepared if prepared is not None else self._prepare(keys)
        self.n_feat_fail += nfail
        if batch is not None:
            batch = _batch_to_device(batch, self.dev)
            t1 = time.time(); self.t_feat += t1 - t0
            if self.amp != 'none' and self.dev.startswith('cuda'):
                with torch.autocast('cuda', dtype=torch.float16 if self.amp == 'fp16' else torch.bfloat16):
                    res = self.m.predict_inten_frag_batch_sparse(batch, sparse_k=SPARSE_K)
            else:
                res = self.m.predict_inten_frag_batch_sparse(batch, sparse_k=SPARSE_K)
            if self.dev.startswith('cuda'):
                torch.cuda.synchronize()
            t2 = time.time(); self.t_gpu += t2 - t1
            for j, n in enumerate(idx):
                count = int(res['counts'][j])
                mz = np.asarray(res['masses'][j][:count], dtype=np.float64); inten = np.asarray(res['intens'][j][:count], dtype=np.float64)
                keep = inten > 0; order = np.argsort(mz[keep])
                outs[n] = prep(mz[keep][order], inten[keep][order])
            self.t_post += time.time() - t2
        return outs

    def _safe(self, keys, prepared=None):
        import torch
        try:
            return self._run(keys, prepared)
        except Exception as e:
            self.last_err = repr(e)[:300]
            self.log('batch fail -> split', len(keys), repr(e)[:160])
            if self.dev != 'cpu':
                torch.cuda.empty_cache()
            if 'out of memory' in str(e).lower() and len(keys) > 4:     # GPU tight: smaller batches from now on
                nb = max(4, len(keys) // 2)                              # half of the size that FAILED (ice_runner)
                if nb < self.bs:
                    self.log(f'OOM -> max batch {self.bs} -> {nb}')
                    self.bs = nb
        if len(keys) == 1:
            return [None]
        out = []
        cs = max(1, len(keys) // 4)
        for c0 in range(0, len(keys), cs):
            out.extend(self._safe(keys[c0:c0 + cs]))
        return out

    def get(self, key):
        v = self.pcache.get(key, False)
        if v is not False:
            self.pcache.move_to_end(key)
        return None if v is False else v

    def have(self, key):
        return key in self.pcache

    def predict(self, jobs, deadline):
        """jobs: iterable of (canonical, adduct, token, ce); the features of every canonical must already be in the featurizer cache. Fills self.pcache. False if the deadline stopped it."""
        jobs = set(jobs)
        todo = {j for j in jobs if j not in self.pcache}
        self.n_hit += len(jobs) - len(todo)
        keys = sorted(todo, key=lambda k: (self.n_atoms(k[0]), k[0], k[1], k[2], k[3]))
        t0 = time.time()
        batches, i = [], 0
        while i < len(keys):
            if self.batching == 'fixed':
                bs = self.bs
            else:
                L = max(self.n_atoms(k[0]) for k in keys[i:i + self.bs])
                bs = batch_size_for(L, self.bs, self.bs * ATOM_BUDGET_PER_BS)
            batches.append(keys[i:i + bs]); i += len(batches[-1])
        from concurrent.futures import ThreadPoolExecutor
        ex = ThreadPoolExecutor(1) if self.prefetch else None
        fut = ex.submit(self._prepare, batches[0]) if (ex and batches) else None
        try:
            for bi, sub in enumerate(batches):
                if time.time() > deadline:
                    self.t_pred += time.time() - t0
                    return False
                prepared = None
                if fut is not None:
                    try:
                        prepared = fut.result()
                    except Exception:
                        prepared = None
                    fut = ex.submit(self._prepare, batches[bi + 1]) if bi + 1 < len(batches) else None   # collate the next batch while the GPU works on this one
                outs = self._safe(sub, prepared)
                for k, o in zip(sub, outs):
                    self.pcache[k] = o
                    self.n_pred += 1; self.n_fail += int(o is None)
                while len(self.pcache) > PCACHE_MAX:
                    self.pcache.popitem(last=False)
                if self.n_pred >= FAILFAST_N and self.n_fail == self.n_pred:
                    raise RuntimeError(f'first {self.n_pred} predictions all failed -> abort; last error: {self.last_err}')
        finally:
            if ex is not None:
                ex.shutdown(wait=False, cancel_futures=True)
        self.t_pred += time.time() - t0
        return True


# ------------------------------------------------------------------------------------------------ scoring ----------
def molecule_plan(mol, supported, allowed, stats):
    """spectra -> list of plan dicts (supported + usable only); counts unsupported / empty spectra in `stats`."""
    out = []
    for sp in mol.get('spectra') or []:
        stats['n_spectra'] += 1
        try:
            kind, p = prepare_spectrum(sp, supported, allowed)
        except Exception as e:
            stats['n_spectra_bad'] += 1
            if len(stats['errors']) < 5:
                stats['errors'].append(f'{mol.get("mid")}: spectrum {repr(e)[:160]}')
            continue
        if kind == 'ok':
            out.append(p)
        elif kind == 'unsupported':
            stats['unsupported'][p] = stats['unsupported'].get(p, 0) + 1
        else:
            stats['n_spectra_empty'] += 1
    return out


def job_key(c, p):
    return (c, p['adduct'], p['token'], p['ce'])


def score_molecule(plan, cands_c, pred):
    """cands_c: {raw smiles: canonical}.  -> ({raw: score|None}, {raw: set(adducts that contributed a sim)})."""
    res, contrib = {}, {}
    sc_cache = {}
    for raw, c in cands_c.items():
        if c in sc_cache:
            res[raw], contrib[raw] = sc_cache[c]
            continue
        sims, used = [], set()
        for p in plan:
            pr = pred.get(job_key(c, p))
            if pr is None:
                continue
            s = entropy_sim(pr, p['q'])
            if math.isfinite(s):
                sims.append(s); used.add((p['adduct'], p['pol']))
        sc_cache[c] = (float(np.mean(sims)) if sims else None, used)
        res[raw], contrib[raw] = sc_cache[c]
    return res, contrib


def new_counts():
    return dict(n_spectra=0, n_mols_covered=0, n_mols_scored=0, n_cands_scored=0)


# ---------------------------------------------------------------------------------------------------- main ---------
def parse(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[1])
    ap.add_argument('pkg'); ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--device', default='cuda', help='cuda | cpu (cuda falls back to cpu when unavailable)')
    ap.add_argument('--budget', type=float, default=0.0, help='wall-clock budget in s for the whole run (0 = none)')
    ap.add_argument('--site', default=os.environ.get('ICE_SITE', '/tmp/ice_site'),
                    help="dir of the offline wheel install (the ICE runner's; filled here if missing); 'none' = current env")
    ap.add_argument('--wheels', default=None, help='dir with the casmi26-iceberg *.whl.ice (used only if --site is not ready)')
    ap.add_argument('--bs', type=int, default=32, help='max prediction batch (--batching atoms: auto-reduced for large molecules)')
    ap.add_argument('--batching', choices=('atoms', 'fixed'), default='atoms',
                    help="atoms: batch = min(bs, bs*1600//N^2) (T4-safe, default); fixed: exactly bs per batch (harness)")
    ap.add_argument('--chunk-jobs', type=int, default=3000, help='predictions per chunk (checkpoint granularity)')
    ap.add_argument('--threads', type=int, default=0, help='torch CPU threads (0 = torch default)')
    ap.add_argument('--memfrac', type=float, default=0.0, help='torch.cuda per-process memory fraction (0 = none)')
    ap.add_argument('--nondeterministic', dest='deterministic', action='store_false',
                    help='do not enable torch deterministic algorithms')
    ap.add_argument('--any-rdkit', action='store_true', help='accepted for CLI compatibility (any RDKit is accepted by default)')
    ap.add_argument('--strict-rdkit', action='store_true', help='error unless RDKit is 2025.03.x (the champion runner behaviour)')
    ap.add_argument('--adducts', default=None,
                    help="comma list restricting the supported adducts, or 'trained' = the 8 adducts with EXP016 training data "
                         "(default: every key of ms_pred.common.ion2onehot_pos)")
    ap.add_argument('--ckpt', default=None, help='checkpoint file (default <pkg>/ckpt/mirror.pt)')
    ap.add_argument('--workers', type=int, default=min(8, os.cpu_count() or 1), help='featurisation worker processes (0 = in-process, v1 behaviour)')
    ap.add_argument('--amp', choices=('none', 'fp16', 'bf16'), default='none', help='torch.autocast for the forward pass (default none = fp32, the EXP016 harness semantics)')
    ap.add_argument('--cache-size', type=int, default=60000, help='feature cache entries (canonical SMILES)')
    ap.add_argument('--quiet', action='store_true')
    return ap.parse_args(argv)


def main(argv=None):
    a = parse(argv)
    if a.deterministic:                                          # before torch / CUDA initialise
        os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    log = Log(a.quiet)
    t_start = time.time()
    deadline = t_start + a.budget if a.budget > 0 else float('inf')
    meta = dict(model='mirror', runner=RUNNER_VERSION, status='init', n_mols=0, n_mols_scored=0, n_mols_covered=0,
                n_cands=0, n_scored=0, errors=[])
    try:
        mols = json.load(open(a.inp))
    except Exception as e:
        meta.update(status='bad_input', errors=[repr(e)[:500]])
        write_json(a.out, {}); write_json(a.out + '.meta.json', meta)
        return 0
    result = {}
    for mol in mols:
        result[str(mol.get('mid'))] = {c: None for c in (mol.get('cands') or [])}
    meta.update(n_mols=len(result), n_cands=sum(len(v) for v in result.values()))
    write_json(a.out, result)                                    # valid (all-null) output from the start
    counts = {'adduct': {}, 'polarity': {}}                      # {ad / pol: new_counts()}
    stats = dict(n_spectra=0, n_spectra_bad=0, n_spectra_empty=0, unsupported={}, errors=[])
    ce_stats = dict(n_ce_nan_filled=0, n_ce_clipped=0)
    tok_stats = {}

    def done(status):
        meta.update(status=status, seconds=round(time.time() - t_start, 2), log_tail=log.lines[-40:])
        meta.update(n_spectra=stats['n_spectra'], n_spectra_covered=sum(c['n_spectra'] for c in counts['adduct'].values()),
                    n_spectra_unsupported=sum(stats['unsupported'].values()), n_spectra_empty=stats['n_spectra_empty'],
                    n_spectra_bad=stats['n_spectra_bad'], unsupported_adducts=stats['unsupported'],
                    by_adduct=counts['adduct'], by_polarity=counts['polarity'], instrument_tokens=tok_stats, **ce_stats)
        meta['errors'] = (meta['errors'] + stats['errors'])[:30]
        write_json(a.out, result); write_json(a.out + '.meta.json', meta)
        log('status', status, {k: meta.get(k) for k in ('n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored')})
        return 0

    try:
        meta['rdkit'] = setup_env(a, log)
        import torch
        meta['torch'] = torch.__version__
        dev = a.device
        if dev.startswith('cuda') and not torch.cuda.is_available():
            log('cuda unavailable -> cpu'); dev = 'cpu'
        meta['device'] = dev
        if a.threads > 0:
            torch.set_num_threads(a.threads)
        if dev.startswith('cuda') and a.memfrac > 0:
            torch.cuda.set_per_process_memory_fraction(a.memfrac)
        if a.deterministic:
            torch.use_deterministic_algorithms(True, warn_only=True)
            torch.backends.cudnn.benchmark = False
        pkg = os.path.abspath(a.pkg)
        import ms_pred.common as common
        from rdkit import RDLogger
        RDLogger.DisableLog('rdApp.*')
        supported = set(common.ion2onehot_pos)
        allowed = None
        if a.adducts:
            allowed = set(TRAINED_ADDUCTS) if a.adducts.strip().lower() == 'trained' else {x.strip() for x in a.adducts.split(',') if x.strip()}
        meta['adducts_supported'] = sorted(supported if allowed is None else supported & allowed)
        meta['adducts_trained_exp016'] = [x for x in TRAINED_ADDUCTS if x in meta['adducts_supported']]
        valid_atoms = set(common.chem_utils.VALID_ATOM_NUM)
        _ck = torch.load(a.ckpt or os.path.join(pkg, 'ckpt', 'mirror.pt'), map_location='cpu', weights_only=True)
        _hp = dict(_ck['hyper_parameters']); del _ck
        fz = Featurizer(None, _hp, valid_atoms, a.workers, a.cache_size)    # forks the featurisation workers BEFORE any CUDA context exists
        model = load_model(pkg, dev, log, a.ckpt)
        meta['t_load'] = round(time.time() - t_start, 2)
        meta.update(batching=a.batching, bs=a.bs, chunk_jobs=a.chunk_jobs, deterministic=bool(a.deterministic), workers=a.workers, amp=a.amp)
        log(f'model loaded on {dev} (rdkit {meta["rdkit"]}, torch {torch.__version__}, numba {HAVE_NUMBA}, '
            f'threads {torch.get_num_threads()})')
        pred = Predictor(model, dev, a.bs, log, a.batching, fz, a.amp)
        # plan every molecule (cheap), then predict chunk by chunk in input order
        plans = {}
        for mol in mols:
            mid = str(mol.get('mid'))
            try:
                plans[mid] = molecule_plan(mol, supported, allowed, stats)
            except Exception as e:
                meta['errors'].append(f'{mid}: plan {repr(e)[:200]}'); plans[mid] = []
        meta['n_mols_covered'] = sum(1 for p in plans.values() if p)
        for mid, plan in plans.items():
            seen_ad, seen_pol = set(), set()
            for p in plan:
                for tab, k in ((counts['adduct'], p['adduct']), (counts['polarity'], p['pol'])):
                    c = tab.setdefault(k, new_counts()); c['n_spectra'] += 1
                if p['adduct'] not in seen_ad:
                    counts['adduct'][p['adduct']]['n_mols_covered'] += 1; seen_ad.add(p['adduct'])
                if p['pol'] not in seen_pol:
                    counts['polarity'][p['pol']]['n_mols_covered'] += 1; seen_pol.add(p['pol'])
                ce_stats['n_ce_nan_filled'] += int(p['ce_filled']); ce_stats['n_ce_clipped'] += int(p['ce_clipped'])
                tok_stats[p['token']] = tok_stats.get(p['token'], 0) + 1
        canon_of = {}                                           # raw smiles -> canonical | None
        # Phase A: split the molecules (in input order) into chunks of >= chunk_jobs estimated jobs
        chunks, cur, cur_est = [], [], 0
        for mol in mols:
            mid = str(mol.get('mid'))
            if not plans.get(mid):
                continue                                         # no supported spectrum / empty spectra list -> null
            cands = list(dict.fromkeys(mol.get('cands') or []))
            if not cands:
                continue
            cur.append((mid, cands)); cur_est += len(cands) * len(plans[mid])
            if cur_est >= a.chunk_jobs:
                chunks.append(cur); cur, cur_est = [], 0
        if cur:
            chunks.append(cur)

        def raws_of(chunk):
            out = {}
            for _, cands in chunk:
                for c in cands:
                    if c not in canon_of and c not in out:
                        out[c] = None
            return list(out)

        def score_chunk(chunk, chunk_jobs, t0):
            for mid, cands_c in chunk:
                try:
                    sc, contrib = score_molecule(plans[mid], cands_c, pred)
                    result[mid].update(sc)
                    meta['n_mols_scored'] += 1
                    meta['n_scored'] += sum(v is not None for v in sc.values())
                    seen_ad, seen_pol = set(), set()
                    for raw, used in contrib.items():
                        ads = {x[0] for x in used}; pols = {x[1] for x in used}
                        for ad in ads:
                            counts['adduct'][ad]['n_cands_scored'] += 1
                        for pl in pols:
                            counts['polarity'][pl]['n_cands_scored'] += 1
                    for p in plans[mid]:
                        if p['adduct'] not in seen_ad:
                            counts['adduct'][p['adduct']]['n_mols_scored'] += 1; seen_ad.add(p['adduct'])
                        if p['pol'] not in seen_pol:
                            counts['polarity'][p['pol']]['n_mols_scored'] += 1; seen_pol.add(p['pol'])
                except Exception as e:
                    meta['errors'].append(f'{mid}: score {repr(e)[:200]}')
            write_json(a.out, result)
            log(f'chunk: {len(chunk)} mols {len(chunk_jobs)} jobs {time.time() - t0:.1f}s ({meta["n_mols_scored"]}/{meta["n_mols_covered"]} covered mols scored)')

        stopped = False
        t_wait = 0.0
        try:
            handle = fz.submit(raws_of(chunks[0])) if chunks else None
            for i, chunk_in in enumerate(chunks):
                t0 = time.time()
                canon_of.update(fz.collect(handle))
                t_wait += time.time() - t0
                for c in [c for c, v in canon_of.items() if v is None][:5]:
                    if len(meta['errors']) < 5:
                        meta['errors'].append(f'smiles rejected or not featurised: {str(c)[:100]}')
                nbad = sum(1 for v in canon_of.values() if v is None)
                if nbad >= 50 and nbad == len(canon_of):             # environment problem, not the data
                    raise RuntimeError(f'first {nbad} SMILES all rejected')
                handle = fz.submit(raws_of(chunks[i + 1])) if i + 1 < len(chunks) else None   # featurise the next chunk while the GPU works on this one
                chunk, chunk_jobs = [], set()
                for mid, cands in chunk_in:
                    cands_c = {c: canon_of[c] for c in cands if canon_of.get(c) is not None}
                    if not cands_c:
                        continue
                    chunk.append((mid, cands_c))
                    for c in set(cands_c.values()):
                        for p in plans[mid]:
                            chunk_jobs.add(job_key(c, p))
                if not chunk:
                    continue
                if not pred.predict(chunk_jobs, deadline):
                    stopped = True
                    break
                score_chunk(chunk, chunk_jobs, t0)
        finally:
            fz.close()
        meta['t_wait_features'] = round(t_wait, 2); meta['n_features'] = fz.n_feat
        meta.update(n_pred=pred.n_pred, n_pred_fail=pred.n_fail, n_feat_fail=pred.n_feat_fail, n_pred_cache_hits=pred.n_hit,
                    t_pred=round(pred.t_pred, 2), t_feat=round(pred.t_feat, 2), t_gpu=round(pred.t_gpu, 2),
                    t_post=round(pred.t_post, 2), n_bad_smiles=sum(1 for v in canon_of.values() if v is None),
                    pred_per_s=round(pred.n_pred / max(pred.t_pred, 1e-9), 2), bs_final=pred.bs)
        if dev.startswith('cuda'):
            meta['max_mem_gb'] = round(torch.cuda.max_memory_allocated() / 2 ** 30, 2)
        return done('budget' if stopped else 'ok')
    except BaseException as e:                                  # never crash the notebook
        meta['errors'].append(traceback.format_exc()[-3000:])
        log('ERROR', repr(e)[:300])
        try:
            return done('error')
        except Exception:
            return 2


if __name__ == '__main__':
    sys.exit(main())
