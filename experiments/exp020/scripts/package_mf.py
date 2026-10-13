"""EXP020: package a Mirror-first candidate (R + the Mirror-first third engine) for Kaggle's fast path.

    MF = R (EXP019: G1 minus the library gate, package_r.py) + M1 (stage/mf_stage.py) + the Mirror-first list as a third reciprocal-rank engine.
Settings (frozen on half T) come from stage/notebook_blocks.py::SETTINGS and can be overridden per variant on the command line (--set key=value). Cell by cell the notebook differs from F3's final
notebook in {0 header, 2 LIB_TAU, 5 fixture guard constants, 18 M1 + forward-model superset, 22 fusion settings + third engine, 24 receipt}; asserted.

    package_mf.py bootstrap --arm MF1 --visible-csv R_VISIBLE.csv --out DIR [--set MF_W3=1.5 --set MF_LIB_TAU=0.7]
    package_mf.py final     --arm MF1 --visible-csv VISIBLE.csv   --out DIR
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import shutil
import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp018/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "experiments/exp020/stage"))
sys.path.insert(0, str(REPO / "experiments/exp019/scripts"))
import build_g_notebooks as B  # noqa: E402
import package_r as PR  # noqa: E402
import notebook_blocks as NB  # noqa: E402

D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
STAGE_SRC = REPO / "experiments/exp020/stage/mf_stage.py"
FORMULA_MODEL = REPO / "experiments/exp020/manifests/formula_score_T.json"
UNIVERSE_DS = D20 / "kaggle/exp020-universe-v1"
RUNNER_DS = D20 / "mirror_pkg/exp020-mirror-v2"
ANCHOR_ICE = "        cands = {m: c for m, c in cands.items() if c}\n        items = ice_fuse.build_ice_input(te, cands)\n"
ANCHOR_M1 = "    print('EXP013 forward dependency', EXP013_FORWARD_SITE_REPAIR)\n"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def settings_block(s: dict) -> str:
    return "".join(f"    SETTINGS_{k.upper()} = {v!r}\n" for k, v in s.items() if k not in ("MF_W3", "MF_K", "MF_LIB_TAU")) + \
           "".join(f"    SETTINGS_{k} = {s[k]!r}\n" for k in ("MF_W3", "MF_K", "MF_LIB_TAU"))


def package(arm: str, visible_csv: Path, source_note: str, out: Path, settings: dict) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    fused = out / "_fused.ipynb"
    fuse_record = B.apply_fusion_settings(B.F3_FINAL, fused, PR.G1_SETTINGS)
    nb = json.loads(fused.read_text())

    fixture_dir = out / f"fixture_{arm.lower()}"
    fixture_dir.mkdir(exist_ok=True)
    fixture_file = f"fixture_{arm}.csv"
    shutil.copyfile(visible_csv, fixture_dir / fixture_file)
    manifest = {"arm": arm, "schema": "exp017-fixture-v1", "source_run": source_note,
                "files": {fixture_file: {"bytes": (fixture_dir / fixture_file).stat().st_size, "sha256": B.digest(fixture_dir / fixture_file)}}}
    (fixture_dir / "FIXTURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    dataset_name = f"exp020-fixture-{arm.lower()}"
    (fixture_dir / "dataset-metadata.json").write_text(json.dumps({
        "title": f"EXP020 fixture {arm}", "id": f"menoobedrosian/{dataset_name}", "subtitle": f"Private EXP020 {arm} visible fixture (fast commit)", "licenses": [{"name": "other"}],
        "description": f"Private EXP020 {arm} visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."}, indent=2) + "\n")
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

    stage_src = STAGE_SRC.read_text()
    formula_model = json.dumps(json.loads(FORMULA_MODEL.read_text()) | {"cv": None}, sort_keys=True)   # weights only (CV tables stay in the repo)
    consts = (f"    MF_STAGE_SRC = {stage_src!r}\n    MF_STAGE_SHA256 = {sha(stage_src)!r}\n    MF_FORMULA_MODEL = {formula_model!r}\n"
              f"    MF_UNIVERSE_MANIFEST_SHA256 = {B.digest(UNIVERSE_DS / 'MANIFEST.json')!r}\n    MF_RUNNER_MANIFEST_SHA256 = {B.digest(RUNNER_DS / 'MANIFEST.json')!r}\n")
    m1 = consts + settings_block(settings) + NB.M1_BLOCK
    sub_cell(2, [(PR.LIB_TAU_OLD, PR.LIB_TAU_NEW)])
    sub_cell(5, [('EXP017_ARM = "F3"', f'EXP017_ARM = "{arm}"'), ("'fixture_F3.csv'", f"'{fixture_file}'"), ("'**/exp017-fixture-f3'", f"'**/{dataset_name}'")],
             [(r'EXP017_ASSET_MANIFEST_SHA256 = "[0-9a-f]{64}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{manifest_sha}"')])
    sub_cell(18, [(ANCHOR_M1, ANCHOR_M1 + m1), (ANCHOR_ICE, NB.ICE_CANDS_BLOCK + ANCHOR_ICE)])
    sub_cell(22, [(NB.FUSION_OLD_FN, NB.FUSION_NEW_FN), (NB.FUSION_OLD_CALL, NB.FUSION_NEW_CALL)])
    sub_cell(24, [("'arm': 'F3'", f"'arm': '{arm}'"), ("'submission_F3.csv'", f"'submission_{arm}.csv'"),
                  ("json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)",
                   "_receipt['exp019'] = {'arm': '%s', 'g_settings': globals().get('G'), 'lib_tau': LIB_TAU}\n" % arm + NB.RECEIPT_NEW.split("\n", 1)[1].replace("ARM_NAME", "EXP017_ARM") +
                   "    json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)")])
    head = "".join(nb["cells"][0]["source"]) if nb["cells"][0]["cell_type"] == "markdown" else ""
    nb["cells"][0]["source"] = (f"# EXP020 {arm}: R (EXP018 G1 minus the library gate) + Mirror-first candidates as a third fusion engine; settings {json.dumps(settings)}\n\n---\n\n" + head)
    folder = out / "kaggle"
    folder.mkdir(exist_ok=True)
    nb_path = folder / f"exp020_{arm.lower()}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = B._read_json(B.F3_FINAL.with_name("kernel-metadata.json"))
    sources = [s for s in meta["dataset_sources"] if s != "menoobedrosian/exp017-fixture-f3"] + ["menoobedrosian/exp020-universe-v1", "menoobedrosian/exp020-mirror-v2", f"menoobedrosian/{dataset_name}"]
    meta.update({"id": f"menoobedrosian/exp020-{arm.lower()}", "title": f"EXP020 {arm}", "code_file": nb_path.name, "dataset_sources": sources})
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")

    base = json.loads(B.F3_FINAL.read_text())
    changed = [i for i, (x, y) in enumerate(zip(base["cells"], nb["cells"])) if "".join(x["source"]) != "".join(y["source"])]
    if set(changed) != {0, 2, 5, 18, 22, 24}:
        raise RuntimeError(f"unexpected cells changed vs F3 final: {changed}")
    fused.unlink()
    record = {"arm": arm, "settings": settings, "g_settings": PR.G1_SETTINGS, "lib_tau": 1e9, "notebook": str(nb_path), "notebook_sha256": B.digest(nb_path),
              "kernel_metadata_sha256": B.digest(folder / "kernel-metadata.json"), "kernel": meta["id"], "fixture_dataset": f"menoobedrosian/{dataset_name}", "fixture_manifest_sha256": manifest_sha,
              "fixture_file_sha256": manifest["files"][fixture_file]["sha256"], "changed_cells_vs_f3_final": changed, "stage_sha256": sha(stage_src), "formula_model_sha256": sha(formula_model),
              "universe_manifest_sha256": B.digest(UNIVERSE_DS / "MANIFEST.json"), "runner_manifest_sha256": B.digest(RUNNER_DS / "MANIFEST.json"), "fusion_patch": fuse_record,
              "base_f3_sha256": B.F3_SHA, "dataset_sources": sources, "fixture_dir": str(fixture_dir), "source_note": source_note}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("bootstrap", "final"))
    ap.add_argument("--arm", required=True)
    ap.add_argument("--visible-csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--set", action="append", default=[], help="key=value overrides of SETTINGS (python literals)")
    a = ap.parse_args()
    settings = dict(NB.SETTINGS)
    for kv in a.set:
        k, v = kv.split("=", 1)
        settings[k] = ast.literal_eval(v)
    rec = package(a.arm, a.visible_csv, a.note or ("placeholder fixture (bootstrap)" if a.mode == "bootstrap" else "visible output"), a.out, settings)
    print(json.dumps({k: v for k, v in rec.items() if k not in ("fusion_patch", "dataset_sources")}, indent=2))


if __name__ == "__main__":
    main()
