"""EXP027 Part F: build "MIRROR-W2 on A0" from EXP025's packaged A0 (kernel menoobedrosian/exp025-a0, public .477): EXP024's B1 arm (the EXP016 Mirror takes the GLACIER slot of the E006
overlay's final joint re-rank) at weight MIRROR_LAM, ported into A0's embedded pinned pipeline. Weight 2.0 = the arm (EXP024 B1W20, public .471 on B0); weight 0.0 = no effect (byte-identical to A0).

Everything of A0's notebook is kept byte-for-byte except (each anchor asserted, each new cell AST-parsed):
  FROZEN PIPELINE (the base64 blob of outer cell 10; an unmodified decode / re-encode reproduces A0's blob byte for byte, asserted):
    E1  one cell inserted before the E006 overlay cell (frozen cell 52): EXP024's `arms.mirror_stage_cell('B1', lam)` (scores the NATIVE spectra of the molecules without a real [M+H]+ with the Mirror
        runner over the same candidate set the ICEBERG / GLACIER / N1 stages score), with the single substitution EXP012_STAGE_RECEIPTS -> EXP025_STAGE_RECEIPTS and a preamble binding MIRROR_ROOT to
        the mount the driver verified (env EXP027_MIRROR_ROOT)
    E2  the E006 overlay cell patched in three places (`experiments/exp027/stage/mw2_logic.py`): audit fields, the B1-only Mirror branch (gated on MIRROR_LAM > 0), one `exp027_mw2` report block
    (the blob's FROZEN_SHA256 constant and base64 text in outer cell 10 follow)
  DRIVER
    O1  the D1 integrity cell regenerated with the Mirror mount's rows (the regeneration without the extra mount is first asserted equal to A0's own cell)
    O2  one verification cell before the fast-path guard (manifest pin, source-checkpoint pin, gl_fuse.py equality with A0's bundle, hands the verified root to the pipeline; both paths)
    O3  the guard's arm constants and fixture (A0's own visible output, never scored); EXP024's commit-time Mirror smoke appended to the guard's smoke block (names adapted to A0's guard)
    O4  one receipt-merge cell after A0's receipt cell (Mirror stage health, overlay counts, pins; status `degraded` unless the stage health starts with `MIRROR OK`)
    O5  the markdown header and the kernel metadata (private datasets: A0's six + exp020-mirror-v2 + the fixture)

    build_mw2.py ARM --out DIR [--sha COMMIT]      ARM in MW2 (weight 2.0), MW20 (weight 0.0: parity notebook)
Nothing is uploaded or pushed: this writes local files only.
"""
from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import importlib.util
import json
import re
import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
A0_PKG = D / "CASMI_Experiment_025/package/a0_final"
A0_NB = A0_PKG / "kaggle/exp025_a0.ipynb"
MIRROR_DIR = D / "CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2"
MIRROR_CKPT_SHA = "7dbf47c4a1839a8e275b45b4a6fdc24840ecaeed038767b9ed5443344d0090b4"    # EXP016 best.ckpt (EXP024 build_b0.MIRROR_CKPT_SHA)
OWNER = "menoobedrosian"
ARMS = {
    "MW2": dict(slug="mw2", lam=2.0, title="EXP027 A0 MW2", what="the EXP016 Mirror in the E006 joint re-rank (EXP024 B1 arm, weight 2.0)"),
    "MW20": dict(slug="mw20", lam=0.0, title="EXP027 A0 MW20", what="the Mirror stage with weight 0 (parity notebook: output byte-identical to A0)"),
}

sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp027/stage"))
import arms as A  # noqa: E402  (EXP024: mirror_stage_cell, mirror_smoke_addition)
import mw2_logic as L  # noqa: E402

spec = importlib.util.spec_from_file_location("build_a0", REPO / "experiments/exp025/scripts/build_a0.py")
B = importlib.util.module_from_spec(spec)
sys.modules["build_a0"] = B
spec.loader.exec_module(B)


def sha_text(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def digest(p: Path) -> str:
    return B.digest(p)


def indent_guard(text: str) -> str:
    return "if not EXP017_FAST_COMMIT:\n" + textwrap.indent(text, "    ")


# ---------------------------------------------------------------------------------------------------------- stage cell ---
def stage_cell(lam: float) -> str:
    text = A.mirror_stage_cell("B1", lam)
    text = B.replace_once(text, "EXP012_STAGE_RECEIPTS['mirror']", "EXP025_STAGE_RECEIPTS['mirror']", "stage receipts name")
    assert "EXP012" not in text
    head = ("# ---- EXP027 Part F (MIRROR-W2 on A0): EXP024's Mirror stage cell, unchanged apart from the receipts dict name and the MIRROR_ROOT preamble ----\n")
    out = head + L.PREAMBLE + text
    ast.parse(out)
    return out


def patch_frozen_blob(cell_text: str, lam: float, rec_a0: dict) -> tuple[str, dict]:
    """Outer cell 10 with the frozen pipeline's blob re-embedded: Mirror stage cell inserted before the E006 overlay cell and the overlay cell patched."""
    m = re.search(r"^FROZEN_B64 = '([A-Za-z0-9+/=]+)'$", cell_text, re.M)
    raw = base64.b64decode(m.group(1))
    if B.sha_bytes(raw) != rec_a0["frozen_sha256_packaged"] or f"FROZEN_SHA256 = '{rec_a0['frozen_sha256_packaged']}'" not in cell_text:
        raise RuntimeError("A0's embedded pipeline differs from its package record")
    frozen = json.loads(raw)
    if (json.dumps(frozen, indent=1, ensure_ascii=False) + "\n").encode() != raw:
        raise RuntimeError("an unmodified decode / re-encode of the frozen blob is not byte-identical")
    cells = frozen["cells"]
    texts = ["".join(c["source"]) if not isinstance(c["source"], str) else c["source"] for c in cells]
    i52 = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "def _factorial_entry" in texts[i]]
    if len(i52) != 1:
        raise RuntimeError(f"E006 overlay cell: expected one, found {i52}")
    i52 = i52[0]
    if "v7c: MetFrag-lite fragment evidence" not in texts[i52 - 1] or "Rank-2 placement of the second engine" not in texts[i52 + 1]:
        raise RuntimeError("the E006 overlay cell is not between the v7c fragment cell and the rank-2 cell")
    patched = L.patch_overlay(texts[i52])
    cells[i52]["source"] = patched
    cells.insert(i52, {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": stage_cell(lam)})
    for c in cells:
        if c["cell_type"] == "code":
            ast.parse("\n".join(l for l in "".join(c["source"]).splitlines() if not l.lstrip().startswith(("!", "%"))))
    new_raw = (json.dumps(frozen, indent=1, ensure_ascii=False) + "\n").encode()
    new_sha = B.sha_bytes(new_raw)
    out = B.replace_once(cell_text, f"FROZEN_SHA256 = '{rec_a0['frozen_sha256_packaged']}'", f"FROZEN_SHA256 = '{new_sha}'", "pinned frozen sha")
    if out.count(m.group(1)) != 1:
        raise RuntimeError("frozen blob anchor")
    out = out.replace(m.group(1), base64.b64encode(new_raw).decode())
    ast.parse(out)
    return out, dict(frozen_sha256_a0=rec_a0["frozen_sha256_packaged"], frozen_sha256_mw2=new_sha, overlay_cell_index=i52, stage_cell_index=i52, frozen_cells=len(cells))


# ----------------------------------------------------------------------------------------------------------- driver cells ---
def mirror_rows() -> list[tuple]:
    rows = [r for r in B.fix_asset_rows({"forward": True}) if r[0] == "exp020-mirror-v2"]     # EXP025's own helper (the universe mount's rows are dropped)
    assert rows and any(r[1] == "MANIFEST.json" for r in rows)
    return rows


def verify_cell(lam: float) -> str:
    manifest_sha = digest(MIRROR_DIR / "MANIFEST.json")
    text = f'''# ---- EXP027 MW2: verify the private Mirror v2 dataset (fail closed); runs on BOTH paths. A0's integrity layer (D1, cell above) has size- and sha256-verified every file of the mount against the
# dataset's own MANIFEST.json; this cell pins the manifest and the source checkpoint, checks that the Mirror runner's gl_fuse.py is A0's bundle copy, and hands the verified root to the pipeline. ----
EXP027_MIRROR_MANIFEST_SHA256 = "{manifest_sha}"
EXP027_MIRROR_CKPT_SHA256 = "{MIRROR_CKPT_SHA}"
EXP027_MIRROR_LAM = {lam!r}
MIRROR_ROOT = EXP025_ASSET_ROOTS['exp020-mirror-v2']
_x27_manifest = MIRROR_ROOT / 'MANIFEST.json'
if hashlib.sha256(_x27_manifest.read_bytes()).hexdigest() != EXP027_MIRROR_MANIFEST_SHA256:
    raise RuntimeError('EXP027 Mirror manifest hash mismatch')
_x27_man = json.loads(_x27_manifest.read_text())
if _x27_man['checkpoint']['original_sha256'] != EXP027_MIRROR_CKPT_SHA256:
    raise RuntimeError('EXP027 Mirror source checkpoint SHA is not the EXP016 best.ckpt')
for _x27_rel in ('gl_runner.py', 'gl_fuse.py', 'ckpt/mirror.pt'):
    if _x27_rel not in _x27_man['files'] or not (MIRROR_ROOT / _x27_rel).is_file():
        raise RuntimeError(f'EXP027 Mirror asset missing: {{_x27_rel}}')
_x27_a0_fuse = [r['sha256'] for r in EXP025_ASSET_FILES if r['path'].endswith('casmi26-glacier/gl_fuse.py')]
if len(_x27_a0_fuse) != 1 or _x27_a0_fuse[0] != _x27_man['files']['gl_fuse.py']['sha256']:
    raise RuntimeError('EXP027 the Mirror runner gl_fuse.py is not byte-identical to A0 bundle copy')
os.environ['EXP027_MIRROR_ROOT'] = str(MIRROR_ROOT)
print('EXP027 Mirror dataset verified:', len(_x27_man['files']), 'files, weight', EXP027_MIRROR_LAM)
'''
    ast.parse(text)
    return text


def smoke_addition() -> str:
    t = A.mirror_smoke_addition()
    t = re.sub(r"\b_te\b", "_te_fix", t)
    t = t.replace("open('exp017_receipt.json'", "open(ROOT / 'exp017_receipt.json'")
    assert t.count("ROOT / 'exp017_receipt.json'") == 2 and "'exp017_receipt.json'" not in t.replace("ROOT / 'exp017_receipt.json'", "")
    return textwrap.indent(t, "    ")


MERGE_CELL = '''# EXP027 MW2: merge the Mirror stage health and the overlay's Mirror counts into the machine-readable receipt (the receipt cell above validated the final output).
_m_r = json.loads((ROOT / 'exp017_receipt.json').read_text())
_m_stage = json.loads((ROOT / 'exp025_stage_receipt.json').read_text()).get('mirror') or {}
_m_ov = json.loads((ROOT / 'experiment_verification.json').read_text()).get('exp027_mw2')
_m_r['experiment'] = 'EXP027'
_m_r['exp027_mw2'] = dict(arm=EXP017_ARM, mirror_lam=EXP027_MIRROR_LAM, mirror_stage=_m_stage, overlay=_m_ov, mirror_manifest_sha256=EXP027_MIRROR_MANIFEST_SHA256,
                          mirror_ckpt_sha256=EXP027_MIRROR_CKPT_SHA256, output_sha256=hashlib.sha256((ROOT / 'submission.csv').read_bytes()).hexdigest())
if not str(_m_stage.get('health', '')).startswith('MIRROR OK') or _m_ov is None:
    _m_r['status'] = 'degraded: ' + str(_m_stage.get('health'))[:200]
json.dump(_m_r, open(ROOT / 'exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP027 receipt merged', json.dumps({k_: v_ for k_, v_ in _m_r['exp027_mw2'].items() if k_ != 'mirror_stage'}, default=str)[:1200], '| Mirror:', _m_stage.get('health'))
'''


def build(arm: str, out: Path, sha: str = "") -> dict:
    cfg = dict(ARMS[arm])
    slug, lam = cfg["slug"], cfg["lam"]
    out.mkdir(parents=True, exist_ok=True)
    rec_a0 = json.loads((A0_PKG / "package_record.json").read_text())
    if digest(A0_NB) != rec_a0["notebook_sha256"]:
        raise RuntimeError("A0 notebook differs from its package record")
    nb = json.loads(A0_NB.read_text())
    cells = nb["cells"]
    src = B.src
    # O1: integrity layer with the Mirror mount (the regeneration without it must reproduce A0's cell first)
    i_int = next(i for i, c in enumerate(cells) if "deployment integrity layer (D1)" in src(c))
    assert src(cells[i_int]) == B.integrity_cell(B.asset_rows(), B.SNAPSHOT_SLUGS + B.WHEEL_MOUNTS), "regenerated integrity cell differs from A0's"
    rows = B.asset_rows() + mirror_rows()
    new_int = B.integrity_cell(rows, B.SNAPSHOT_SLUGS + B.WHEEL_MOUNTS + ["exp020-mirror-v2"])
    ast.parse(new_int)
    cells[i_int]["source"] = new_int
    # fixture = A0's visible output, re-labelled (never scored)
    fdir = out / f"fixture_{slug}"
    fdir.mkdir(parents=True, exist_ok=True)
    fx_file = f"fixture_{arm}.csv"
    (fdir / fx_file).write_bytes((A0_PKG / "fixture_a0/fixture_A0.csv").read_bytes())
    man = {"arm": arm, "schema": "exp017-fixture-v1", "source_run": "A0's visible output (EXP025 fixture_A0.csv, byte-identical; never scored)",
           "files": {fx_file: {"bytes": (fdir / fx_file).stat().st_size, "sha256": digest(fdir / fx_file)}}}
    (fdir / "FIXTURE_MANIFEST.json").write_text(json.dumps(man, indent=2, sort_keys=True) + "\n")
    (fdir / "dataset-metadata.json").write_text(json.dumps({"title": f"EXP027 fixture {arm}", "id": f"{OWNER}/exp027-fixture-{slug}", "licenses": [{"name": "other"}],
                                                           "description": "Private EXP027 visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
    fx_sha = digest(fdir / "FIXTURE_MANIFEST.json")
    # O3: guard constants + commit-time Mirror smoke
    i_g = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "visible-fixture quota-saving guard" in src(c))
    g = src(cells[i_g])
    g = B.replace_once(g, 'EXP017_ARM = "A0"', f'EXP017_ARM = "{arm}"', "arm")
    g = B.replace_once(g, "**/exp025-fixture-a0", f"**/exp027-fixture-{slug}", "fixture mount")
    g = B.replace_once(g, "'fixture_A0.csv'", f"'{fx_file}'", "fixture file")
    g = B.replace_once(g, f'EXP017_ASSET_MANIFEST_SHA256 = "{rec_a0["fixture_manifest_sha256"]}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{fx_sha}"', "fixture sha")
    anchor = "    print('EXP025 forward smoke ok', _receipt['forward_smoke'])\n"
    g = B.replace_once(g, anchor, anchor + smoke_addition(), "guard smoke anchor")
    ast.parse(g)
    cells[i_g]["source"] = g
    # O2: verification cell before the guard
    cells.insert(i_g, B.code_cell(verify_cell(lam)))
    # E1 + E2: the frozen pipeline blob
    i_b = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "FROZEN_B64 = '" in src(c))
    new_text, blob = patch_frozen_blob(src(cells[i_b]), lam, rec_a0)
    cells[i_b]["source"] = new_text
    # O4: merge cell after the receipt cell
    i_r = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "validate the final output, write the machine-readable receipt" in src(c))
    merge = indent_guard(MERGE_CELL)
    ast.parse(merge)
    cells.insert(i_r + 1, B.code_cell(merge))
    # O5: header + metadata
    cells[0]["source"] = (f"# EXP027 {arm}: EXP025's A0 notebook (public .477) + {cfg['what']}\n\n"
                          "Everything below is the packaged A0 notebook; deviations: the Mirror stage cell inserted into the embedded pipeline before the E006 overlay cell, three edits of the E006 overlay "
                          "cell (the Mirror in the final joint re-rank, EXP024's B1 arm; weight 0 leaves A0's code path untouched), the integrity layer lists the extra mounted dataset (exp020-mirror-v2), "
                          "one Mirror dataset verification cell and the Mirror commit-time smoke, the fast-path guard's arm constants and fixture, one receipt-merge cell.\n\n---\n" + src(cells[0]))
    folder = out / "kaggle"
    folder.mkdir(exist_ok=True)
    nb_path = folder / f"exp027_a0_{slug}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((A0_PKG / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{OWNER}/exp027-a0-{slug}", "title": cfg["title"], "code_file": nb_path.name})
    meta["dataset_sources"] = [d for d in meta["dataset_sources"] if "exp025-fixture-a0" not in d] + [f"{OWNER}/exp020-mirror-v2", f"{OWNER}/exp027-fixture-{slug}"]
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    record = {"arm": arm, "mirror_lam": lam, "base": "A0 (exp025-a0 v2, public .477)", "a0_notebook_sha256": rec_a0["notebook_sha256"], "notebook": str(nb_path), "notebook_sha256": digest(nb_path),
              "kernel": meta["id"], "fixture_dataset": f"{OWNER}/exp027-fixture-{slug}", "fixture_manifest_sha256": fx_sha, "fixture_file_sha256": man["files"][fx_file]["sha256"],
              "fixture_dir": str(fdir), "mirror_manifest_sha256": digest(MIRROR_DIR / "MANIFEST.json"), "mirror_ckpt_sha256": MIRROR_CKPT_SHA, "code_commit": sha,
              "embedded_sha256": {"mw2_logic": digest(REPO / "experiments/exp027/stage/mw2_logic.py"), "exp024_arms": digest(REPO / "experiments/exp024/scripts/arms.py")},
              "blob": blob, "dataset_sources": meta["dataset_sources"], "cells": len(cells), "expected_assets": len(rows), "expected_asset_bytes": sum(r[2] for r in rows)}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", choices=sorted(ARMS))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sha", default="", help="commit of the code this notebook embeds (recorded in the package record)")
    a = ap.parse_args()
    record = build(a.arm, a.out, a.sha)
    print(json.dumps({k: v for k, v in record.items() if k != "dataset_sources"}, indent=2))


if __name__ == "__main__":
    main()
