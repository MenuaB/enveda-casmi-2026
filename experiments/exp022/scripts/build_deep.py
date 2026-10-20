"""EXP022 Parts A/C: build the observation notebook and the five deep-probe kernels from the packaged R notebook (exp019-r v1).

    build_deep.py obs --out DIR                         the observation notebook (EXP022_PROBE = "OBS": submission.csv stays R's) + bootstrap assets
                                                        (R's visible fixture copied to every probe_D*.csv); used for the invariance runs and the BENCH run
    build_deep.py final --fixtures DIR --out DIR        the real assets (probe_D1..D5.csv written by the OBS run on the visible fixture) + the five kernels

R's notebook is changed in five places only (asserted cell by cell):
  cell 0   one header line,
  cell 5   the fast-path guard: the fixture dataset is `exp022-probe-assets`, the fixture file is `probe_{EXP022_PROBE}.csv`, and the one constant `EXP022_PROBE`,
  cell 9   engine 2's runner: AFTER it has written R's eng_lists.json, it also writes its blend order to 300 raw entries (eng_lists_deep.json),
  cell 16  engine 1: after R's top-60 loop of a molecule, its full ranker order is read into pool / generated lists (own try block, own names),
  cell 25  NEW: the observation stage (exp022_deep.py embedded verbatim, hash checked) and, in a D kernel, the probe row file as submission.csv.
The PubChem channel is not touched: its deep order is rebuilt in cell 25 from the channel's own S0 cache (exp013_s0_cache.npz).
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
R_DIR = D19 / "package/r_final"
R_NB = R_DIR / "kaggle/exp019_r.ipynb"
R_FIXTURE = R_DIR / "fixture_r/fixture_R.csv"
MODULE = REPO / "experiments/exp022/exp022_deep.py"
PROBES = {"D1": "CAT-A", "D2": "CAT-B", "D3": "GEN", "D4": "PC", "D5": "CAT-A-WEAK"}
DATASET = "exp022-probe-assets"
E1_DEPTH, GEN_DEPTH, E2_RAW, PC_RAW = 150, 80, 200, 150   # PC_RAW: first round; the PubChem walk is extended in rounds (see cell 25)

CELL16_ANCHORS = [
    ("    BASE, n_err = {}, 0\n",
     "    BASE, n_err = {}, 0\n"
     f"    EXP022_E1, EXP022_E1_ERRORS, EXP022_E1_DEPTH, EXP022_GEN_DEPTH = {{}}, [], {E1_DEPTH}, {GEN_DEPTH}   # EXP022 observation (read-only capture)\n"),
    ("                        if len(smis) >= TOPN: break\n",
     "                        if len(smis) >= TOPN: break\n"
     "                    try:   # EXP022 observation: engine 1's full ranker order -> pool / generated lists (reads C and order only)\n"
     "                        _p22, _g22, _sp22, _sg22 = [], [], set(), set()\n"
     "                        for _i22 in order:\n"
     "                            _k22 = C.key[_i22]\n"
     "                            if int(C.pid[_i22]) >= 0:\n"
     "                                if _k22 not in _sp22 and len(_p22) < EXP022_E1_DEPTH:\n"
     "                                    _sp22.add(_k22); _p22.append(str(C.smiles[_i22]))\n"
     "                            elif _k22 not in _sg22 and len(_g22) < EXP022_GEN_DEPTH:\n"
     "                                _sg22.add(_k22); _g22.append(str(C.smiles[_i22]))\n"
     "                            if len(_p22) >= EXP022_E1_DEPTH and len(_g22) >= EXP022_GEN_DEPTH:\n"
     "                                break\n"
     "                        _pid22 = np.asarray(C.pid)\n"
     "                        EXP022_E1[str(mid)] = {'pool': _p22, 'gen': _g22, 'n_scored': int(len(order)), 'n_pool_rows': int((_pid22 >= 0).sum()), 'n_gen_rows': int((_pid22 < 0).sum())}\n"
     "                    except Exception as _e22:\n"
     "                        EXP022_E1_ERRORS.append((str(mid), repr(_e22)))\n"),
]

E2_ANCHOR = "    json.dump(res, open(out, 'w'))\n"
E2_DEEP = (
    "    json.dump(res, open(out, 'w'))\n"
    "    try:   # EXP022 observation: engine 2's blend order extended (R's eng_lists.json above is already written)\n"
    "        deep = {}\n"
    "        for r in recs:\n"
    "            mid = r['mid']\n"
    "            if mid not in bl:\n"
    "                continue\n"
    f"            o22 = np.argsort(-bl[mid], kind='mergesort')[:{E2_RAW}]\n"
    "            seen22, smis22 = set(), []\n"
    "            for c in r['cand'][o22]:\n"
    "                s = str(E.POOL['smiles'][c])\n"
    "                if s not in seen22:\n"
    "                    seen22.add(s); smis22.append(s)\n"
    "            deep[str(mid)] = smis22\n"
    "        json.dump(deep, open(out[:-5] + '_deep.json', 'w'))\n"
    "        print('EXP022 engine-2 deep lists', len(deep), flush=True)\n"
    "    except Exception as e22:\n"
    "        print('EXP022 engine-2 deep lists FAILED', repr(e22), flush=True)\n"
)

PROBE_CELL = r'''if not EXP017_FAST_COMMIT:
    # EXP022 observation stage + deep probe. R's final lists (cells 2-24) are complete and validated before this cell (submission_R.csv); this cell reads
    # them and the stages' outputs, builds the deep orders (CAT, GEN, PC; each excludes R's final 25) and, in a D kernel, writes that probe's rows as submission.csv.
    import gc as _gc22, resource as _res22, multiprocessing as _mp22, signal as _sig22, shutil as _sh22
    def _rss22():
        for _l in open('/proc/self/status'):
            if _l.startswith('VmRSS'):
                return int(_l.split()[1]) // 1024
    def _peak22():
        return round(_res22.getrusage(_res22.RUSAGE_SELF).ru_maxrss / 1024), round(_res22.getrusage(_res22.RUSAGE_CHILDREN).ru_maxrss / 1024)
    _t22 = time.time()
    _tm22 = {}
    _mem22 = {'rss_mb_at_start': _rss22(), 'peak_self_mb_at_start': _peak22()[0], 'peak_children_mb_at_start': _peak22()[1]}
    EXP022_PC_RAW, EXP022_PC_MIN, EXP022_PC_CAP, EXP022_KEY_TIMEOUT = __PC_RAW__, 60, 3000, 120
    EXP022_SRC = __SRC__
    EXP022_SRC_SHA256 = '__SHA__'
    if hashlib.sha256(EXP022_SRC.encode()).hexdigest() != EXP022_SRC_SHA256:
        raise RuntimeError('EXP022 deep module source hash mismatch')
    _x22 = {}
    exec(compile(EXP022_SRC, 'exp022_deep.py', 'exec'), _x22)
    if EXP022_PROBE != 'OBS' and EXP022_PROBE not in _x22['PROBES']:
        raise RuntimeError(f'EXP022 unknown probe {EXP022_PROBE}')
    for _n22 in ('E', 'V', 'L', 'bank', 'RK', 'RK_B', 'tfp'):
        globals().pop(_n22, None)
    _gc22.collect()
    try:
        torch.cuda.empty_cache()
    except Exception:
        pass
    _mem22['rss_mb_after_free'] = _rss22()
    _ids22 = [str(m) for m in pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id]
    _r22 = pd.read_csv('submission_R.csv')
    if sha256('submission_R.csv') != sha256('submission.csv') or [str(m) for m in _r22.molecule_id] != _ids22:
        raise RuntimeError('EXP022: submission.csv is not the validated R output')
    _rows22 = {str(m): [x for x in str(s).split(';') if x] for m, s in zip(_r22.molecule_id, _r22.smiles)}
    if EXP022_E1_ERRORS:
        raise RuntimeError(f'EXP022 engine-1 capture failed for {len(EXP022_E1_ERRORS)} molecules: {EXP022_E1_ERRORS[:3]}')
    _e1_22 = {str(m): v for m, v in EXP022_E1.items()}
    _e2_22 = json.load(open('/kaggle/working/eng_lists_deep.json'))
    _pool22 = set(map(str, P.key))
    globals().pop('P', None)
    _lib22 = {}
    for _m in _ids22:
        _b = BASE.get(_m)
        _lib22[_m] = float(_b[2]) if _b else 0.0
    # the PubChem channel's order rebuilt from its own S0 cache: pass-2 indices and f.z, z-scored plus POP_LAM * popularity, stable descending
    _cz22 = np.load('/kaggle/working/exp013_s0_cache.npz')
    _cm22, _ct22, _co22, _ci22, _cs22 = [str(m) for m in _cz22['mids']], _cz22['targets'], _cz22['s0_offsets'], _cz22['s0_indices'], _cz22['s0_scores']
    _pcm22 = np.load(os.path.join(PC_DIR, 'pc_mass.npy'), mmap_mode='r')
    _pco22 = np.load(os.path.join(PC_DIR, 'pc_off.npy'), mmap_mode='r')
    _pcb22 = np.load(os.path.join(PC_DIR, 'pc_smiles.npy'), mmap_mode='r')
    _popdir22, _poplam22 = os.environ['CASMI_POP_DIR'], float(os.environ['CASMI_POP_LAM'])
    _ls22 = np.load(os.path.join(_popdir22, 'pc_lsid.npy'), mmap_mode='r')
    _lp22 = np.load(os.path.join(_popdir22, 'pc_lpmid.npy'), mmap_mode='r')
    _pcsel22, _pcraw22 = {}, {}
    for _j, _m in enumerate(_cm22):
        _idx = np.asarray(_ci22[_co22[_j]:_co22[_j + 1]], np.int64)
        if not len(_idx):
            _pcsel22[_m] = (0, _idx)
            continue
        _tg = float(_ct22[_j]); _tol = _tg * 10.0 * 1e-6
        _a = int(np.searchsorted(_pcm22, _tg - _tol, 'left')); _b = int(np.searchsorted(_pcm22, _tg + _tol, 'right'))
        _pop = np.asarray(_ls22[_a:_a + (_b - _a)], np.float32) + np.asarray(_lp22[_a:_a + (_b - _a)], np.float32)
        _pcsel22[_m] = (_a, _idx[_x22['pc_channel_order'](_cs22[_co22[_j]:_co22[_j + 1]], _pop[_idx], _poplam22)])
    def _pcdecode22(_m, _lo, _hi):
        _a, _sel = _pcsel22[_m]
        return [bytes(_pcb22[int(_pco22[_a + _i]):int(_pco22[_a + _i + 1])]).decode('ascii') for _i in _sel[_lo:_hi]]
    for _m in _pcsel22:
        _pcraw22[_m] = _pcdecode22(_m, 0, EXP022_PC_RAW)
    _tm22['gather_s'] = round(time.time() - _t22, 1)
    _mem22['rss_mb_after_gather'] = _rss22()
    # official identity (cell 22's verbatim metric function via its lru-cached metric_identity: stereo stripped, tautomer canonical, InChIKey14), in parallel
    def _alarm22(*_args):
        raise TimeoutError('EXP022 key timeout')
    def _key22(_s):
        _old = _sig22.signal(_sig22.SIGALRM, _alarm22)
        _sig22.alarm(EXP022_KEY_TIMEOUT)
        try:
            _mi = metric_identity(_s)
            return _s, (_mi[0] if _mi else None), False
        except TimeoutError:
            return _s, None, True
        finally:
            _sig22.alarm(0)
            _sig22.signal(_sig22.SIGALRM, _old)
    _workers22 = max(1, min(8, len(os.sched_getaffinity(0))))
    _keyof22, _timeouts22 = {}, []
    def _keys22(_values):
        _todo = sorted(set(_values) - set(_keyof22))
        if not _todo:
            return
        with _mp22.get_context('fork').Pool(_workers22) as _pl22:
            for _s, _k, _to in _pl22.imap_unordered(_key22, _todo, chunksize=16):
                _keyof22[_s] = _k
                if _to:
                    _timeouts22.append(_s)
    _tk22 = time.time()
    _need22 = set()
    for _m in _ids22:
        _need22.update(_rows22[_m]); _need22.update(_e2_22.get(_m, [])); _need22.update(_pcraw22.get(_m, []))
        _need22.update((_e1_22.get(_m) or {}).get('pool', [])); _need22.update((_e1_22.get(_m) or {}).get('gen', []))
    _keys22(_need22)
    # the PubChem walk is extended in rounds where heavy stereo/tautomer duplication leaves fewer than EXP022_PC_MIN listed identities (cap EXP022_PC_CAP raw)
    _pcrounds22 = []
    for _lim in (500, 1200, 2000, EXP022_PC_CAP):
        _short = [_m for _m in _pcsel22 if len(_pcraw22[_m]) < len(_pcsel22[_m][1]) and len(_x22['pc_walk'](_pcraw22[_m], _keyof22, _pool22, EXP022_PC_MIN)) < EXP022_PC_MIN]
        if not _short:
            break
        for _m in _short:
            _pcraw22[_m] = _pcraw22[_m] + _pcdecode22(_m, len(_pcraw22[_m]), _lim)
        _keys22([_v for _m in _short for _v in _pcraw22[_m]])
        _pcrounds22.append({'limit': _lim, 'molecules': len(_short)})
    _tm22['keys_s'] = round(time.time() - _tk22, 1)
    _mem22['rss_mb_after_keys'] = _rss22()
    _deep22, _probe22, _stats22 = _x22['build_deep'](_rows22, _ids22, _keyof22, _e1_22, _e2_22, _pcraw22, _pool22, _lib22)
    # diagnostic: the rebuilt PubChem walk reproduces the channel's own listed 25 as written by pc_runner (pc_lists.json; the in-memory PC is re-ranked later
    # by cell 18), keys differing only where stereo stripping changes an identity
    _pcfile22 = json.load(open('/kaggle/working/pc_lists.json'))
    _pcagree22 = sum(1 for _m in _ids22 if [v for v, _ in _x22['pc_walk'](_pcraw22.get(_m, []), _keyof22, _pool22, 25)] == list(((_pcfile22.get(_m) or {}).get('pc') or [])[:25]))
    del _pcfile22
    _hashes22 = {}
    for _p in _x22['PROBES']:
        pd.DataFrame(_probe22[_p], columns=['molecule_id', 'smiles']).to_csv(f'probe_{_p}.csv', index=False)
        _hashes22[_p] = sha256(f'probe_{_p}.csv')
    json.dump(_deep22, open('exp022_deep_lists.json', 'w'))
    if EXP022_PROBE != 'OBS':
        _sh22.copyfile(f'probe_{EXP022_PROBE}.csv', 'submission.csv')
    _out22 = pd.read_csv('submission.csv')
    if list(_out22.columns) != ['molecule_id', 'smiles'] or [str(m) for m in _out22.molecule_id] != _ids22 or not all(1 <= len([x for x in str(s).split(';') if x]) <= 25 for s in _out22.smiles):
        raise RuntimeError('EXP022: submission.csv failed validation')
    if EXP022_PROBE == 'OBS' and sha256('submission.csv') != sha256('submission_R.csv'):
        raise RuntimeError('EXP022: the observation stage changed R output')
    _tm22['total_s'] = round(time.time() - _t22, 1)
    _mem22['peak_self_mb_at_end'], _mem22['peak_children_mb_at_end'] = _peak22()
    _mem22['rss_mb_at_end'] = _rss22()
    _receipt22 = {'experiment': 'EXP022', 'probe': EXP022_PROBE, 'probe_name': _x22['PROBE_NAMES'].get(EXP022_PROBE, 'observation only'), 'status': 'ok', 'path': 'full',
                  'r_output_sha256': sha256('submission_R.csv'), 'probe_sha256': _hashes22, 'submission_sha256': sha256('submission.csv'),
                  'deep_lists_sha256': sha256('exp022_deep_lists.json'), 'module_sha256': EXP022_SRC_SHA256, 'asset_manifest_sha256': EXP017_ASSET_MANIFEST_SHA256,
                  'pool_key_count': len(_pool22), 'keys_computed': len(_keyof22), 'keys_none': sum(v is None for v in _keyof22.values()), 'key_timeouts': len(_timeouts22),
                  'key_timeout_smiles': _timeouts22[:20], 'workers': _workers22, 'pc_prefix_agree': _pcagree22, 'pc_rounds': _pcrounds22, 'pc_raw_mean': round(float(np.mean([len(v) for v in _pcraw22.values()])), 1) if _pcraw22 else 0, 'pc_cache_molecules': len(_cm22),
                  'e1_molecules': len(_e1_22), 'e2_molecules': len(_e2_22),
                  'e1_counts': {'n_scored_mean': round(float(np.mean([v['n_scored'] for v in _e1_22.values()])), 1) if _e1_22 else 0,
                                'pool_mean': round(float(np.mean([len(v['pool']) for v in _e1_22.values()])), 1) if _e1_22 else 0,
                                'gen_mean': round(float(np.mean([len(v['gen']) for v in _e1_22.values()])), 1) if _e1_22 else 0},
                  'depths': {'E1_DEPTH': EXP022_E1_DEPTH, 'GEN_DEPTH': EXP022_GEN_DEPTH, 'PC_RAW': EXP022_PC_RAW, 'PC_MIN': EXP022_PC_MIN, 'PC_CAP': EXP022_PC_CAP, 'E2_TOP': _x22['E2_TOP'], 'DEPTH': _x22['DEPTH']},
                  'stats': _stats22, 'memory_mb': _mem22, 'timing_s': _tm22, 'epoch_start': _t22, 'epoch_end': time.time()}
    json.dump(_receipt22, open('exp022_probe_receipt.json', 'w'), indent=2, sort_keys=True)
    print('EXP022 receipt', json.dumps(_receipt22, indent=2, sort_keys=True)[:6000])
'''


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"{what}: expected one match, found {text.count(old)}: {old[:60]!r}")
    return text.replace(old, new)


def write_assets(out: Path, fixtures: Path | None) -> tuple[Path, str]:
    """The private probe-asset dataset: probe_D1..D5.csv (the fast-commit fixtures) and FIXTURE_MANIFEST.json."""
    folder = out / DATASET
    folder.mkdir(parents=True, exist_ok=True)
    for probe in PROBES:
        source = (fixtures / f"probe_{probe}.csv") if fixtures else R_FIXTURE
        shutil.copyfile(source, folder / f"probe_{probe}.csv")
    files = {p.name: {"bytes": p.stat().st_size, "sha256": digest(p)} for p in sorted(folder.iterdir()) if p.name not in ("FIXTURE_MANIFEST.json", "dataset-metadata.json")}
    manifest = {"schema": "exp017-fixture-v1", "experiment": "EXP022", "kind": "final" if fixtures else "bootstrap-placeholder",
                "source_run": str(fixtures) if fixtures else f"placeholder: R's visible output copied to every probe ({R_FIXTURE})", "files": files}
    (folder / "FIXTURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    (folder / "dataset-metadata.json").write_text(json.dumps({
        "title": "EXP022 probe assets", "id": f"menoobedrosian/{DATASET}", "subtitle": "Private EXP022 deep-probe fast-commit fixtures", "licenses": [{"name": "other"}],
        "description": "Private EXP022 assets: each deep probe's own output on the visible fixture, used only for the quota-saving fast commit. Not predictions for hidden data."}, indent=2) + "\n")
    return folder, digest(folder / "FIXTURE_MANIFEST.json")


def runner_literal(cell_source: str) -> str:
    literals = [n.value for n in ast.walk(ast.parse(cell_source)) if isinstance(n, ast.Constant) and isinstance(n.value, str) and "Our engine (two-ranker, BIO + AFIX)" in n.value and "json.dump(res" in n.value]
    if len(literals) != 1:
        raise RuntimeError(f"cell 9: expected one engine-2 runner literal, found {len(literals)}")
    return literals[0]


def patch_runner(cell_source: str) -> str:
    """Engine 2's runner is a string literal in cell 9: edit the string, re-embed it with repr()."""
    runner = runner_literal(cell_source)
    new_runner = once(runner, E2_ANCHOR, E2_DEEP, "engine-2 runner")
    ast.parse(new_runner)
    return once(cell_source, repr(runner), repr(new_runner), "cell 9 literal")


def build_notebook(probe: str, manifest_sha: str, header_note: str) -> dict:
    nb = json.loads(R_NB.read_text())
    if len(nb["cells"]) != 25:
        raise RuntimeError("unexpected R notebook cell count")
    cells = nb["cells"]

    def edit(index: int, pairs: list, regexes: list = ()) -> None:
        text = "".join(cells[index]["source"])
        for old, new in pairs:
            text = once(text, old, new, f"cell {index}")
        for pattern, new in regexes:
            text, n = re.subn(pattern, new, text)
            if n != 1:
                raise RuntimeError(f"cell {index}: regex {pattern!r} matched {n} times")
        ast.parse(text)
        cells[index]["source"] = text

    edit(5, [('EXP017_ARM = "R"\n', f'EXP022_PROBE = "{probe}"   # the only line that differs between the deep-probe kernels\nEXP017_ARM = "R-" + EXP022_PROBE\n'),
             ("'**/exp019-fixture-r'", f"'**/{DATASET}'"),
             ("EXP017_ASSET_ROOT / 'fixture_R.csv'", "EXP017_ASSET_ROOT / f'probe_{EXP022_PROBE}.csv'")],
         [(r'EXP017_ASSET_MANIFEST_SHA256 = "[0-9a-f]{64}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{manifest_sha}"')])
    text9 = patch_runner("".join(cells[9]["source"]))
    ast.parse(text9)
    cells[9]["source"] = text9
    edit(16, CELL16_ANCHORS)
    module = MODULE.read_text()
    ast.parse(module)
    cell = PROBE_CELL.replace("__SRC__", repr(module)).replace("__SHA__", hashlib.sha256(module.encode()).hexdigest()).replace("__PC_RAW__", str(PC_RAW))
    ast.parse(cell)
    cells.append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": cell})
    head = "".join(cells[0]["source"]) if cells[0]["cell_type"] == "markdown" else ""
    label = f"deep probe {probe} ({PROBES[probe]})" if probe in PROBES else "observation stage (OBS: submission stays R's)"
    cells[0]["source"] = f"# EXP022 {label}: R (exp019-r) with deep orders that exclude R's final 25. {header_note}\n\n---\n\n" + head
    return nb


def package(mode: str, out: Path, fixtures: Path | None) -> dict:
    record = json.loads((R_DIR / "package_record.json").read_text())
    if digest(R_NB) != record["notebook_sha256"]:
        raise RuntimeError("R notebook changed since EXP019")
    assets, manifest_sha = write_assets(out / "assets", fixtures)
    meta = json.loads((R_DIR / "kaggle/kernel-metadata.json").read_text())
    sources = [s for s in meta["dataset_sources"] if s != "menoobedrosian/exp019-fixture-r"] + [f"menoobedrosian/{DATASET}"]
    built = {}
    for probe in (["OBS"] if mode == "obs" else list(PROBES)):
        nb = build_notebook(probe, manifest_sha, "Bootstrap (placeholder fixtures)." if mode == "obs" else "Hidden-set deep probe (EXP022).")
        folder = out / "kaggle" / probe.lower()
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"exp022_{probe.lower()}.ipynb"
        path.write_text(json.dumps(nb, indent=1) + "\n")
        title = f"EXP022 {probe} {PROBES.get(probe, 'OBS')}"
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        kernel = dict(meta, id=f"menoobedrosian/{slug}", title=title, code_file=path.name, dataset_sources=sources)
        (folder / "kernel-metadata.json").write_text(json.dumps(kernel, indent=2) + "\n")
        built[probe] = {"notebook": str(path), "notebook_sha256": digest(path), "kernel": kernel["id"], "title": title, "metadata_sha256": digest(folder / "kernel-metadata.json")}
    base = json.loads(R_NB.read_text())
    first = json.loads(Path(next(iter(built.values()))["notebook"]).read_text())
    changed = [i for i, (x, y) in enumerate(zip(base["cells"], first["cells"])) if "".join(x["source"]) != "".join(y["source"])]
    if changed != [0, 5, 9, 16] or len(first["cells"]) != 26:
        raise RuntimeError(f"unexpected changed cells vs R: {changed}")
    # the R cells that remain must be byte-equal (everything outside 0, 5, 9, 16); removing EXP022 additions from 9 and 16 must give R's cells back
    c9, base9 = "".join(first["cells"][9]["source"]), "".join(base["cells"][9]["source"])
    old_runner, new_runner = runner_literal(base9), runner_literal(c9)
    if new_runner.replace(E2_DEEP, E2_ANCHOR) != old_runner or c9.replace(repr(new_runner), repr(old_runner)) != base9:
        raise RuntimeError("cell 9 differs from R beyond the engine-2 deep block")
    c16 = "".join(first["cells"][16]["source"])
    for old, new in CELL16_ANCHORS:
        c16 = c16.replace(new, old)
    if c16 != "".join(base["cells"][16]["source"]):
        raise RuntimeError("cell 16 differs from R beyond the EXP022 capture")
    normal = set()
    for probe, row in built.items():
        text = Path(row["notebook"]).read_text()
        text = text.replace(f'EXP022_PROBE = \\"{probe}\\"', 'EXP022_PROBE = \\"__PROBE__\\"')
        text = re.sub(r"# EXP022 deep probe D\d \([A-Z-]+\)", "# EXP022 deep probe __HEADER__", text)
        normal.add(hashlib.sha256(text.encode()).hexdigest())
    if len(normal) != 1:
        raise RuntimeError("probe notebooks differ beyond the probe constant and header")
    result = {"mode": mode, "r_notebook_sha256": record["notebook_sha256"], "changed_cells_vs_r": changed, "appended_cells": 1, "assets": str(assets), "assets_manifest_sha256": manifest_sha,
              "module_sha256": digest(MODULE), "normalised_notebook_sha256": next(iter(normal)), "builds": built, "dataset_sources": sources,
              "depths": {"E1_DEPTH": E1_DEPTH, "GEN_DEPTH": GEN_DEPTH, "E2_RAW": E2_RAW, "PC_RAW": PC_RAW}}
    (out / "package_record.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("obs", "final"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, default=None, help="directory with the OBS visible run's probe_D1..D5.csv (final only)")
    args = parser.parse_args()
    if (args.mode == "final") != (args.fixtures is not None):
        raise SystemExit("final needs --fixtures; obs must not have it")
    print(json.dumps(package(args.mode, args.out, args.fixtures), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
