"""EXP025 Part D (insurance for the case A0 is not adopted): B0 + the NOH third-engine stage, built from the packaged B0 final notebook (EXP024, public .463).

Deviations from B0 (all text-anchored, asserted): the integrity layer's mount / asset tables gain the stage's datasets (EXP020 universe; the Mirror runner for MIR); the stage cell
(same text as the A0 + NOH arms, stage/noh_stage.py) runs before the metric-identity fusion cell; that cell and the E006 overlay take the same third-engine patches as in the replay
(`noh_replay.patch_c49 / patch_c52`, on the unwrapped cell text, re-wrapped under the fast-path switch); the fast-path guard's arm constants; the kernel metadata.

    build_b0n.py --out DIR --fix FP|MIR [--w3 1.0] [--k 25]
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import build_a0 as A  # noqa: E402
import build_b0 as BB  # noqa: E402
import noh_replay as NR  # noqa: E402
import replay_overlay as RO  # noqa: E402

B0_FINAL = BB.D24 / "package/b0/final"
B0_NB = B0_FINAL / "kaggle/exp024_b0.ipynb"
B0_FIXTURE = B0_FINAL / "fixture_b0/fixture_B0.csv"
OWNER = "menoobedrosian"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fix", required=True, choices=("FP", "MIR"))
    ap.add_argument("--w3", type=float, default=None)
    ap.add_argument("--k", type=int, default=25)
    a = ap.parse_args()
    fix = dict(kind=a.fix, w3=a.w3 if a.w3 is not None else (1.0 if a.fix == "FP" else 2.0), k=a.k, forward=(a.fix == "MIR"))
    arm = "B0N" if a.fix == "FP" else "B0M"
    slug = arm.lower()
    rec0 = json.loads((B0_FINAL / "package_record.json").read_text())
    assert A.digest(B0_NB) == rec0["notebook_sha256"]
    nb = json.loads(B0_NB.read_text())
    cells = nb["cells"]
    text = lambda i: "".join(cells[i]["source"])
    # --- fixture dataset (B0's own visible output as the placeholder, as in the NOH probe) -----------------------------------------------
    fdir = a.out / f"fixture_{slug}"
    fdir.mkdir(parents=True, exist_ok=True)
    (fdir / f"fixture_{arm}.csv").write_bytes(B0_FIXTURE.read_bytes())
    manifest = {"arm": arm, "schema": "exp017-fixture-v1", "source_run": "B0 visible output (placeholder for the quota-saving fast commit)",
                "files": {f"fixture_{arm}.csv": {"bytes": (fdir / f"fixture_{arm}.csv").stat().st_size, "sha256": A.digest(fdir / f"fixture_{arm}.csv")}}}
    (fdir / "FIXTURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    (fdir / "dataset-metadata.json").write_text(json.dumps({"title": f"EXP025 fixture {arm}", "id": f"{OWNER}/exp025-fixture-{slug}", "licenses": [{"name": "other"}],
                                                          "description": f"Private EXP025 {arm} visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
    fx_sha = A.digest(fdir / "FIXTURE_MANIFEST.json")
    # --- guard constants ------------------------------------------------------------------------------------------------------------
    gi = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "visible-fixture quota-saving guard" in "".join(c["source"]))
    g = text(gi)
    g = A.replace_once(g, 'EXP017_ARM = "B0"', f'EXP017_ARM = "{arm}"', "arm")
    g = A.replace_once(g, "**/exp024-fixture-b0", f"**/exp025-fixture-{slug}", "fixture mount")
    g = A.replace_once(g, "'fixture_B0.csv'", f"'fixture_{arm}.csv'", "fixture file")
    g = A.replace_once(g, f'EXP017_ASSET_MANIFEST_SHA256 = "{rec0["fixture_manifest_sha256"]}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{fx_sha}"', "fixture manifest sha")
    ast.parse(g)
    cells[gi]["source"] = g
    # --- integrity tables -----------------------------------------------------------------------------------------------------------
    ii = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "_EXPECTED_ASSETS = [" in "".join(c["source"]))
    t = text(ii)
    m1 = re.search(r"^_DATASET_MOUNTS = (\{.*\})$", t, re.M)
    m2 = re.search(r"^_EXPECTED_ASSETS = (\[.*\])$", t, re.M)
    mounts = json.loads(m1.group(1))
    assets = ast.literal_eval(m2.group(1))
    rows = A.fix_asset_rows(fix)
    for name in dict.fromkeys(r[0] for r in rows):
        mounts[name] = name
    assets = assets + rows
    t = t.replace(m1.group(0), "_DATASET_MOUNTS = " + json.dumps(mounts)).replace(m2.group(0), "_EXPECTED_ASSETS = " + repr(assets))
    ast.parse(t)
    cells[ii]["source"] = t
    # --- patches + stage cell -------------------------------------------------------------------------------------------------------
    i49 = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "Independent experimental overlay" in "".join(c["source"]))
    i52 = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "def _factorial_entry" in "".join(c["source"]))
    cells[i52]["source"] = BB.wrap_cell(NR.patch_c52(RO.unwrap(text(i52))))
    cells[i49]["source"] = BB.wrap_cell(NR.patch_c49(RO.unwrap(text(i49))))
    stage = "EXP025_STAGE_RECEIPTS = EXP012_STAGE_RECEIPTS\n" + A.noh_stage_cell(fix["w3"], fix["k"], fix["forward"], fix["forward"], elapsed_expr="time.time() - T0")
    cells.insert(i49, {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": BB.wrap_cell(stage)})
    h = "".join(cells[0]["source"])
    cells[0]["source"] = (f"# EXP025 {arm}: EXP024's B0 notebook (public .463) + the NOH third-engine stage ({a.fix}, W3 {fix['w3']}, K {fix['k']}) for molecules without an [M+H]+ spectrum\n\n"
                          "Deviations from B0: integrity tables (+ the stage's datasets), the stage cell before the metric-identity fusion, the third-engine patches in that cell and in the E006 overlay, "
                          "the fast-path guard constants.\n\n---\n" + h)
    folder = a.out / "kaggle"
    folder.mkdir(parents=True, exist_ok=True)
    nb_path = folder / f"exp025_{slug}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((B0_FINAL / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{OWNER}/exp025-{slug}", "title": f"EXP025 {arm}", "code_file": nb_path.name})
    meta["dataset_sources"] = [d for d in meta["dataset_sources"] if "exp024-fixture-b0" not in d] + [f"{OWNER}/exp020-universe-v1"] + ([f"{OWNER}/exp020-mirror-v2"] if fix["forward"] else []) + [f"{OWNER}/exp025-fixture-{slug}"]
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    record = {"arm": arm, "base": "B0 (exp024-b0 v1)", "fix": fix, "notebook": str(nb_path), "notebook_sha256": A.digest(nb_path), "kernel": meta["id"], "fixture_dataset": f"{OWNER}/exp025-fixture-{slug}",
              "fixture_manifest_sha256": fx_sha, "fixture_file_sha256": manifest["files"][f"fixture_{arm}.csv"]["sha256"], "dataset_sources": meta["dataset_sources"], "cells": len(cells)}
    (a.out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
