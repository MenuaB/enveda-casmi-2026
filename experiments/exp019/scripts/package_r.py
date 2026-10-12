"""EXP019: package the candidate R (G1 minus the library gate) for Kaggle's fast path.

R = EXP018 G1 (EXP017 F3 + window 80 + ICEBERG fallback + metric fusion + safe tail) with ONE scientific change: the library gate is removed (LIB_TAU 0.9 -> 1e9).
In the notebook LIB_TAU gates two things, and both follow the replay's `lib_tau` exactly: (cell 18) which PubChem lists get the ICEBERG / forward-model re-rank,
and (cell 20) whether the gated PubChem merge (with V18's promotion) runs for a molecule whose library match is >= .9.

    package_r.py bootstrap --visible-csv PLACEHOLDER.csv --out DIR    notebook + bootstrap fixture (the notebook's visible output replaces it)
    package_r.py final     --visible-csv R_VISIBLE.csv    --out DIR    the real fixture: the notebook that runs on Kaggle

Cell-for-cell, the notebook differs from F3's final notebook in exactly cells {0 (header), 2 (LIB_TAU), 5 (fixture guard constants), 22 (G fusion settings),
24 (receipt arm)}; asserted. The packaging machinery is EXP018's `build_g_notebooks.py` (imported unchanged).
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp018/scripts"))
import build_g_notebooks as B  # noqa: E402

D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
G1_SETTINGS = {"window": 80, "ice_fallback": True, "metric_fusion": True, "safe_tail": True}
ARM = "R"
LIB_TAU_OLD = "LIB_TAU, REL_TH = 0.9, 600.0"
LIB_TAU_NEW = "LIB_TAU, REL_TH = 1e9, 600.0   # EXP019 R: the library gate is removed (replay `lib_tau` = 1e9)"


def package(visible_csv: Path, source_note: str, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    fused = out / "_fused.ipynb"
    fuse_record = B.apply_fusion_settings(B.F3_FINAL, fused, G1_SETTINGS)
    nb = json.loads(fused.read_text())

    # ---- fixture dataset ------------------------------------------------------------------------------------------------------------
    fixture_dir = out / f"fixture_{ARM.lower()}"
    fixture_dir.mkdir(exist_ok=True)
    fixture_file = f"fixture_{ARM}.csv"
    shutil.copyfile(visible_csv, fixture_dir / fixture_file)
    manifest = {"arm": ARM, "schema": "exp017-fixture-v1", "source_run": source_note,
                "files": {fixture_file: {"bytes": (fixture_dir / fixture_file).stat().st_size, "sha256": B.digest(fixture_dir / fixture_file)}}}
    (fixture_dir / "FIXTURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    dataset_name = f"exp019-fixture-{ARM.lower()}"
    (fixture_dir / "dataset-metadata.json").write_text(json.dumps({
        "title": f"EXP019 fixture {ARM}", "id": f"menoobedrosian/{dataset_name}", "licenses": [{"name": "other"}],
        "description": f"Private EXP019 {ARM} visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
    manifest_sha = B.digest(fixture_dir / "FIXTURE_MANIFEST.json")

    def sub_cell(index: int, pairs: list, regexes: list = ()) -> None:
        text = "".join(nb["cells"][index]["source"])
        for old, new in pairs:
            text = B.replace_once(text, old, new, f"cell {index}: {old[:50]}")
        for pattern, new in regexes:
            text, n = re.subn(pattern, new, text)
            if n != 1:
                raise RuntimeError(f"cell {index}: regex {pattern!r} matched {n} times")
        ast.parse(B.unwrap(text)[0])
        nb["cells"][index]["source"] = text

    sub_cell(2, [(LIB_TAU_OLD, LIB_TAU_NEW)])
    sub_cell(5, [('EXP017_ARM = "F3"', f'EXP017_ARM = "{ARM}"'), ("'fixture_F3.csv'", f"'{fixture_file}'"), ("'**/exp017-fixture-f3'", f"'**/{dataset_name}'")],
             [(r'EXP017_ASSET_MANIFEST_SHA256 = "[0-9a-f]{64}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{manifest_sha}"')])
    sub_cell(24, [("'arm': 'F3'", f"'arm': '{ARM}'"), ("'submission_F3.csv'", f"'submission_{ARM}.csv'"),
                  ("json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)",
                   "_receipt['exp019'] = {'arm': '%s', 'g_settings': globals().get('G'), 'lib_tau': LIB_TAU}\n    json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)" % ARM)])
    head = "".join(nb["cells"][0]["source"]) if nb["cells"][0]["cell_type"] == "markdown" else ""
    nb["cells"][0]["source"] = (f"# EXP019 {ARM}: EXP018 G1 minus the library gate (LIB_TAU 0.9 -> 1e9); final-fusion settings {json.dumps(G1_SETTINGS)}\n\n---\n\n" + head)
    folder = out / "kaggle"
    folder.mkdir(exist_ok=True)
    nb_path = folder / f"exp019_{ARM.lower()}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = B._read_json(B.F3_FINAL.with_name("kernel-metadata.json"))
    sources = [s for s in meta["dataset_sources"] if s != "menoobedrosian/exp017-fixture-f3"] + [f"menoobedrosian/{dataset_name}"]
    meta.update({"id": f"menoobedrosian/exp019-{ARM.lower()}", "title": f"EXP019 {ARM}", "code_file": nb_path.name, "dataset_sources": sources})
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")

    base = json.loads(B.F3_FINAL.read_text())
    changed = [i for i, (x, y) in enumerate(zip(base["cells"], nb["cells"])) if "".join(x["source"]) != "".join(y["source"])]
    if set(changed) != {0, 2, 5, 22, 24}:
        raise RuntimeError(f"unexpected cells changed vs F3 final: {changed}")
    # and against the packaged G1: only the lib gate and the arm/fixture constants differ
    g1 = json.loads((B.D18 / "package/g1/kaggle/exp018_g1.ipynb").read_text())
    vs_g1 = [i for i, (x, y) in enumerate(zip(g1["cells"], nb["cells"])) if "".join(x["source"]) != "".join(y["source"])]
    (fused).unlink()
    record = {"arm": ARM, "settings": G1_SETTINGS, "lib_tau": 1e9, "notebook": str(nb_path), "notebook_sha256": B.digest(nb_path),
              "kernel_metadata_sha256": B.digest(folder / "kernel-metadata.json"), "kernel": meta["id"], "fixture_dataset": f"menoobedrosian/{dataset_name}",
              "fixture_manifest_sha256": manifest_sha, "fixture_file_sha256": manifest["files"][fixture_file]["sha256"], "changed_cells_vs_f3_final": changed,
              "changed_cells_vs_packaged_g1": vs_g1, "fusion_patch": fuse_record, "base_f3_sha256": B.F3_SHA, "dataset_sources": sources, "fixture_dir": str(fixture_dir),
              "source_note": source_note}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("bootstrap", "final"))
    ap.add_argument("--visible-csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    rec = package(a.visible_csv, a.note or ("placeholder fixture (bootstrap)" if a.mode == "bootstrap" else "visible output of the bootstrap notebook"), a.out)
    print(json.dumps({k: v for k, v in rec.items() if k not in ("fusion_patch", "dataset_sources")}, indent=2))


if __name__ == "__main__":
    main()
