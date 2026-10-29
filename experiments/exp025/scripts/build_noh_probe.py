"""EXP025 Part D: the NOH probe, B0's own final lists only on molecules WITHOUT an [M+H]+ spectrum, the single placeholder `C` on the rest.

Built from the packaged B0 final notebook (EXP024, public .463, byte-for-byte except: the arm constants of the fixture guard, one appended post-processing cell before the receipt cell, and the
kernel metadata). The probe's public score is the credit B0 earns on molecules without an [M+H]+ spectrum, i.e. the most a change restricted to those molecules can lose (EXP021 machinery:
masked positions become ordinary placeholders that can never be an answer; the official metric gives a molecule 1 / rank of its first correct guess).

    build_noh_probe.py --out DIR
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
D24 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024")
B0_FINAL = D24 / "package/b0/final"
B0_NB = B0_FINAL / "kaggle/exp024_b0.ipynb"
B0_FIXTURE = B0_FINAL / "fixture_b0/fixture_B0.csv"
VISIBLE_TEST = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition/test.parquet")
PLACEHOLDER = "C"
OWNER = "menoobedrosian"
ARM, SLUG = "NOHP", "nohp"

PROBE_CELL = '''if not EXP017_FAST_COMMIT:
    # EXP025 NOH probe: B0's own final lists on molecules WITHOUT an [M+H]+ spectrum; the single placeholder 'C' (an ordinary one-carbon molecule that can never be an answer) on the rest.
    # Pure post-processing of submission.csv: nothing upstream changed.
    _noh_adducts = _te.groupby('molecule_id').adduct.agg(lambda s: set(map(str, s))).to_dict()
    _noh_frame = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _noh_has_h = [('[M+H]+' in _noh_adducts[str(m)]) for m in _noh_frame.molecule_id]
    _noh_frame['smiles'] = [('C' if h else s) for h, s in zip(_noh_has_h, _noh_frame.smiles)]
    _noh_frame.to_csv('submission.csv', index=False)
    EXP025_NOH_PROBE = {'molecules': len(_noh_frame), 'kept_without_h': int(len(_noh_has_h) - sum(_noh_has_h)), 'masked_with_h': int(sum(_noh_has_h)), 'placeholder': 'C'}
    print('EXP025 NOH probe applied', EXP025_NOH_PROBE)
'''


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 23), b""):
            h.update(block)
    return h.hexdigest()


def mask_rows(frame: pd.DataFrame, adducts: dict) -> pd.DataFrame:
    out = frame.copy()
    out["smiles"] = [(PLACEHOLDER if "[M+H]+" in adducts[str(m)] else s) for m, s in zip(out.molecule_id, out.smiles)]
    return out


def replace_once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"{what}: expected one match, got {text.count(old)}")
    return text.replace(old, new)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    nb = json.loads(B0_NB.read_text())
    cells = nb["cells"]
    rec0 = json.loads((B0_FINAL / "package_record.json").read_text())
    assert digest(B0_NB) == rec0["notebook_sha256"], "B0 notebook differs from its package record"
    # fixture: B0's visible output with the same mask (the visible rows are the probe cell's own output; never scored)
    test = pd.read_parquet(VISIBLE_TEST, columns=["molecule_id", "adduct"])
    adducts = test.groupby("molecule_id").adduct.agg(lambda s: set(map(str, s))).to_dict()
    fixture = mask_rows(pd.read_csv(B0_FIXTURE, dtype=str, keep_default_na=False), adducts)
    fdir = out / f"fixture_{SLUG}"
    fdir.mkdir(parents=True, exist_ok=True)
    fixture.to_csv(fdir / f"fixture_{ARM}.csv", index=False)
    manifest = {"arm": ARM, "schema": "exp017-fixture-v1", "source_run": "B0 visible output with the NOH probe mask applied",
                "files": {f"fixture_{ARM}.csv": {"bytes": (fdir / f"fixture_{ARM}.csv").stat().st_size, "sha256": digest(fdir / f"fixture_{ARM}.csv")}}}
    (fdir / "FIXTURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    (fdir / "dataset-metadata.json").write_text(json.dumps({"title": f"EXP025 fixture {ARM}", "id": f"{OWNER}/exp025-fixture-{SLUG}", "licenses": [{"name": "other"}],
                                                          "description": "Private EXP025 NOH-probe visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
    fx_sha = digest(fdir / "FIXTURE_MANIFEST.json")
    # notebook: the guard's arm constants, the probe cell, the header
    guard_i = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "visible-fixture quota-saving guard" in "".join(c["source"]))
    g = "".join(cells[guard_i]["source"])
    g = replace_once(g, 'EXP017_ARM = "B0"', f'EXP017_ARM = "{ARM}"', "arm")
    g = replace_once(g, "**/exp024-fixture-b0", f"**/exp025-fixture-{SLUG}", "fixture mount")
    g = replace_once(g, "'fixture_B0.csv'", f"'fixture_{ARM}.csv'", "fixture file")
    old_sha = rec0["fixture_manifest_sha256"]
    g = replace_once(g, f'EXP017_ASSET_MANIFEST_SHA256 = "{old_sha}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{fx_sha}"', "fixture manifest sha")
    ast.parse(g)
    cells[guard_i]["source"] = g
    receipt_i = next(i for i, c in enumerate(cells) if c["cell_type"] == "code" and "validate the final output, write the machine-readable receipt" in "".join(c["source"]))
    ast.parse(PROBE_CELL)
    cells.insert(receipt_i, {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": PROBE_CELL})
    h = "".join(cells[0]["source"])
    cells[0]["source"] = ("# EXP025 NOH probe: EXP024's B0 notebook (public .463) whose final lists are kept only for molecules without an [M+H]+ spectrum (placeholder `C` elsewhere)\n\n"
                          "Everything below is the packaged B0 notebook; deviations: the fast-path guard's arm constants, one post-processing cell before the receipt. Its public score is the credit B0 earns on "
                          "molecules without an [M+H]+ spectrum.\n\n---\n" + h)
    folder = out / "kaggle"
    folder.mkdir(exist_ok=True)
    nb_path = folder / f"exp025_{SLUG}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((B0_FINAL / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{OWNER}/exp025-{SLUG}".replace("nohp", "noh-probe"), "title": "EXP025 NOH probe", "code_file": nb_path.name})
    meta["dataset_sources"] = [d for d in meta["dataset_sources"] if "exp024-fixture-b0" not in d] + [f"{OWNER}/exp025-fixture-{SLUG}"]
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    record = {"arm": ARM, "base": "B0 (exp024-b0 v1)", "b0_notebook_sha256": rec0["notebook_sha256"], "notebook": str(nb_path), "notebook_sha256": digest(nb_path),
              "kernel": meta["id"], "fixture_dataset": f"{OWNER}/exp025-fixture-{SLUG}", "fixture_manifest_sha256": fx_sha, "fixture_file_sha256": manifest["files"][f"fixture_{ARM}.csv"]["sha256"],
              "visible_molecules": int(len(fixture)), "visible_masked": int((fixture.smiles == PLACEHOLDER).sum()), "dataset_sources": meta["dataset_sources"], "cells": len(cells)}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
