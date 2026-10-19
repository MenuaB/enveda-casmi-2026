"""EXP021 Part B: build the eight probe kernels from the packaged R notebook (exp019-r v1).

    build_probes.py bootstrap --out DIR                         probe notebook P1 + placeholder assets (R's visible output copied to every probe_P*.csv): used by the local rehearsals
    build_probes.py final --fixtures DIR --out DIR              the real assets (probe_P1..P8.csv produced by the rehearsal on the visible fixture) + the eight kernels

R's notebook is changed in four places only (asserted cell by cell):
  cell 0   one header line,
  cell 5   the fast-path guard: the fixture dataset is `exp021-probe-assets`, the fixture file is `probe_{EXP021_PROBE}.csv`, and the one constant `EXP021_PROBE = "Pn"`,
  cell 16  engine-1 generated keys (pid < 0) are captured before the popularity re-rank (provenance only; nothing in the lists changes),
  cell 25  NEW: the probe cell (exp021_probe.py embedded verbatim, hash checked) that masks R's final lists and writes submission.csv.
The eight kernels differ only in the `EXP021_PROBE` constant (asserted by normalising it).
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
D14 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014")
D21 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_021")
R_DIR = D19 / "package/r_final"
R_NB = R_DIR / "kaggle/exp019_r.ipynb"
R_FIXTURE = R_DIR / "fixture_r/fixture_R.csv"
TRAIN_KEYS = D14 / "assets/exp014-probe-assets/train_keys.txt"
TRAIN_KEYS_SHA = "69ed5cb6eaafc87bb90c0b1b22498b58accc45c41cced97cdae2b3eb8f69c274"
TRAIN_KEY_COUNT = 274195
PROBE_MODULE = REPO / "experiments/exp021/exp021_probe.py"
PROBES = {"P1": "TRAIN", "P2": "PUBCHEM", "P3": "OTHER", "P4": "GEN", "P5": "TOP1", "P6": "LIB-HI", "P7": "LIB-MID", "P8": "CORE-ADDUCT"}
DATASET = "exp021-probe-assets"

CELL16_ANCHORS = [
    ("    BASE, n_err = {}, 0\n", "    BASE, n_err = {}, 0\n    EXP021_GENERATED_KEYS = {}      # EXP021 provenance: engine-1 generated keys (pid < 0), captured before the popularity re-rank\n"),
    ("        if POOLPOP_MU > 0 and len(scs) > 1:            # v19: popularity re-rank of the top-60 base list\n",
     "        EXP021_GENERATED_KEYS[str(mid)] = sorted({str(k) for k, pid in zip(keys, pids_) if int(pid) < 0})\n"
     "        if POOLPOP_MU > 0 and len(scs) > 1:            # v19: popularity re-rank of the top-60 base list\n"),
]

PROBE_CELL = r'''if not EXP017_FAST_COMMIT:
    # EXP021 attribution probe on R. R's final lists (cells 2-24) are complete and validated before this cell; it only masks them, nothing upstream changes.
    import gc as _gc21, resource as _res21
    def _rss21():
        for _l in open('/proc/self/status'):
            if _l.startswith('VmRSS'):
                return int(_l.split()[1]) // 1024
    def _peak21():
        return round(_res21.getrusage(_res21.RUSAGE_SELF).ru_maxrss / 1024), round(_res21.getrusage(_res21.RUSAGE_CHILDREN).ru_maxrss / 1024)
    _t21 = time.time()
    _mem21 = {'rss_mb_at_start': _rss21(), 'peak_self_mb_at_start': _peak21()[0], 'peak_children_mb_at_start': _peak21()[1]}
    EXP021_SRC = __SRC__
    EXP021_SRC_SHA256 = '__SHA__'
    if hashlib.sha256(EXP021_SRC.encode()).hexdigest() != EXP021_SRC_SHA256:
        raise RuntimeError('EXP021 probe module source hash mismatch')
    _x21 = {}
    exec(compile(EXP021_SRC, 'exp021_probe.py', 'exec'), _x21)
    # free the models and engine state first: nothing downstream needs them (EXP014's probes died on RAM with a memory-heavy arm present)
    for _n21 in ('E', 'V', 'L', 'bank', 'RK', 'RK_B', 'tfp'):
        globals().pop(_n21, None)
    _gc21.collect()
    try:
        torch.cuda.empty_cache()
    except Exception:
        pass
    _mem21['rss_mb_after_free'] = _rss21()
    _ids21 = [str(m) for m in pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id]
    _r21 = pd.read_csv('submission_R.csv')
    if sha256('submission_R.csv') != sha256('submission.csv') or [str(m) for m in _r21.molecule_id] != _ids21:
        raise RuntimeError('EXP021: submission.csv is not the validated R output')
    _rows21 = {str(m): [x for x in str(s).split(';') if x] for m, s in zip(_r21.molecule_id, _r21.smiles)}
    # provenance of every candidate: training identities, pool, engine-1 generation, PubChem channel, engine 2, engine-1 list, lib_max, adducts
    _train21 = set(EXP017_ASSET_ROOT.joinpath('train_keys.txt').read_text().split())
    if len(_train21) != EXP017_ASSET_MANIFEST['train_key_count']:
        raise RuntimeError('EXP021 TRAIN key count differs from the asset manifest')
    _pool21 = set(map(str, P.key))
    globals().pop('P', None)
    _gen21 = {str(m): set(v) for m, v in EXP021_GENERATED_KEYS.items()}
    def _get21(d, m):
        return d.get(m) if m in d else d.get(str(m))
    _pcs21 = {m: {str(k) for k in ((_get21(PC, m) or {}).get('pc_keys') or []) if k} for m in _ids21}
    _eng21 = {m: {str(k) for k in ((_get21(ENG, m) or {}).get('keys') or []) if k} for m in _ids21}
    _base21, _lib21 = {}, {}
    for _m in _ids21:
        _b = _get21(BASE, _m)
        _base21[_m] = {str(k) for k in _b[1] if k} if _b else set()
        _lib21[_m] = float(_b[2]) if _b else 0.0
    _ad21 = {str(m): set(g.adduct) for m, g in _te.groupby('molecule_id')}
    _mem21['rss_mb_after_provenance'] = _rss21()
    _probe21, _stats21 = _x21['build_probe_frames'](_rows21, _ids21, _train21, _pool21, _gen21, _pcs21, _eng21, _base21, _lib21, _ad21, chem.score_key)
    _hashes21 = {}
    for _p in _x21['PROBES']:
        pd.DataFrame(_probe21[_p], columns=['molecule_id', 'smiles']).to_csv(f'probe_{_p}.csv', index=False)
        _hashes21[_p] = sha256(f'probe_{_p}.csv')
    import shutil as _sh21
    _sh21.copyfile(f'probe_{EXP021_PROBE}.csv', 'submission.csv')
    _out21 = pd.read_csv('submission.csv')
    if list(_out21.columns) != ['molecule_id', 'smiles'] or [str(m) for m in _out21.molecule_id] != _ids21 or not all(1 <= len([x for x in str(s).split(';') if x]) <= 25 for s in _out21.smiles):
        raise RuntimeError('EXP021: probe submission.csv failed validation')
    _mem21['peak_self_mb_at_end'], _mem21['peak_children_mb_at_end'] = _peak21()
    _mem21['rss_mb_at_end'] = _rss21()
    _receipt21 = {'experiment': 'EXP021', 'probe': EXP021_PROBE, 'probe_name': _x21['PROBE_NAMES'][EXP021_PROBE], 'status': 'ok', 'path': 'full',
                  'r_output_sha256': sha256('submission_R.csv'), 'probe_sha256': _hashes21, 'submission_sha256': sha256('submission.csv'),
                  'module_sha256': EXP021_SRC_SHA256, 'asset_manifest_sha256': EXP017_ASSET_MANIFEST_SHA256, 'train_key_count': len(_train21), 'pool_key_count': len(_pool21),
                  'stats': _stats21, 'memory_mb': _mem21, 'seconds': round(time.time() - _t21, 1), 'epoch_start': _t21, 'epoch_end': time.time()}
    json.dump(_receipt21, open('exp021_probe_receipt.json', 'w'), indent=2, sort_keys=True)
    print('EXP021 probe receipt', json.dumps(_receipt21, indent=2, sort_keys=True)[:6000])
'''


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"{what}: expected one match, found {text.count(old)}: {old[:60]!r}")
    return text.replace(old, new)


def write_assets(out: Path, fixtures: Path | None) -> tuple[Path, str]:
    """The private probe-asset dataset: train_keys.txt, probe_P1..P8.csv (the fast-commit fixtures), FIXTURE_MANIFEST.json."""
    folder = out / DATASET
    folder.mkdir(parents=True, exist_ok=True)
    if digest(TRAIN_KEYS) != TRAIN_KEYS_SHA:
        raise RuntimeError("EXP014 train keys changed")
    shutil.copyfile(TRAIN_KEYS, folder / "train_keys.txt")
    for probe in PROBES:
        source = (fixtures / f"probe_{probe}.csv") if fixtures else R_FIXTURE
        shutil.copyfile(source, folder / f"probe_{probe}.csv")
    files = {p.name: {"bytes": p.stat().st_size, "sha256": digest(p)} for p in sorted(folder.iterdir()) if p.name not in ("FIXTURE_MANIFEST.json", "dataset-metadata.json")}
    manifest = {"schema": "exp017-fixture-v1", "experiment": "EXP021", "kind": "final" if fixtures else "bootstrap-placeholder",
                "source_run": str(fixtures) if fixtures else f"placeholder: R's visible output copied to every probe ({R_FIXTURE})",
                "train_key_count": TRAIN_KEY_COUNT, "files": files}
    (folder / "FIXTURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    (folder / "dataset-metadata.json").write_text(json.dumps({
        "title": "EXP021 probe assets", "id": f"menoobedrosian/{DATASET}", "subtitle": "Private EXP021 probe fixtures and training keys", "licenses": [{"name": "other"}],
        "description": "Private EXP021 assets: official InChIKey14 keys of the training identities (EXP014 asset, 274,195 keys) and each probe's visible-fixture output for the quota-saving fast commit. Not predictions for hidden data."}, indent=2) + "\n")
    return folder, digest(folder / "FIXTURE_MANIFEST.json")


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

    edit(5, [('EXP017_ARM = "R"\n', f'EXP021_PROBE = "{probe}"   # the only line that differs between the eight probe kernels\nEXP017_ARM = "R-" + EXP021_PROBE\n'),
             ("'**/exp019-fixture-r'", f"'**/{DATASET}'"),
             ("EXP017_ASSET_ROOT / 'fixture_R.csv'", "EXP017_ASSET_ROOT / f'probe_{EXP021_PROBE}.csv'")],
         [(r'EXP017_ASSET_MANIFEST_SHA256 = "[0-9a-f]{64}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{manifest_sha}"')])
    edit(16, CELL16_ANCHORS)
    module = PROBE_MODULE.read_text()
    ast.parse(module)
    cell = PROBE_CELL.replace("__SRC__", repr(module)).replace("__SHA__", hashlib.sha256(module.encode()).hexdigest())
    ast.parse(cell)
    cells.append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": cell})
    head = "".join(cells[0]["source"]) if cells[0]["cell_type"] == "markdown" else ""
    cells[0]["source"] = f"# EXP021 probe {probe} ({PROBES[probe]}): R (exp019-r) with a post-processing mask on its final lists. {header_note}\n\n---\n\n" + head
    return nb


def package(mode: str, out: Path, fixtures: Path | None) -> dict:
    record = json.loads((R_DIR / "package_record.json").read_text())
    if digest(R_NB) != record["notebook_sha256"]:
        raise RuntimeError("R notebook changed since EXP019")
    assets, manifest_sha = write_assets(out / "assets", fixtures)
    meta = json.loads((R_DIR / "kaggle/kernel-metadata.json").read_text())
    sources = [s for s in meta["dataset_sources"] if s != "menoobedrosian/exp019-fixture-r"] + [f"menoobedrosian/{DATASET}"]
    built = {}
    for probe in (["P1"] if mode == "bootstrap" else list(PROBES)):
        nb = build_notebook(probe, manifest_sha, "Bootstrap (placeholder fixtures)." if mode == "bootstrap" else "Hidden-set attribution (EXP021).")
        folder = out / "kaggle" / probe.lower()
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"exp021_{probe.lower()}.ipynb"
        path.write_text(json.dumps(nb, indent=1) + "\n")
        kernel = dict(meta, id=f"menoobedrosian/exp021-{probe.lower()}", title=f"EXP021 {probe} {PROBES[probe]}", code_file=path.name, dataset_sources=sources)
        (folder / "kernel-metadata.json").write_text(json.dumps(kernel, indent=2) + "\n")
        built[probe] = {"notebook": str(path), "notebook_sha256": digest(path), "kernel": kernel["id"], "metadata_sha256": digest(folder / "kernel-metadata.json")}
    # cell-for-cell against R: only 0, 5, 16 changed and one cell was appended
    base = json.loads(R_NB.read_text())
    first = json.loads(Path(built["P1"]["notebook"]).read_text())
    changed = [i for i, (x, y) in enumerate(zip(base["cells"], first["cells"])) if "".join(x["source"]) != "".join(y["source"])]
    if changed != [0, 5, 16] or len(first["cells"]) != 26:
        raise RuntimeError(f"unexpected changed cells vs R: {changed}")
    # the kernels differ only in the probe constant, the title line and nothing else
    normal = set()
    for probe, row in built.items():
        text = Path(row["notebook"]).read_text()
        text = text.replace(f'EXP021_PROBE = \\"{probe}\\"', 'EXP021_PROBE = \\"__PROBE__\\"')
        text = re.sub(r"# EXP021 probe P\d \([A-Z0-9-]+\)", "# EXP021 probe __HEADER__", text)
        normal.add(hashlib.sha256(text.encode()).hexdigest())
    if len(normal) != 1:
        raise RuntimeError("probe notebooks differ beyond the probe constant and header")
    result = {"mode": mode, "r_notebook_sha256": record["notebook_sha256"], "changed_cells_vs_r": changed, "appended_cells": 1, "assets": str(assets), "assets_manifest_sha256": manifest_sha,
              "module_sha256": digest(PROBE_MODULE), "normalised_notebook_sha256": next(iter(normal)), "builds": built, "dataset_sources": sources}
    (out / "package_record.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("bootstrap", "final"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, default=None, help="directory with the rehearsal's probe_P1..P8.csv (final only)")
    args = parser.parse_args()
    if (args.mode == "final") != (args.fixtures is not None):
        raise SystemExit("final needs --fixtures; bootstrap must not have it")
    print(json.dumps(package(args.mode, args.out, args.fixtures), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
