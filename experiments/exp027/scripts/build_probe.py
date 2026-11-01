"""EXP027 Part P: build the two headroom-probe notebooks from EXP025's packaged A0 (kernel menoobedrosian/exp025-a0, public .477), byte-for-byte except:
  (1) PCF only: cell 4 (integrity layer) regenerated with the extra mounted datasets (exp020-universe-v1, exp020-mirror-v2, exp026-nc-assets) after asserting that the regeneration reproduces A0's own cell
      (PT1 mounts nothing extra: A0's integrity cell is kept);
  (2) the fast-path guard's arm constants and fixture (the probe's own visible output; never scored);
  (3) PCF only: one driver cell setting EXP025_DUMP=1 before the pipeline cell (A0's own observer-only dump code; the frozen pipeline blob is unchanged);
  (4) one post-processing cell before the receipt cell (PT1: rank 1 + fillers; PCF: the EXP026 NC stage on every Mirror-scorable molecule + the row writer, no A0 row ever kept), and one cell after it merging the probe receipt;
  (5) the markdown header and the kernel metadata.

    build_probe.py ARM --out DIR [--sha COMMIT]      ARM in PT1 (P-TOP1), PCF (P-CAT-FWD)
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
ASSETS_PKG = D / "CASMI_Experiment_026/assets_pkg/exp026-nc-assets"          # the EXP026 private dataset menoobedrosian/exp026-nc-assets (tier flags), reused unchanged
OWNER = "menoobedrosian"
VISIBLE_TEST = D / "CASMI_Experiment_017/kaggle_served_competition/test.parquet"
STAGE = REPO / "experiments/exp026/stage/nc_stage.py"                         # EXP026's stage, byte-for-byte (DECISIONS 5)
ROWS = REPO / "experiments/exp027/stage/probe_rows.py"
FORMULA_MODEL = REPO / "experiments/exp020/manifests/formula_score_T.json"
ARMS = {
    "PT1": dict(slug="p-top1", title="EXP027 P-TOP1", probe="TOP1", what="probe: A0's rank 1 in every row, slots 2-25 fillers (reads A0's rank-1 credit; H_in = .477 - score)"),
    "PCF": dict(slug="p-cat-fwd", title="EXP027 P-CAT-FWD", probe="CATFWD",
                what="probe: the Mirror-ordered same-formula catalogue set minus A0's 25, no A0 row kept (reads H_out = the credit beyond A0's list)"),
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


COMMON_HEAD = '''P_PROBE, P_PLACEHOLDER = @@PROBE@@, @@PLACEHOLDER@@
P_ROWS_SRC = @@ROWS@@
P_HASHES = @@HASHES@@
EXP027_P = dict(probe=P_PROBE, enabled=False, rows_sha256=P_HASHES['rows'])
import hashlib as _ph, glob as _pglob
if any(_ph.sha256(_t.encode()).hexdigest() != P_HASHES[_k] for _k, _t in @@HASHED@@):
    raise RuntimeError('EXP027 source hash mismatch')
_p_ns = {}
exec(P_ROWS_SRC, _p_ns)
def _p_find(pattern):          # the driver's own `find` is local to the guard cell; same lookup as the frozen pipeline's
    hits = sorted(_pglob.glob(f'{INPUT}/**/{pattern}', recursive=True), key=len)
    if not hits:
        raise FileNotFoundError(pattern)
    return hits[0]
P_V3CODE = os.path.dirname(os.path.dirname(_p_find('casmi26-v3-models/**/casmi/engine.py')))
if P_V3CODE not in sys.path:
    sys.path.insert(0, P_V3CODE)
from casmi import chem as _p_chem
_p_a0_bytes = (ROOT / 'submission.csv').read_bytes()
_p_frame = pd.read_csv(ROOT / 'submission.csv', dtype=str, keep_default_na=False)
# placeholder first: from here on a failure of anything below leaves an all-`C` file (reads .000), never A0's file (reads .477)
_p_pre = _p_frame.copy()
_p_pre['smiles'] = P_PLACEHOLDER
_p_pre.to_csv(ROOT / 'submission.csv', index=False)
EXP027_P.update(a0_submission_sha256=_ph.sha256(_p_a0_bytes).hexdigest(), a0_rows=int(len(_p_frame)))
'''

COMMON_TAIL = '''assert _p_new.molecule_id.tolist() == _p_frame.molecule_id.tolist()
assert all(1 <= len([x for x in s.split(';') if x]) <= 25 for s in _p_new.smiles), 'EXP027: a probe row has no or more than 25 guesses'
_p_new.to_csv(ROOT / 'submission.csv', index=False)
EXP027_P.update(rows=_p_rep, output_sha256=_ph.sha256((ROOT / 'submission.csv').read_bytes()).hexdigest(), output_bytes=(ROOT / 'submission.csv').stat().st_size, a0_bytes=len(_p_a0_bytes))
print('EXP027 probe rows', json.dumps(_p_rep), flush=True)
'''

TOP1_CELL = '''# ---- EXP027 P-TOP1: post-processing of A0's final submission.csv (A0's rank 1 kept in every row, slots 2-25 fillers; placeholder-first) ----
''' + COMMON_HEAD + '''_p_new, _p_rep = _p_ns['apply_probe'](_p_frame, P_PROBE, {}, _p_chem.score_key)
EXP027_P.update(enabled=True)
assert _p_rep['a0_keys_in_output'] == 0 and _p_rep['rows_with_real'] == len(_p_frame) - _p_rep['rows_placeholder_only']
''' + COMMON_TAIL

CATFWD_CELL = '''# ---- EXP027 P-CAT-FWD: the EXP026 NC stage on every Mirror-scorable molecule; rows = its first 25 structures that are not among A0's 25; no A0 row is ever kept; placeholder-first ----
P_SCORER, P_TIER = 'MIR', 'CAT'
P_STAGE_SRC = @@STAGE@@
P_FORMULA_MODEL = @@FM@@
''' + COMMON_HEAD + '''import subprocess as _psp, gc as _pgc
P_STAGE_SHA = _ph.sha256(P_STAGE_SRC.encode()).hexdigest()
_p_te = pd.read_parquet(COMP / 'test.parquet')
_p_te['nm'] = _p_chem.neutral_mass(_p_te.precursor_mz.values.astype(float), _p_te.adduct.values)
_p_ad = {str(m): set(map(str, g.adduct)) for m, g in _p_te.groupby('molecule_id')}
_p_nm = {str(m): [float(x) for x in g.nm] for m, g in _p_te.groupby('molecule_id')}
P_MIDS = _p_ns['mirror_scorable'](_p_ad)
_p_bad = _p_ns['numeric_inconsistent'](_p_nm)
EXP027_P.update(stage_sha256=P_STAGE_SHA, formula_model_sha256=P_HASHES['formula_model'], molecules=len(_p_ad), mirror_scorable=len(P_MIDS), no_mirror_spectrum=len(_p_ad) - len(P_MIDS), numeric_inconsistent=len(_p_bad))
print('EXP027 P-CAT-FWD molecules', len(_p_ad), 'mirror-scorable', len(P_MIDS), 'numeric-inconsistent (info only)', len(_p_bad), flush=True)
P_LISTS = {}
if P_MIDS:
    try:
        _p_t0 = time.time()
        _p_u = sorted(set(p.resolve() for p in Path('/kaggle/input').glob('**/exp020-universe-v1') if p.is_dir()))
        _p_r = sorted(set(p.resolve() for p in Path('/kaggle/input').glob('**/exp020-mirror-v2') if p.is_dir()))
        _p_a = sorted(set(p.resolve() for p in Path('/kaggle/input').glob('**/exp026-nc-assets') if p.is_dir()))
        if len(_p_u) != 1 or len(_p_r) != 1 or len(_p_a) != 1:
            raise RuntimeError(f'EXP027 expected one mounted universe / mirror / assets dataset, found {_p_u} {_p_r} {_p_a}')
        _p_dump = ROOT / 'exp025_stage_dump.pkl'
        if not _p_dump.is_file():
            raise RuntimeError('EXP027 A0 stage dump missing (EXP025_DUMP)')
        P_V3MOD = os.path.dirname(_p_find('casmi26-v3-models/**/ranker_0.pkl'))
        P_POOL_DIR = os.path.dirname(_p_find('pool_meta.parquet'))
        os.makedirs(ROOT / 'pcf', exist_ok=True)
        (ROOT / 'pcf' / 'nc_stage.py').write_text(P_STAGE_SRC)
        (ROOT / 'pcf' / 'formula_model.json').write_text(P_FORMULA_MODEL)
        _p_budget = int(max(300, min(4500, 8.3 * 3600 - (time.time() - NB_T0) - 600)))
        _p_cfg = dict(mids=P_MIDS, test=str(COMP / 'test.parquet'), dump=str(_p_dump), universe=str(_p_u[0]), tier=str(_p_a[0] / 'tier.npy'), tier_mode=P_TIER, scorer=P_SCORER,
                      fp_bits=os.path.join(P_POOL_DIR, 'fp_bits.npy'), v3code=P_V3CODE, v3models=P_V3MOD, probe_core=str(ROOT / 'probe_core2.py'), runner_pkg=str(_p_r[0]), site=str(ROOT / 'ice_site'),
                      wheels=os.path.join(os.path.dirname(_p_find('casmi26-iceberg/**/ice_runner.py')), 'wheels'), formula_model=str(ROOT / 'pcf' / 'formula_model.json'), out=str(ROOT / 'pcf'),
                      budget_s=_p_budget, nmax=300, a0=1.0, prior_w=0.5, cat_bonus=1.0, fp_w=4.0, agg='mean', max_spectra=4, group=8, device='cuda', workers=2, order='lib_max', max_molecules=0)
        json.dump(_p_cfg, open(ROOT / 'pcf' / 'cfg.json', 'w'))
        _pgc.collect()
        try:
            import torch as _ptorch
            _ptorch.cuda.empty_cache()
        except Exception:
            pass
        _p_run = _psp.run([sys.executable, str(ROOT / 'pcf' / 'nc_stage.py'), str(ROOT / 'pcf' / 'cfg.json')], stdout=_psp.PIPE, stderr=_psp.STDOUT, text=True, timeout=_p_budget + 900,
                          env={**os.environ, 'PYTHONHASHSEED': '0'})
        print(_p_run.stdout[-2500:])
        _p_rec = json.load(open(ROOT / 'pcf' / 'nc_receipt.json'))
        _p_lists = json.load(open(ROOT / 'pcf' / 'nc_lists.json')) if (ROOT / 'pcf' / 'nc_lists.json').exists() else {}
        P_LISTS = {str(m): v for m, v in _p_lists.items() if str(m) in set(P_MIDS) and v.get('smiles')}
        EXP027_P.update(enabled=True, stage_ran=True, seconds=round(time.time() - _p_t0, 1), budget_s=_p_budget, stage_entries=len(P_LISTS),
                        stage={k_: _p_rec.get(k_) for k_ in ('molecules', 'prepared', 'scored', 'failed_open', 'not_reached', 'stopped_by_budget', 'total_s', 'fatal', 'phases')},
                        errors_sample=dict(list((_p_rec.get('errors') or {}).items())[:20]), per_molecule=_p_rec.get('per_molecule'))
        print('EXP027 stage done', {k_: EXP027_P['stage'].get(k_) for k_ in ('molecules', 'prepared', 'scored', 'failed_open', 'not_reached', 'total_s', 'fatal')}, flush=True)
    except BaseException as _p_error:        # the stage fails closed for a probe: no entry -> the row stays the placeholder (reads .000), A0's rows are never put back
        if isinstance(_p_error, KeyboardInterrupt):
            raise
        print('EXP027 stage failed ->', repr(_p_error)[:500], flush=True)
        P_LISTS = {}
        EXP027_P.update(enabled=False, stage_ran=False, error=repr(_p_error)[:500])
_p_new, _p_rep = _p_ns['apply_probe'](_p_frame, P_PROBE, P_LISTS, _p_chem.score_key)
assert _p_rep['a0_keys_in_output'] == 0, 'EXP027: an A0 key is in a P-CAT-FWD row'
''' + COMMON_TAIL

MERGE_CELL = '''# EXP027: merge the probe receipt into the machine-readable receipt (the receipt cell above validated the final output).
_p_r2 = json.loads((ROOT / 'exp017_receipt.json').read_text())
_p_r2['experiment'] = 'EXP027'
_p_r2['exp027_probe'] = EXP027_P
_p_r2['output']['sha256_after_probe'] = hashlib.sha256((ROOT / 'submission.csv').read_bytes()).hexdigest()
json.dump(_p_r2, open(ROOT / 'exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP027 receipt merged', json.dumps({k_: v_ for k_, v_ in EXP027_P.items() if k_ not in ('per_molecule', 'errors_sample', 'rows')}, default=str)[:1500])
'''


def indent_guard(text: str) -> str:
    return "if not EXP017_FAST_COMMIT:\n" + textwrap.indent(text, "    ")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", choices=sorted(ARMS))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sha", default="", help="git commit of the code this notebook embeds (recorded)")
    a = ap.parse_args()
    arm = a.arm
    cfg = dict(ARMS[arm])
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    rec_a0 = json.loads((A0_PKG / "package_record.json").read_text())
    if digest(A0_NB) != rec_a0["notebook_sha256"]:
        raise RuntimeError("A0 notebook differs from its package record")
    nb = json.loads(A0_NB.read_text())
    cells = nb["cells"]
    src = B.src
    forward = arm == "PCF"
    # (1) integrity layer
    i_int = next(i for i, c in enumerate(cells) if "deployment integrity layer (D1)" in src(c))
    assert src(cells[i_int]) == B.integrity_cell(B.asset_rows(), B.SNAPSHOT_SLUGS + B.WHEEL_MOUNTS), "regenerated integrity cell differs from A0's"
    extra, expected_rows = [], B.asset_rows()
    if forward:
        extra = B.fix_asset_rows({"forward": True}) + [("exp026-nc-assets", str(p.relative_to(ASSETS_PKG)), p.stat().st_size, digest(p))
                                                      for p in sorted(ASSETS_PKG.rglob("*")) if p.is_file() and p.name != "dataset-metadata.json"]      # every mounted file (the integrity layer requires the exact file set)
        mounts = B.SNAPSHOT_SLUGS + B.WHEEL_MOUNTS + ["exp020-universe-v1", "exp020-mirror-v2", "exp026-nc-assets"]
        new_int = B.integrity_cell(B.asset_rows() + extra, mounts)
        ast.parse(new_int)
        cells[i_int]["source"] = new_int
        expected_rows = B.asset_rows() + extra
    # (2) fixture = the probe's own visible output (never scored)
    sys.path.insert(0, str(REPO / "experiments/exp027/stage"))
    import probe_rows as R
    fx_in = pd.read_csv(A0_PKG / "fixture_a0/fixture_A0.csv", dtype=str, keep_default_na=False)
    fixture, _ = R.apply_probe(fx_in, cfg["probe"], {}, lambda s: s)
    slug = cfg["slug"]
    fdir = out / f"fixture_{arm.lower()}"
    fdir.mkdir(parents=True, exist_ok=True)
    fixture.to_csv(fdir / f"fixture_{arm}.csv", index=False)
    man = {"arm": arm, "schema": "exp017-fixture-v1", "source_run": f"A0 visible output with the {cfg['probe']} probe rule applied (never scored)",
           "files": {f"fixture_{arm}.csv": {"bytes": (fdir / f"fixture_{arm}.csv").stat().st_size, "sha256": digest(fdir / f"fixture_{arm}.csv")}}}
    (fdir / "FIXTURE_MANIFEST.json").write_text(json.dumps(man, indent=2, sort_keys=True) + "\n")
    (fdir / "dataset-metadata.json").write_text(json.dumps({"title": f"EXP027 fixture {arm}", "id": f"{OWNER}/exp027-fixture-{arm.lower()}", "licenses": [{"name": "other"}],
                                                           "description": "Private EXP027 visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
    fx_sha = digest(fdir / "FIXTURE_MANIFEST.json")
    i_g = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "visible-fixture quota-saving guard" in src(c))
    g = src(cells[i_g])
    g = B.replace_once(g, 'EXP017_ARM = "A0"', f'EXP017_ARM = "{arm}"', "arm")
    g = B.replace_once(g, "**/exp025-fixture-a0", f"**/exp027-fixture-{arm.lower()}", "fixture mount")
    g = B.replace_once(g, "'fixture_A0.csv'", f"'fixture_{arm}.csv'", "fixture file")
    g = B.replace_once(g, f'EXP017_ASSET_MANIFEST_SHA256 = "{rec_a0["fixture_manifest_sha256"]}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{fx_sha}"', "fixture sha")
    ast.parse(g)
    cells[i_g]["source"] = g
    # (3) dump env cell before the pipeline cell (PCF only)
    i_p = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "BUNDLE = materialise_sources()" in src(c))
    if forward:
        env_cell = "# EXP027: ask A0's own (observer-only) dump code for the post-stage state (BASE / PC / ENG) that the stage needs for its formula votes.\nos.environ['EXP025_DUMP'] = '1'\n"
        cells.insert(i_p, B.code_cell(env_cell))
    # (4) probe cell before the receipt cell, merge cell after it
    rows_src = ROWS.read_text()
    hashes = dict(rows=sha_text(rows_src))
    hashed = "(('rows', P_ROWS_SRC),)"
    template = TOP1_CELL if arm == "PT1" else CATFWD_CELL
    if forward:
        stage_src, fm = STAGE.read_text(), FORMULA_MODEL.read_text()
        hashes.update(stage=sha_text(stage_src), formula_model=sha_text(fm))
        hashed = "(('rows', P_ROWS_SRC), ('stage', P_STAGE_SRC), ('formula_model', P_FORMULA_MODEL))"
        template = template.replace("@@STAGE@@", repr(stage_src)).replace("@@FM@@", repr(fm))
    body = (template.replace("@@PROBE@@", repr(cfg["probe"])).replace("@@PLACEHOLDER@@", repr(PLACEHOLDER)).replace("@@ROWS@@", repr(rows_src))
            .replace("@@HASHES@@", repr(hashes)).replace("@@HASHED@@", hashed))
    assert "@@" not in body
    probe_cell = indent_guard(body)
    ast.parse(probe_cell)
    i_r = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "validate the final output, write the machine-readable receipt" in src(c))
    cells.insert(i_r, B.code_cell(probe_cell))
    merge = indent_guard(MERGE_CELL)
    ast.parse(merge)
    cells.insert(i_r + 2, B.code_cell(merge))
    # (5) header + metadata
    cells[0]["source"] = (f"# EXP027 {arm}: EXP025's A0 notebook (public .477) + a masked-output headroom probe — {cfg['what']}\n\n"
                          "Everything below is the packaged A0 notebook; deviations: the fast-path guard's arm constants"
                          + (", the integrity layer lists the extra mounted datasets (universe, Mirror runner, NC assets), `EXP025_DUMP=1` before the pipeline cell" if forward else "")
                          + ", one post-processing cell (the probe) before the receipt cell, one receipt-merge cell after it. The output of this notebook is a probe, not a submission to select.\n\n---\n" + src(cells[0]))
    folder = out / "kaggle"
    folder.mkdir(exist_ok=True)
    nb_path = folder / f"exp027_{slug.replace('-', '_')}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((A0_PKG / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{OWNER}/exp027-{slug}", "title": cfg["title"], "code_file": nb_path.name})
    meta["dataset_sources"] = ([d for d in meta["dataset_sources"] if "exp025-fixture-a0" not in d]
                               + ([f"{OWNER}/exp020-universe-v1", f"{OWNER}/exp020-mirror-v2", f"{OWNER}/exp026-nc-assets"] if forward else []) + [f"{OWNER}/exp027-fixture-{arm.lower()}"])
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    record = {"arm": arm, "probe": cfg["probe"], "base": "A0 (exp025-a0 v2, public .477)", "a0_notebook_sha256": rec_a0["notebook_sha256"], "notebook": str(nb_path),
              "notebook_sha256": digest(nb_path), "kernel": meta["id"], "fixture_dataset": f"{OWNER}/exp027-fixture-{arm.lower()}", "fixture_manifest_sha256": fx_sha,
              "fixture_file_sha256": man["files"][f"fixture_{arm}.csv"]["sha256"], "fixture_dir": str(fdir), "embedded_sha256": hashes, "code_commit": a.sha,
              "dataset_sources": meta["dataset_sources"], "cells": len(cells), "expected_assets": len(expected_rows), "expected_asset_bytes": sum(r[2] for r in expected_rows)}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in record.items() if k != "dataset_sources"}, indent=2))


if __name__ == "__main__":
    main()
