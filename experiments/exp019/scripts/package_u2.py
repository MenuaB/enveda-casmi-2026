"""EXP019: package the candidate R+U2 (R plus the gated, deeper PubChem channel) for Kaggle's fast path.

R+U2 = R (G1 minus the library gate; package_r.py) + U2:
  cell 11  the PubChem-only channel runs at K = 200 (CASMI_PC_K, exactly as EXP018's G2 did) and every later stage keeps seeing the pipeline's own first 25
           (PC_DEEP keeps the deep list). On SHADOW the K=50 run's first 25 equal the K=25 run's, SMILES and scores, in 1,200/1,200 molecules.
  cell 18  (after the Mirror stage, before the re-rank loop) STAGE1: per-spectrum GLACIER + Mirror scores of base top-25, the channel's 25 and its deep tail for molecules
           with lib_max < 0.9, routed per spectrum -> U2_FWD. Fail-open: any failure or an incomplete runner leaves R's lists unchanged.
  cell 20  HOOK: applied to every molecule's stage-2 list before it is written.
Source blocks live in u2_notebook_blocks.py and are unit-tested against the replay (tests/test_u2_blocks.py: routing and hook identical on BENCH).

    package_u2.py bootstrap --visible-csv PLACEHOLDER.csv --out DIR
    package_u2.py final     --visible-csv RU2_VISIBLE.csv  --out DIR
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
import build_g_notebooks as B  # noqa: E402
import package_r as PR  # noqa: E402
import u2_notebook_blocks as NB  # noqa: E402

ARM = "RU2"
PC_K = 200


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def patch_cell11(text: str) -> str:
    """K = int(os.environ.get('CASMI_PC_K', 25)) in the embedded probe core, K=200 in the runner's environment, PC_DEEP kept and PC truncated to 25."""
    wrapped = text.startswith(B.WRAP)
    body = B.unwrap(text)[0] if wrapped else text
    tree = ast.parse(body)
    core_node = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CORE")
    core = B.replace_once(core_node.value.value, "\nK = 25\n", "\nK = int(os.environ.get('CASMI_PC_K', 25))\n", "CORE K")
    lines = body.splitlines(keepends=True)
    lines[core_node.lineno - 1] = f"CORE = {core!r}\n"
    for k in range(core_node.lineno, core_node.end_lineno):
        lines[k] = ""
    body = "".join(lines)
    body = B.replace_once(
        body, "capture_output=True, text=True, timeout=4 * 3600)\nprint(rr.stdout[-5000:]); print(rr.stderr[-5000:])\nif rr.returncode != 0 or not os.path.exists('/kaggle/working/pc_lists.json')",
        "capture_output=True, text=True, timeout=4 * 3600,\n"
        f"                    env=dict(os.environ, CASMI_PC_K='{PC_K}'))   # EXP019 U2: the channel's ranks 26-200 are the deep tail\n"
        "print(rr.stdout[-5000:]); print(rr.stderr[-5000:])\nif rr.returncode != 0 or not os.path.exists('/kaggle/working/pc_lists.json')", "cell11 runner env")
    deep_new = ("PC_DEEP = {}\n"
                "for _m, _p in PC.items():          # EXP019 U2 reads the deep list; every later stage sees the first 25, as before\n"
                "    PC_DEEP[str(_m)] = dict(pc=list(_p['pc']), pc_fz=list(_p['pc_fz']), pc_keys=list(_p['pc_keys']))\n"
                "    for _k in ('pc', 'pc_fz', 'pc_keys'):\n"
                "        _p[_k] = _p[_k][:25]\n")
    body = B.replace_once(body, "_pc_missing = sorted(set(map(str, EXP012_EXPECTED_IDS)) - set(PC))\n", deep_new + "_pc_missing = sorted(set(map(str, EXP012_EXPECTED_IDS)) - set(PC))\n", "cell11 deep list")
    ast.parse(body)
    return B.rewrap(body, True) if wrapped else body


def package(visible_csv: Path, source_note: str, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    fused = out / "_fused.ipynb"
    fuse_record = B.apply_fusion_settings(B.F3_FINAL, fused, PR.G1_SETTINGS)
    nb = json.loads(fused.read_text())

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

    sub_cell(2, [(PR.LIB_TAU_OLD, PR.LIB_TAU_NEW)])
    nb["cells"][11]["source"] = patch_cell11("".join(nb["cells"][11]["source"]))
    # ---- cell 18: U2 blocks after the Mirror health check
    anchor18 = "    _require_forward_health('mirror', '/kaggle/working/mirror_work/gl_out.json.meta.json', GL_SCORES, gl_items)\n"
    u2_blocks = textwrap.indent(NB.HELPERS, "    ") + textwrap.indent(NB.HOOK, "    ") + NB.STAGE1
    sub_cell(18, [(anchor18, anchor18 + u2_blocks)])
    # ---- cell 20: the hook on every stage-2 list
    old20 = "        if not final: final = ['CCO']\n        rows.append((mid, ';'.join(final[:25])))\n"
    new20 = ("        if not final: final = ['CCO']\n"
             "        if U2_FWD:                      # EXP019 U2 (fail-open: any error leaves R's list)\n"
             "            try:\n"
             "                final = _u2_apply(mid, list(final[:25]))\n"
             "            except Exception as _u2_apply_error:\n"
             "                U2_STATS['errors'] = U2_STATS.get('errors', 0) + 1\n"
             "        rows.append((mid, ';'.join(final[:25])))\n")
    sub_cell(20, [(old20, new20)])
    sub_cell(5, [('EXP017_ARM = "F3"', f'EXP017_ARM = "{ARM}"'), ("'fixture_F3.csv'", f"'{fixture_file}'"), ("'**/exp017-fixture-f3'", f"'**/{dataset_name}'")],
             [(r'EXP017_ASSET_MANIFEST_SHA256 = "[0-9a-f]{64}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{manifest_sha}"')])
    sub_cell(24, [("'arm': 'F3'", f"'arm': '{ARM}'"), ("'submission_F3.csv'", f"'submission_{ARM}.csv'"),
                  ("json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)",
                   "_receipt['exp019'] = {'arm': '%s', 'g_settings': globals().get('G'), 'lib_tau': LIB_TAU, 'u2': {'rule': U2_RULE, 'stats': U2_STATS, 'forward': U2_RECEIPT}}\n"
                   "    json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)" % ARM)])
    head = "".join(nb["cells"][0]["source"]) if nb["cells"][0]["cell_type"] == "markdown" else ""
    nb["cells"][0]["source"] = (f"# EXP019 {ARM}: R (G1 minus the library gate) + U2 (gated deeper PubChem channel, rule {json.dumps(NB.RULE)})\n\n---\n\n" + head)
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
    if set(changed) != {0, 2, 5, 11, 18, 20, 22, 24}:
        raise RuntimeError(f"unexpected cells changed vs F3 final: {changed}")
    fused.unlink()
    record = {"arm": ARM, "settings": PR.G1_SETTINGS, "lib_tau": 1e9, "u2_rule": NB.RULE, "pc_k": PC_K, "notebook": str(nb_path), "notebook_sha256": B.digest(nb_path),
              "kernel_metadata_sha256": B.digest(folder / "kernel-metadata.json"), "kernel": meta["id"], "fixture_dataset": f"menoobedrosian/{dataset_name}",
              "fixture_manifest_sha256": manifest_sha, "fixture_file_sha256": manifest["files"][fixture_file]["sha256"], "changed_cells_vs_f3_final": changed,
              "u2_blocks_sha256": {"helpers": sha(NB.HELPERS), "hook": sha(NB.HOOK), "stage1": sha(NB.STAGE1)}, "fusion_patch": fuse_record, "base_f3_sha256": B.F3_SHA,
              "dataset_sources": sources, "fixture_dir": str(fixture_dir), "source_note": source_note}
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
