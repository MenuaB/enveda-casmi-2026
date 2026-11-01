"""EXP026 Part A: build an NC arm notebook from EXP025's packaged A0 (kernel menoobedrosian/exp025-a0, public .477), byte-for-byte except:
  (1) cell 4 (integrity layer) regenerated with the extra mounted datasets (exp020-universe-v1, exp020-mirror-v2, exp026-nc-assets) after asserting that the regeneration reproduces A0's own cell;
  (2) the fast-path guard's arm constants and fixture (the arm's own visible output; never scored);
  (3) one driver cell setting EXP025_DUMP=1 before the pipeline cell (A0's own observer-only dump code; the frozen pipeline blob is unchanged);
  (4) one post-processing cell before the receipt cell: the NC stage (subprocess, fail open) + the row writer (stage/nc_rows.py), and one cell after it merging the NC receipt into exp017_receipt.json;
  (5) the markdown header and the kernel metadata.

    build_nc.py ARM --out DIR [--scorer MIR|FPM]      ARM in NCP0 (P-NC-A0), NCPM (P-NC-MIR), NCPF (P-NC-FPM), NCM (A0+NC), NCMP (A0+NC, CAT+ tier)
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import sys
import textwrap
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
A0_PKG = D / "CASMI_Experiment_025/package/a0_final"
A0_NB = A0_PKG / "kaggle/exp025_a0.ipynb"
ASSETS_PKG = D / "CASMI_Experiment_026/assets_pkg/exp026-nc-assets"
OWNER = "menoobedrosian"
VISIBLE_TEST = D / "CASMI_Experiment_017/kaggle_served_competition/test.parquet"
STAGE = REPO / "experiments/exp026/stage/nc_stage.py"
ROWS = REPO / "experiments/exp026/stage/nc_rows.py"
FORMULA_MODEL = REPO / "experiments/exp020/manifests/formula_score_T.json"
ARMS = {
    "NCP0": dict(slug="p-nc-a0", title="EXP026 P-NC-A0", nc_arm="PROBE_A0", tier="CAT", what="probe: A0's own rows on the no-core molecules, placeholder `C` elsewhere (the credit A0 earns there)"),
    "NCPM": dict(slug="p-nc-mir", title="EXP026 P-NC-MIR", nc_arm="PROBE_NC", tier="CAT", what="probe: NC rows (catalogue candidates, Mirror scorer) on the no-core molecules, placeholder `C` elsewhere"),
    "NCPF": dict(slug="p-nc-fpm", title="EXP026 P-NC-FPM", nc_arm="PROBE_NC", tier="CAT", what="probe: NC rows (catalogue candidates, fingerprint + Mirror scorer) on the no-core molecules, placeholder `C` elsewhere"),
    "NCM": dict(slug="a0-nc", title="EXP026 A0 NC", nc_arm="FULL", tier="CAT", what="A0 with the NC rows on the no-core molecules; every other row byte-unchanged"),
    "NCMP": dict(slug="a0-nc-catplus", title="EXP026 A0 NC CAT+", nc_arm="FULL", tier="CATPLUS", what="A0 with the NC rows (CAT+ tier) on the no-core molecules; every other row byte-unchanged"),
}
PLACEHOLDER = "C"

spec = importlib.util.spec_from_file_location("build_a0", REPO / "experiments/exp025/scripts/build_a0.py")
B = importlib.util.module_from_spec(spec)
sys.modules["build_a0"] = B
spec.loader.exec_module(B)


def sha_text(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def digest(p: Path) -> str:
    return B.digest(p)


NC_CELL = '''# ---- EXP026 NC stage + row writer (the stage fails open; the row writer never does): post-processing of A0's final submission.csv; HAS_H and NEG_ONLY rows are never touched ----
NC_ARM, NC_SCORER, NC_TIER = @@ARM@@, @@SCORER@@, @@TIER@@
NC_STAGE_SRC = @@STAGE@@
NC_ROWS_SRC = @@ROWS@@
NC_FORMULA_MODEL = @@FM@@
NC_HASHES = @@HASHES@@
NC_PLACEHOLDER = @@PLACEHOLDER@@
EXP026_NC = dict(enabled=False, arm=NC_ARM, scorer=NC_SCORER, tier=NC_TIER, stage_ran=False, stage_sha256=NC_HASHES['stage'], rows_sha256=NC_HASHES['rows'])
NC_LISTS = {}
import hashlib as _nch, subprocess as _ncsp, gc as _ncgc
if any(_nch.sha256(_t.encode()).hexdigest() != NC_HASHES[_k] for _k, _t in (('stage', NC_STAGE_SRC), ('rows', NC_ROWS_SRC), ('formula_model', NC_FORMULA_MODEL))):
    raise RuntimeError('EXP026 source hash mismatch')
_nc_ns = {}
exec(NC_ROWS_SRC, _nc_ns)
import glob as _ncglob
def _nc_find(pattern):          # the driver's own `find` is local to the guard cell; same lookup as the frozen pipeline's
    hits = sorted(_ncglob.glob(f'{INPUT}/**/{pattern}', recursive=True), key=len)
    if not hits:
        raise FileNotFoundError(pattern)
    return hits[0]
NC_V3CODE = os.path.dirname(os.path.dirname(_nc_find('casmi26-v3-models/**/casmi/engine.py')))
NC_V3MOD = os.path.dirname(_nc_find('casmi26-v3-models/**/ranker_0.pkl'))
NC_POOL_DIR = os.path.dirname(_nc_find('pool_meta.parquet'))
if NC_V3CODE not in sys.path:
    sys.path.insert(0, NC_V3CODE)
from casmi import chem as _nc_chem
_nc_te = pd.read_parquet(COMP / 'test.parquet')
_nc_te['nm'] = _nc_chem.neutral_mass(_nc_te.precursor_mz.values.astype(float), _nc_te.adduct.values)
_nc_ad = {str(m): set(map(str, g.adduct)) for m, g in _nc_te.groupby('molecule_id')}
_nc_nm = {str(m): [float(x) for x in g.nm] for m, g in _nc_te.groupby('molecule_id')}
NC_MIDS, _nc_bad = _nc_ns['nc_molecules'](_nc_ad, _nc_nm)
EXP026_NC.update(nc_molecules=len(NC_MIDS), failed_numeric=_nc_bad)
print('EXP026 NC molecules', len(NC_MIDS), 'failed numeric check', len(_nc_bad), flush=True)
_nc_frame = pd.read_csv(ROOT / 'submission.csv', dtype=str, keep_default_na=False)
if NC_ARM != 'FULL':
    # placeholder first (PLAN A5): if the stage below is killed (memory, time), the output file is the P-NC-A0 probe (A0's rows on the NC molecules, 'C' elsewhere), never A0's full lists
    _nc_pre, _ = _nc_ns['apply_arm'](_nc_frame, {}, NC_MIDS, _nc_chem.score_key, 'PROBE_A0', NC_PLACEHOLDER)
    _nc_pre.to_csv(ROOT / 'submission.csv', index=False)
if NC_ARM != 'PROBE_A0' and NC_MIDS:
    try:
        _nc_t0 = time.time()
        _nc_u = sorted(set(p.resolve() for p in Path('/kaggle/input').glob('**/exp020-universe-v1') if p.is_dir()))
        _nc_r = sorted(set(p.resolve() for p in Path('/kaggle/input').glob('**/exp020-mirror-v2') if p.is_dir()))
        _nc_a = sorted(set(p.resolve() for p in Path('/kaggle/input').glob('**/exp026-nc-assets') if p.is_dir()))
        if len(_nc_u) != 1 or len(_nc_r) != 1 or len(_nc_a) != 1:
            raise RuntimeError(f'EXP026 expected one mounted universe / mirror / assets dataset, found {_nc_u} {_nc_r} {_nc_a}')
        _nc_dump = ROOT / 'exp025_stage_dump.pkl'
        if not _nc_dump.is_file():
            raise RuntimeError('EXP026 A0 stage dump missing (EXP025_DUMP)')
        os.makedirs(ROOT / 'nc', exist_ok=True)
        (ROOT / 'nc' / 'nc_stage.py').write_text(NC_STAGE_SRC)
        (ROOT / 'nc' / 'formula_model.json').write_text(NC_FORMULA_MODEL)
        _nc_budget = int(max(300, min(2700, 8.3 * 3600 - (time.time() - NB_T0) - 600)))
        _nc_cfg = dict(mids=NC_MIDS, test=str(COMP / 'test.parquet'), dump=str(_nc_dump), universe=str(_nc_u[0]), tier=str(_nc_a[0] / 'tier.npy'), tier_mode=NC_TIER, scorer=NC_SCORER,
                       fp_bits=os.path.join(NC_POOL_DIR, 'fp_bits.npy'), v3code=NC_V3CODE, v3models=NC_V3MOD, probe_core=str(ROOT / 'probe_core2.py'), runner_pkg=str(_nc_r[0]), site=str(ROOT / 'ice_site'),
                       wheels=os.path.join(os.path.dirname(_nc_find('casmi26-iceberg/**/ice_runner.py')), 'wheels'), formula_model=str(ROOT / 'nc' / 'formula_model.json'), out=str(ROOT / 'nc'),
                       budget_s=_nc_budget, nmax=300, a0=1.0, prior_w=0.5, cat_bonus=1.0, fp_w=4.0, agg='mean', max_spectra=4, group=8, device='cuda',
                       workers=max(1, (len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else (os.cpu_count() or 4)) - 1), order='lib_max', max_molecules=0)
        json.dump(_nc_cfg, open(ROOT / 'nc' / 'cfg.json', 'w'))
        _ncgc.collect()
        try:
            import torch as _nctorch
            _nctorch.cuda.empty_cache()
        except Exception:
            pass
        _nc_run = _ncsp.run([sys.executable, str(ROOT / 'nc' / 'nc_stage.py'), str(ROOT / 'nc' / 'cfg.json')], stdout=_ncsp.PIPE, stderr=_ncsp.STDOUT, text=True, timeout=_nc_budget + 900,
                            env={**os.environ, 'PYTHONHASHSEED': '0'})
        print(_nc_run.stdout[-2500:])
        _nc_rec = json.load(open(ROOT / 'nc' / 'nc_receipt.json'))
        _nc_lists = json.load(open(ROOT / 'nc' / 'nc_lists.json')) if (ROOT / 'nc' / 'nc_lists.json').exists() else {}
        NC_LISTS = {str(m): v for m, v in _nc_lists.items() if str(m) in set(NC_MIDS) and v.get('smiles')}
        EXP026_NC.update(enabled=True, stage_ran=True, seconds=round(time.time() - _nc_t0, 1), budget_s=_nc_budget, stage_entries=len(NC_LISTS),
                         stage={k_: _nc_rec.get(k_) for k_ in ('molecules', 'prepared', 'scored', 'failed_open', 'not_reached', 'stopped_by_budget', 'total_s', 'fatal', 'phases')},
                         errors_sample=dict(list((_nc_rec.get('errors') or {}).items())[:20]), per_molecule=_nc_rec.get('per_molecule'))
        print('EXP026 NC stage done', {k_: EXP026_NC['stage'].get(k_) for k_ in ('molecules', 'prepared', 'scored', 'failed_open', 'not_reached', 'total_s', 'fatal')}, flush=True)
    except BaseException as _nc_error:        # fail open: A0's rows stay for every NC molecule without an entry; the receipt says so
        if isinstance(_nc_error, KeyboardInterrupt):
            raise
        print('EXP026 NC stage failed open ->', repr(_nc_error)[:500], flush=True)
        NC_LISTS = {}
        EXP026_NC.update(enabled=False, error=repr(_nc_error)[:500])
_nc_new, _nc_rep = _nc_ns['apply_arm'](_nc_frame, NC_LISTS, NC_MIDS, _nc_chem.score_key, NC_ARM, NC_PLACEHOLDER)
if NC_ARM == 'FULL':
    _nc_other = ~_nc_frame.molecule_id.astype(str).isin(set(NC_MIDS))
    assert _nc_new.loc[_nc_other, 'smiles'].tolist() == _nc_frame.loc[_nc_other, 'smiles'].tolist(), 'EXP026: a non-NC row changed'
    _nc_rep['non_nc_rows_byte_identical'] = True
assert _nc_new.molecule_id.tolist() == _nc_frame.molecule_id.tolist()
_nc_new.to_csv(ROOT / 'submission.csv', index=False)
EXP026_NC.update(rows=_nc_rep, a0_submission_sha256=_nch.sha256(_nc_frame.to_csv(index=False).encode()).hexdigest())
print('EXP026 NC rows', json.dumps({k_: v_ for k_, v_ in _nc_rep.items() if k_ != 'non_nc_rows_sha256'}), flush=True)
'''

MERGE_CELL = '''# EXP026: merge the NC receipt into the machine-readable receipt (the receipt cell above validated the final output).
_nc_r = json.loads((ROOT / 'exp017_receipt.json').read_text())
_nc_r['experiment'] = 'EXP026'
_nc_r['exp026_nc'] = EXP026_NC
_nc_r['output']['sha256_after_nc'] = hashlib.sha256((ROOT / 'submission.csv').read_bytes()).hexdigest()
json.dump(_nc_r, open(ROOT / 'exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP026 receipt merged', json.dumps({k_: v_ for k_, v_ in EXP026_NC.items() if k_ not in ('per_molecule', 'errors_sample', 'rows')}, default=str)[:1500])
'''


def indent_guard(text: str) -> str:
    return "if not EXP017_FAST_COMMIT:\n" + textwrap.indent(text, "    ")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", choices=sorted(ARMS))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scorer", choices=("MIR", "FPM"), default=None)
    ap.add_argument("--sha", default="", help="git commit of the code this notebook embeds (recorded)")
    a = ap.parse_args()
    arm = a.arm
    cfg = dict(ARMS[arm])
    scorer = a.scorer or {"NCPF": "FPM"}.get(arm, "MIR")
    if arm in ("NCPM",) and scorer != "MIR" or arm == "NCPF" and scorer != "FPM":
        raise SystemExit("NCPM is MIR and NCPF is FPM by definition")
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    rec_a0 = json.loads((A0_PKG / "package_record.json").read_text())
    if digest(A0_NB) != rec_a0["notebook_sha256"]:
        raise RuntimeError("A0 notebook differs from its package record")
    nb = json.loads(A0_NB.read_text())
    cells = nb["cells"]
    src = B.src
    # (1) integrity layer
    i_int = next(i for i, c in enumerate(cells) if "deployment integrity layer (D1)" in src(c))
    assert src(cells[i_int]) == B.integrity_cell(B.asset_rows(), B.SNAPSHOT_SLUGS + B.WHEEL_MOUNTS), "regenerated integrity cell differs from A0's"
    extra = B.fix_asset_rows({"forward": True}) + [("exp026-nc-assets", str(p.relative_to(ASSETS_PKG)), p.stat().st_size, digest(p))
                                                  for p in sorted(ASSETS_PKG.rglob("*")) if p.is_file() and p.name != "dataset-metadata.json"]      # every mounted file (the integrity layer requires the exact file set)
    mounts = B.SNAPSHOT_SLUGS + B.WHEEL_MOUNTS + ["exp020-universe-v1", "exp020-mirror-v2", "exp026-nc-assets"]
    new_int = B.integrity_cell(B.asset_rows() + extra, mounts)
    ast.parse(new_int)
    cells[i_int]["source"] = new_int
    # (2) fixture = A0's visible output with the arm's mask (never scored)
    test = pd.read_parquet(VISIBLE_TEST, columns=["molecule_id", "adduct", "precursor_mz"])
    ad = {str(m): set(map(str, g.adduct)) for m, g in test.groupby("molecule_id")}
    sys.path.insert(0, str(REPO / "experiments/exp026/stage"))
    import nc_rows as R
    fx_in = pd.read_csv(A0_PKG / "fixture_a0/fixture_A0.csv", dtype=str, keep_default_na=False)
    nm_by = {m: [1.0] for m in ad}                                           # visible rows are only masked here (the stage never runs on the fixture), so the numeric check is moot
    nc_vis, _ = R.nc_molecules(ad, nm_by)
    fixture, _ = R.apply_arm(fx_in, {}, nc_vis, lambda s: s, cfg["nc_arm"], PLACEHOLDER)
    slug = cfg["slug"]
    fdir = out / f"fixture_{arm.lower()}"
    fdir.mkdir(parents=True, exist_ok=True)
    fixture.to_csv(fdir / f"fixture_{arm}.csv", index=False)
    man = {"arm": arm, "schema": "exp017-fixture-v1", "source_run": f"A0 visible output with the {cfg['nc_arm']} arm applied (never scored)",
           "files": {f"fixture_{arm}.csv": {"bytes": (fdir / f"fixture_{arm}.csv").stat().st_size, "sha256": digest(fdir / f"fixture_{arm}.csv")}}}
    (fdir / "FIXTURE_MANIFEST.json").write_text(json.dumps(man, indent=2, sort_keys=True) + "\n")
    (fdir / "dataset-metadata.json").write_text(json.dumps({"title": f"EXP026 fixture {arm}", "id": f"{OWNER}/exp026-fixture-{arm.lower()}", "licenses": [{"name": "other"}],
                                                           "description": "Private EXP026 visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
    fx_sha = digest(fdir / "FIXTURE_MANIFEST.json")
    i_g = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "visible-fixture quota-saving guard" in src(c))
    g = src(cells[i_g])
    g = B.replace_once(g, 'EXP017_ARM = "A0"', f'EXP017_ARM = "{arm}"', "arm")
    g = B.replace_once(g, "**/exp025-fixture-a0", f"**/exp026-fixture-{arm.lower()}", "fixture mount")
    g = B.replace_once(g, "'fixture_A0.csv'", f"'fixture_{arm}.csv'", "fixture file")
    g = B.replace_once(g, f'EXP017_ASSET_MANIFEST_SHA256 = "{rec_a0["fixture_manifest_sha256"]}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{fx_sha}"', "fixture sha")
    ast.parse(g)
    cells[i_g]["source"] = g
    # (3) dump env cell before the pipeline cell
    i_p = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "BUNDLE = materialise_sources()" in src(c))
    env_cell = "# EXP026: ask A0's own (observer-only) dump code for the post-stage state (BASE / PC / ENG) that the NC stage needs for its formula votes.\nos.environ['EXP025_DUMP'] = '1'\n"
    cells.insert(i_p, B.code_cell(env_cell))
    # (4) NC cell before the receipt cell, merge cell after it
    stage_src, rows_src, fm = STAGE.read_text(), ROWS.read_text(), FORMULA_MODEL.read_text()
    hashes = dict(stage=sha_text(stage_src), rows=sha_text(rows_src), formula_model=sha_text(fm))
    body = (NC_CELL.replace("@@ARM@@", repr(cfg["nc_arm"])).replace("@@SCORER@@", repr(scorer)).replace("@@TIER@@", repr(cfg["tier"])).replace("@@STAGE@@", repr(stage_src))
            .replace("@@ROWS@@", repr(rows_src)).replace("@@FM@@", repr(fm)).replace("@@HASHES@@", repr(hashes)).replace("@@PLACEHOLDER@@", repr(PLACEHOLDER)))
    nc_cell = indent_guard(body)
    ast.parse(nc_cell)
    i_r = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "validate the final output, write the machine-readable receipt" in src(c))
    cells.insert(i_r, B.code_cell(nc_cell))
    merge = indent_guard(MERGE_CELL)
    ast.parse(merge)
    cells.insert(i_r + 2, B.code_cell(merge))
    # (5) header + metadata
    cells[0]["source"] = (f"# EXP026 {arm}: EXP025's A0 notebook (public .477) + the no-core-adduct catalogue stage — {cfg['what']}\n\n"
                          "Everything below is the packaged A0 notebook; deviations: the integrity layer lists the extra mounted datasets (universe, Mirror runner, NC assets), the fast-path guard's arm constants, "
                          "`EXP025_DUMP=1` before the pipeline cell, one post-processing cell (NC stage + row writer) before the receipt cell, one receipt-merge cell after it.\n\n---\n" + src(cells[0]))
    folder = out / "kaggle"
    folder.mkdir(exist_ok=True)
    nb_path = folder / f"exp026_{slug.replace('-', '_')}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((A0_PKG / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{OWNER}/exp026-{slug}", "title": cfg["title"], "code_file": nb_path.name})
    meta["dataset_sources"] = [d for d in meta["dataset_sources"] if "exp025-fixture-a0" not in d] + [f"{OWNER}/exp020-universe-v1", f"{OWNER}/exp020-mirror-v2", f"{OWNER}/exp026-nc-assets", f"{OWNER}/exp026-fixture-{arm.lower()}"]
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    record = {"arm": arm, "nc_arm": cfg["nc_arm"], "scorer": scorer, "tier": cfg["tier"], "base": "A0 (exp025-a0 v2, public .477)", "a0_notebook_sha256": rec_a0["notebook_sha256"], "notebook": str(nb_path),
              "notebook_sha256": digest(nb_path), "kernel": meta["id"], "fixture_dataset": f"{OWNER}/exp026-fixture-{arm.lower()}", "fixture_manifest_sha256": fx_sha, "fixture_file_sha256": man["files"][f"fixture_{arm}.csv"]["sha256"],
              "fixture_dir": str(fdir), "visible_nc_molecules": len(nc_vis), "embedded_sha256": hashes, "code_commit": a.sha, "dataset_sources": meta["dataset_sources"], "cells": len(cells),
              "expected_assets": len(B.asset_rows() + extra), "expected_asset_bytes": sum(r[2] for r in B.asset_rows() + extra)}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in record.items() if k != "dataset_sources"}, indent=2))


if __name__ == "__main__":
    main()
