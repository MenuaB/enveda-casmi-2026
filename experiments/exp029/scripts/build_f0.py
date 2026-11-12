"""EXP029 Part C: build F0, a faithful reproduction of alexchilton/casmi26-lb-0-487-peaks-to-structures-scorer (public .487) with packaging-only deviations.

Source (untrusted, read as data, hash-pinned): the notebook's sha256 and its embedded frozen 0.465 pipeline (A0's audited d1e757c2..., the same bytes) are verified before anything is built.
The scientific code (the frozen pipeline, the helper modules, the public + v80 neural z-average, the fragment check, the v8 mass prior and rank-1 rule, the final layer, ozertuu's
extlib rank-1 overlay) is the source's text, every constant unchanged. Deviations, all packaging; D1-D7 are A0's (experiments/exp025/scripts/build_a0.py), applied unchanged to the
same frozen pipeline:

  D1  integrity layer: every mounted file of the nine private pinned snapshots (A0's six + exp029-extlib, exp029-massbank, exp029-scorer-v80) is size- and sha256-verified, file sets
      must match, fail closed
  D2  the frozen preflight's GPU assert is skippable only under EXP025_ALLOW_CPU=1 (local CPU proofs)
  D3  frozen cell 30: uniform full-input execution on a canonically ordered copy of the test file; the visible fixture takes the driver's fast path (with a commit-time ICEBERG /
      GLACIER smoke) instead of the source's own fast commit
  D4  frozen cells 32 / 34 / 39 fail closed with stage receipts; frozen cell 54's inventory points at the private snapshots' owner
  D5  stage receipt inside the frozen process; final receipt in the driver
  D6  every driver cell after the guard sits under the fast-path switch (AST-verified)
  D7  (local rehearsals only) literal /kaggle paths inside the frozen blob rewritten at run time
  D8  Rule B1: NIST-origin rows of the external libraries excluded (count in DECISIONS 3; the snapshot carries the count)
  D9  receipts for the two new layers: the neural bundles `_swap_to_ours` selected (sha256 of each final_model.pt; the z-average ran) and the extlib overlay (rows loaded per
      library, hits, promotions, seconds); both fail closed when the pinned v80 checkpoint or the pinned libraries were not the ones used

    build_f0.py --visible-csv sample_submission.csv --out DIR [--arm F0]
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp025/scripts"))
import build_a0 as A  # noqa: E402

D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029")
SRC_NB = D29 / "sources/alexchilton__casmi26-lb-0-487-peaks-to-structures-scorer/casmi26-lb-0-487-peaks-to-structures-scorer.ipynb"
SRC_META = SRC_NB.parent / "kernel-metadata.json"
SRC_SHA = "380e2c820c2a47cfad268b75cdd0dfc564350b599b9b052a1915d292987113c5"
SOURCE = "alexchilton/casmi26-lb-0-487-peaks-to-structures-scorer"
OWNER = A.OWNER
NEW_SNAPSHOTS = ["exp029-extlib", "exp029-massbank", "exp029-scorer-v80"]
V80_SHA = "c08d2101154d057890de088be63834eb622468892a3b842512fdc5a65e02ff46"
PUBLIC_SHA = "44436b2daec64373e66f9120dd2389c24fc83dd9430ebeeac18e3cb49dcb9642"
N_CELLS = 31
GUARD_AFTER = 14          # source cell 14 (fragment-check module text) is the last definition cell; cell 15 runs the pipeline
INTEGRITY_AFTER = 6       # source cell 6 defines INPUT / ROOT / COMP


def expected_overlay_rows() -> dict:
    audit = json.loads((REPO / "experiments/exp029/manifests/library_audit.json").read_text())
    man = json.loads((D29 / "snapshots/exp029-extlib/MANIFEST.json").read_text())
    a = audit["takumuhata/casmi26-extlib"]["overlay_reference_rows"] - int(man["d8_rows_removed"])
    b = audit["samartalwar/casmi-2026-spectral-library-massbankharmonized"]["overlay_reference_rows"]
    mb_man = json.loads((D29 / "snapshots/exp029-massbank/MANIFEST.json").read_text())
    if int(mb_man.get("d8_rows_removed", 0)):
        raise RuntimeError("massbank D8 rows not supported by this count")
    return {"source_a": a, "total": a + b}


def new_snapshot_rows() -> list[tuple]:
    rows = []
    for slug in NEW_SNAPSHOTS:
        root = D29 / "snapshots" / slug
        man = json.loads((root / "MANIFEST.json").read_text())
        for rel, v in sorted(man["files"].items()):
            rows.append((slug, rel, int(v["bytes"]), v["sha256"]))
        rows.append((slug, "MANIFEST.json", (root / "MANIFEST.json").stat().st_size, A.digest(root / "MANIFEST.json")))
    return rows


# ------------------------------------------------------------------------------------------------------------ D9 (neural) ---
NEURAL_RECEIPT_CELL = f"""# EXP029 D9: neural scorer receipt. `_swap_to_ours` (source) chose OURS_BUNDLE; the source z-averages the public and the v80 scores when both passes succeed.
# Fail closed when the pinned v80 checkpoint is not the one used (the source would silently keep the public bundle) or the second pass did not run.
def _exp029_sha(_p):
    _h = hashlib.sha256()
    with open(_p, 'rb') as _f:
        for _b in iter(lambda: _f.read(1 << 23), b''):
            _h.update(_b)
    return _h.hexdigest()
EXP029_NEURAL_RECEIPT = {{
    'public_bundle': str(PUB_BUNDLE), 'ours_bundle': str(OURS_BUNDLE),
    'public_final_model_sha256': _exp029_sha(Path(PUB_BUNDLE) / 'final_model.pt'), 'ours_final_model_sha256': _exp029_sha(Path(OURS_BUNDLE) / 'final_model.pt'),
    'ours_config_used': (Path(OURS_BUNDLE) / 'config_used.json').is_file(),
    'neural_public_parquet': (ROOT / 'neural_public.parquet').is_file(), 'neural_ours_parquet': (ROOT / 'neural_ours.parquet').is_file(),
    'mode': '0.5*z(public) + 0.5*z(ours)' if (ROOT / 'neural_ours.parquet').is_file() else 'public only', 'neural_ok': bool(NEURAL_OK)}}
if (EXP029_NEURAL_RECEIPT['ours_final_model_sha256'] != {V80_SHA!r} or EXP029_NEURAL_RECEIPT['public_final_model_sha256'] != {PUBLIC_SHA!r}
        or not EXP029_NEURAL_RECEIPT['neural_ours_parquet'] or not EXP029_NEURAL_RECEIPT['neural_public_parquet']):
    raise RuntimeError(f'EXP029 D9: the neural layer did not run as the source does: {{EXP029_NEURAL_RECEIPT}}')
print('EXP029 neural receipt', EXP029_NEURAL_RECEIPT, flush=True)
"""

# ----------------------------------------------------------------------------------------------------------- D9 (overlay) ---
OV_A_OLD = "            print(f'[apex-extlib] Loaded {len(refs)} reference spectra from Source A.')\n"
OV_A_NEW = OV_A_OLD + "            EXP029_OVERLAY_COUNTS['source_a'] = len(refs); EXP029_OVERLAY_COUNTS['source_a_meta'] = meta_hits[0]   # EXP029 D9 receipt\n"
OV_B_OLD = "            print(f'[apex-extlib] Total references after Source B: {len(refs)} spectra.')\n"
OV_B_NEW = OV_B_OLD + "            EXP029_OVERLAY_COUNTS['total'] = len(refs); EXP029_OVERLAY_COUNTS['source_b_file'] = mb_hits[0]   # EXP029 D9 receipt\n"
OV_E_OLD = "        except Exception as exc:\n            new_smis = smis\n"
OV_E_NEW = ("        except Exception as exc:\n            new_smis = smis\n"
            "            EXP029_OVERLAY_COUNTS['molecule_errors'] = EXP029_OVERLAY_COUNTS.get('molecule_errors', 0) + 1   # EXP029 D9 receipt\n")
OV_HEAD = "EXP029_OVERLAY_COUNTS = {}   # EXP029 D9: filled inside the overlay (rows loaded per library, per-molecule errors)\n"


def overlay_check_cell(expected: dict) -> str:
    return f"""# EXP029 D9: extlib overlay receipt; fail closed when the overlay did not run on the pinned libraries (the source keeps the submission untouched and goes on).
_ov_path = ROOT / 'apex_extlib_audit.json'
EXP029_OVERLAY_RECEIPT = {{'audit': json.loads(_ov_path.read_text()) if _ov_path.is_file() else None, 'counts': dict(EXP029_OVERLAY_COUNTS), 'expected': {expected!r}}}
if (EXP029_OVERLAY_RECEIPT['audit'] is None or EXP029_OVERLAY_COUNTS.get('source_a') != {expected['source_a']} or EXP029_OVERLAY_COUNTS.get('total') != {expected['total']}
        or 'exp029-extlib' not in str(EXP029_OVERLAY_COUNTS.get('source_a_meta')) or 'exp029-massbank' not in str(EXP029_OVERLAY_COUNTS.get('source_b_file'))):
    raise RuntimeError(f'EXP029 D9: the extlib overlay did not run on the pinned libraries: {{EXP029_OVERLAY_RECEIPT}}')
print('EXP029 overlay receipt', EXP029_OVERLAY_RECEIPT, flush=True)
"""


def receipt_cell(arm: str) -> str:
    return f'''# EXP029 {arm}: validate the final output, write the machine-readable receipt (D5, D9).
from rdkit import Chem as _VChem
_final = pd.read_csv(ROOT / 'submission.csv', dtype=str, keep_default_na=False)
if list(_final.columns) != ['molecule_id', 'smiles'] or _final.molecule_id.tolist() != SAMPLE_IDS:
    raise RuntimeError('submission.csv schema or molecule IDs differ from the interface contract')
_lengths, _bad = [], []
for _row in _final.itertuples(index=False):
    _smiles = [x for x in str(_row.smiles).split(';') if x]
    _lengths.append(len(_smiles))
    if not 1 <= len(_smiles) <= 25:
        raise RuntimeError(f'invalid output length for {{_row.molecule_id}}: {{len(_smiles)}}')
    for _value in _smiles:
        if _VChem.MolFromSmiles(_value) is None:
            _bad.append((str(_row.molecule_id), _value))
if _bad:
    raise RuntimeError(f'invalid outputs: {{_bad[:3]}}')
shutil.copyfile(ROOT / 'submission.csv', ROOT / f'submission_{{EXP017_ARM}}.csv')

def _load(name):
    try:
        return json.loads((ROOT / name).read_text())
    except Exception as _e:
        return {{'status': f'unreadable: {{_e!r}}'}}

_stage = _load('exp025_stage_receipt.json')
_frozen = _load('execution_receipt.json')
_merge = _load('merge_report.json')
_para = _load('spectral_parallax_report.json')
_v8 = _load('v8_report.json')
_nf = pd.read_parquet(ROOT / 'neural_candidate_features.parquet')
_act = _nf[_nf.processed.astype(bool)]
_receipt = {{
    'experiment': 'EXP029', 'arm': EXP017_ARM, 'path': 'full', 'status': 'ok',
    'source': '{SOURCE}', 'source_notebook_sha256': '{SRC_SHA}', 'frozen_pipeline_sha256_source': '{A.FROZEN_SHA}',
    'frozen_pipeline_sha256_run': FROZEN_SHA256,
    'input': {{'molecules': len(SAMPLE_IDS), 'fast_path_decision': EXP017_DECISION, 'is_rerun': bool(IS_RERUN)}},
    'config': {{'VARIANT': VARIANT, 'CUSTOM': CUSTOM, 'RRF_OFFSET': RRF_OFFSET, 'PHYSICAL': PHYSICAL, 'PROVENANCE': PROVENANCE, 'FRAG_ON_V2': FRAG_ON_V2, 'V8': V8,
               'POP_W': POP_W, 'SPEC_W': SPEC_W, 'NP_W': NP_W, 'LIB_HIT_GATE': LIB_HIT_GATE, 'PIN_OLD_LEADER': PIN_OLD_LEADER, 'OUTSIDER_FILL': OUTSIDER_FILL,
               'TIME_GUARD_HOURS': TIME_GUARD_HOURS, 'PHYSICAL_POST_SECONDS': PHYSICAL_POST_SECONDS, 'MASS': [MASS_CENTER, MASS_FREE, MASS_FULL, MASS_W, MASS_LEAD_OFF, MASS_LIB_TAU]}},
    'frozen_execution_receipt': {{k: _frozen.get(k) for k in ('is_full_run', 'processed_molecules', 'candidate_promotion_fix', 'mode')}},
    'stages': _stage,
    'driver_stages': [(n, round(s, 1), st) for n, s, st in STAGES],
    'neural': {{'candidates_scored': int(len(_act)), 'molecules': int(_act.molecule_id.nunique()),
               'molecules_all_spectra_ok': int(_act.groupby('molecule_id').neural_ok.all().sum()), 'outsiders_ok': bool(OUTSIDERS_OK)}},
    'neural_bundles': EXP029_NEURAL_RECEIPT,
    'fragment_check': {{k: _para.get(k) for k in ('status', 'error', 'changed_rows', 'top1_changed', 'tail_changed', 'adjacent_swaps', 'control_restored', 'remaining_seconds')}},
    'merge': {{k: _merge.get(k) for k in ('status', 'rows', 'merged', 'leader_moves', 'ranks_reordered', 'dedup_swaps', 'outsider_fills', 'lotus_fills', 'old_leader_pinned',
                                          'lib_hit_molecules', 'output_equals_custom', 'exception')}},
    'v8': _v8,
    'overlay': EXP029_OVERLAY_RECEIPT,
    'output': {{'rows': len(_final), 'min_identities': min(_lengths), 'max_identities': max(_lengths), 'sha256': _sha256(ROOT / 'submission.csv')}},
    'runtime': {{'rdkit': getattr(globals().get('rdkit'), '__version__', None) or _VChem.rdBase.rdkitVersion, 'python': platform.python_version(), 'gpu': GPU, 'elapsed_s': round(time.time() - NB_T0, 3)}},
    'assets': {{'files': len(EXP025_ASSET_FILES), 'bytes': sum(r['bytes'] for r in EXP025_ASSET_FILES),
               'manifest_sha256': hashlib.sha256(json.dumps(EXP025_ASSET_FILES, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}},
}}
if str(_merge.get('status')) != 'applied':
    _receipt['status'] = 'degraded: merge ' + str(_merge.get('status'))
if str(_para.get('status', _para.get('error', ''))).startswith(('error', 'skipped')) or _para.get('error'):
    _receipt['status'] = 'degraded: fragment check ' + str(_para.get('status', _para.get('error')))
if str((_v8.get('mass') or {{}}).get('status')) != 'on':
    _receipt['status'] = 'degraded: v8 mass prior ' + str((_v8.get('mass') or {{}}).get('status'))
json.dump(_receipt, open(ROOT / 'exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP029 receipt', json.dumps(_receipt, indent=2, default=str)[:12000])
'''


REHEARSAL_CELL = """# EXP029 T4 REHEARSAL ONLY (kernel exp029-f0-t4, never submitted; DECISIONS 6): the variable Kaggle sets on the hidden rerun, so the visible 400 molecules take the
# full path exactly as the hidden rerun does (the guard and the source's IS_RERUN both read it). Every other cell is F0's, byte for byte.
import os
os.environ['KAGGLE_IS_COMPETITION_RERUN'] = '1'
"""


def build(visible_csv: Path, out: Path, note: str, arm: str = "F0", docker: str = "original", rehearsal: bool = False) -> dict:
    if A.digest(SRC_NB) != SRC_SHA:
        raise RuntimeError("pinned source notebook hash changed")
    source = json.loads(SRC_NB.read_text())
    cells = source["cells"]
    assert len(cells) == N_CELLS
    src = A.src
    # --- the frozen pipeline (cell 12): decode, verify, patch with A0's D2-D5, re-embed -------------------------------------------
    c12 = src(cells[12])
    m = re.search(r"^FROZEN_B64 = '([A-Za-z0-9+/=]+)'$", c12, re.M)
    frozen_raw = base64.b64decode(m.group(1))
    if A.sha_bytes(frozen_raw) != A.FROZEN_SHA:
        raise RuntimeError("frozen pipeline hash differs from the audited one")
    frozen = A.patch_frozen(json.loads(frozen_raw), None)
    orig = json.loads(frozen_raw)
    wheel_text = re.search(r"def simulator_rdkit_wheel\(pkg\):\n.*?        f'and this platform is required for ICEBERG/GLACIER; candidates: \{bundled \+ external\}'\)\n", src(orig["cells"][26]), re.S)
    preseed = re.search(r"def _claw_preseed_site\(pkg, site\):\n.*?    return want\n", src(orig["cells"][41]), re.S)
    if not wheel_text or not preseed:
        raise RuntimeError("simulator wheel / preseed functions not found in the frozen pipeline")
    new_raw = (json.dumps(frozen, indent=1, ensure_ascii=False) + "\n").encode()
    new_sha = A.sha_bytes(new_raw)
    c12_new = A.replace_once(c12, f"FROZEN_SHA256 = '{A.FROZEN_SHA}'", f"FROZEN_SHA256 = '{new_sha}'", "pinned frozen sha")
    if c12_new.count(m.group(1)) != 1:
        raise RuntimeError("frozen blob anchor")
    c12_new = c12_new.replace(m.group(1), base64.b64encode(new_raw).decode())
    # --- D7 in materialise_sources (cell 13) --------------------------------------------------------------------------------------
    c13_new = A.replace_once(src(cells[13]), A.MATERIALISE_OLD, A.MATERIALISE_NEW, "materialise_sources")
    c13_new = A.replace_once(c13_new, "    global FROZEN\n", "    global FROZEN, FROZEN_SHA256\n", "materialise global")
    # --- D9 anchors in the overlay (cell 24) ---------------------------------------------------------------------------------------
    c24 = src(cells[24])
    assert c24.startswith("# ===== 0.500 APEX OVERLAY"), "overlay cell moved"
    c24_new = OV_HEAD + A.replace_once(A.replace_once(A.replace_once(c24, OV_A_OLD, OV_A_NEW, "overlay source A"), OV_B_OLD, OV_B_NEW, "overlay source B"), OV_E_OLD, OV_E_NEW, "overlay errors")
    for i, needle in ((15, "OURS_BUNDLE = _swap_to_ours(PUB_BUNDLE)"), (16, "from parallax_physical import apply"), (20, "v8 · mass prior table"), (21, "def pxm_merge"),
                      (23, "_RR8_MODEL_Z = "), (26, "What each layer did in this run")):
        assert needle in src(cells[i]), f"source cell {i} moved ({needle})"
    expected = expected_overlay_rows()

    # --- fixture dataset ------------------------------------------------------------------------------------------------------------
    slug = arm.lower()
    fixture_dir = out / f"fixture_{slug}"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    fixture_file = f"fixture_{arm}.csv"
    (fixture_dir / fixture_file).write_bytes(visible_csv.read_bytes())
    fx_manifest = {"arm": arm, "schema": "exp017-fixture-v1", "source_run": note,
                   "files": {fixture_file: {"bytes": (fixture_dir / fixture_file).stat().st_size, "sha256": A.digest(fixture_dir / fixture_file)}}}
    (fixture_dir / "FIXTURE_MANIFEST.json").write_text(json.dumps(fx_manifest, indent=2, sort_keys=True) + "\n")
    (fixture_dir / "dataset-metadata.json").write_text(json.dumps({
        "title": f"EXP029 fixture {arm}", "id": f"{OWNER}/exp029-fixture-{slug}", "licenses": [{"name": "other"}],
        "description": f"Private EXP029 {arm} visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
    fx_sha = A.digest(fixture_dir / "FIXTURE_MANIFEST.json")

    rows = A.asset_rows() + new_snapshot_rows()
    mounts = A.SNAPSHOT_SLUGS + NEW_SNAPSHOTS
    guard = A.guard_cell(fx_sha, arm, preseed.group(0), wheel_text.group(0))
    guard = A.replace_once(guard, "INPUT.glob('**/exp025-fixture-{slug}')".replace("{slug}", slug), f"INPUT.glob('**/exp029-fixture-{slug}')", "fixture mount")
    guard = guard.replace("# EXP025 " + arm + ": visible-fixture", "# EXP029 " + arm + " (A0's guard, EXP025 D3): visible-fixture", 1)
    guard = A.replace_once(guard, "'experiment': 'EXP025', 'arm': EXP017_ARM, 'status': 'ok', 'path': 'fast_commit'", "'experiment': 'EXP029', 'arm': EXP017_ARM, 'status': 'ok', 'path': 'fast_commit'", "guard receipt")

    out_cells: list[dict] = [A.md_cell(
        f"# EXP029 {arm}: {SOURCE}, reproduced with packaging-only deviations\n\n"
        f"Source notebook sha256 `{SRC_SHA}` (public .487 per its own text, submission 58185447; its credits are in the cells below, unchanged). "
        "Deviations (all packaging; the scientific code and every constant are the source's): D1 integrity layer over nine private pinned snapshots (fail closed); D2 the frozen preflight's "
        "GPU assert skippable only for local CPU proofs; D3 uniform full-input execution with canonical input order and the visible-fixture fast path with a commit-time ICEBERG / GLACIER "
        "smoke; D4 engine 2, the PubChem channel and the main engine fail closed with receipts; D5 stage and final receipts; D6 cells that run the pipeline sit under the fast-path switch; "
        "D7 local-rehearsal path rewrite (never active on Kaggle); D8 NIST-origin library rows excluded (Rule B1); D9 receipts for the neural bundles and the extlib overlay, failing closed "
        "when the pinned v80 checkpoint or the pinned libraries were not used.\n\n---\n")]
    for i in range(0, GUARD_AFTER + 1):
        text = {12: c12_new, 13: c13_new}.get(i, src(cells[i]))
        out_cells.append(A.md_cell(text) if cells[i]["cell_type"] == "markdown" else A.code_cell(text))
        if i == INTEGRITY_AFTER:
            out_cells.append(A.code_cell(A.integrity_cell(rows, mounts)))
    out_cells.append(A.code_cell(guard))
    for i in range(GUARD_AFTER + 1, N_CELLS):
        text = {24: c24_new}.get(i, src(cells[i]))
        if cells[i]["cell_type"] == "markdown":
            out_cells.append(A.md_cell(text))
            continue
        out_cells.append(A.code_cell(A.wrap_cell(text)))
        if i == 15:
            out_cells.append(A.code_cell(A.wrap_cell(NEURAL_RECEIPT_CELL)))
        if i == 24:
            out_cells.append(A.code_cell(A.wrap_cell(overlay_check_cell(expected))))
    out_cells.append(A.code_cell(A.wrap_cell(receipt_cell(arm))))

    if rehearsal:
        out_cells.insert(1, A.code_cell(REHEARSAL_CELL))
    nb = {k: v for k, v in source.items() if k != "cells"}
    nb["cells"] = out_cells
    folder = out / "kaggle"
    folder.mkdir(parents=True, exist_ok=True)
    nb_path = folder / (f"exp029_{slug}_t4.ipynb" if rehearsal else f"exp029_{slug}.ipynb")
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    src_meta = json.loads(SRC_META.read_text())
    meta = json.loads((REPO / "experiments/exp024/manifests/kernel_metadata_template.json").read_text())
    meta.update({"id": f"{OWNER}/exp029-{slug}" + ("-t4" if rehearsal else ""), "title": f"EXP029 {arm}" + (" T4 rehearsal" if rehearsal else ""), "code_file": nb_path.name,
                 "dataset_sources": [f"{OWNER}/{s}" for s in A.SNAPSHOT_SLUGS + NEW_SNAPSHOTS] + [f"{OWNER}/exp029-fixture-{slug}"]})
    if docker == "original":
        meta.update({"docker_image": src_meta["docker_image"], "docker_image_pinning_type": "original"})
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    wrapped = sum(1 for c in out_cells if c["cell_type"] == "code" and A.src(c).startswith("if not "))
    exec_fallback = [i for i, c in enumerate(out_cells) if "exp025_cell" in A.src(c)]
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    record = {"arm": arm, "notebook": str(nb_path), "notebook_sha256": A.digest(nb_path), "kernel_metadata_sha256": A.digest(folder / "kernel-metadata.json"), "kernel": meta["id"],
              "source": SOURCE, "source_sha256": SRC_SHA, "frozen_sha256_source": A.FROZEN_SHA, "frozen_sha256_packaged": new_sha, "fixture_dataset": f"{OWNER}/exp029-fixture-{slug}",
              "fixture_manifest_sha256": fx_sha, "fixture_file_sha256": fx_manifest["files"][fixture_file]["sha256"], "fixture_dir": str(fixture_dir), "source_note": note,
              "dataset_sources": meta["dataset_sources"], "docker_image": meta.get("docker_image"), "expected_assets": len(rows), "expected_asset_bytes": sum(r[2] for r in rows),
              "overlay_expected": expected, "v80_sha256": V80_SHA, "cells": len(out_cells), "wrapped_cells": wrapped, "exec_fallback_cells": exec_fallback, "code_commit": commit,
              "deviations": ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9"], "rehearsal_t4": rehearsal}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--visible-csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--note", default="host sample_submission.csv as the placeholder fixture")
    ap.add_argument("--arm", default="F0")
    ap.add_argument("--docker", choices=("original", "default"), default="original")
    ap.add_argument("--rehearsal-t4", action="store_true", help="F0 + one first cell setting the rerun variable (kernel exp029-f0-t4; DECISIONS 6)")
    a = ap.parse_args()
    rec = build(a.visible_csv, a.out, a.note, a.arm, a.docker, a.rehearsal_t4)
    print(json.dumps({k: v for k, v in rec.items() if k != "dataset_sources"}, indent=2))


if __name__ == "__main__":
    main()
