"""EXP031 - fast hidden readings (user order 2026-11-17: use the five daily submissions on fast, simple ideas; the hidden set judges an idea, no local proxy gate).

One variant = the N1b notebook (EXP030 package n1b, public .492) with declared text edits in named cells and / or the EXP030 reranker stage (build_r1.py) with a
chosen `use`. Mounts, fixture dataset (exp030-fixture-n1b), guard, fast-path switch and arm label are N1b's, byte for byte, so the checks that protect a submission
slot (48-molecule replay, fast-path proof) run on every variant with N1b's inputs.

    variants.py --list
    variants.py --name ov70      -> CASMI_Experiment_031/package/ov70/{kaggle/exp031_ov70.ipynb, kaggle/kernel-metadata.json, package_record.json}
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp025/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp030/scripts"))
import build_a0 as A      # noqa: E402
import build_r1 as BR     # noqa: E402

D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
BASE = D30 / "package/n1b"
R1_MODEL = D30 / "r1_train/model.json"
FLAG = A.FLAG

# cell markers (a substring that exactly one code cell holds)
NET = "def _n1c(work='/kaggle/working', inp='/kaggle/input', LAM=0.35, TAU=0.6):"
OVL = "def _apex_extlib_overlay(work='/kaggle/working', inp='/kaggle/input'):"

OV3_HELPER_OLD = "        LIB_TAU = 0.90      # Protect queries already strong in pipeline library\n"
OV3_HELPER_NEW = OV3_HELPER_OLD + """        _ov3_k14 = {}
        def _ov3_key(s):   # EXP031 OV3: InChIKey14 of a SMILES (the string itself when RDKit cannot read it)
            if s not in _ov3_k14:
                try:
                    from rdkit import Chem as _C3
                    _m3 = _C3.MolFromSmiles(s)
                    _k3 = _C3.MolToInchiKey(_m3)[:14] if _m3 is not None else ''
                    _ov3_k14[s] = _k3 if _k3 else s
                except Exception:
                    _ov3_k14[s] = s
            return _ov3_k14[s]
"""
OV3_INIT_OLD = "                best_match = (0.0, 0, None)  # (cosine, n_peaks, smi)\n"
OV3_INIT_NEW = OV3_INIT_OLD + "                _ov3 = {}   # EXP031 OV3: best cosine per library structure that passes TAU and K_PEAKS\n"
OV3_LOOP_OLD = "                            best_match = (cos, n_matched, ref[5])\n"
OV3_LOOP_NEW = OV3_LOOP_OLD + ("                        if n_matched >= K_PEAKS and cos >= TAU and cos > _ov3.get(ref[5], 0.0):\n"
                               "                            _ov3[ref[5]] = cos   # EXP031 OV3\n")
OV3_PROMO_OLD = ("                        new_smis = ([match_smi] + smis)[:25]\n"
                 "                        promoted_count += 1\n")
OV3_PROMO_NEW = OV3_PROMO_OLD + """                    # EXP031 OV3: the next two library structures (cosine >= TAU, >= K_PEAKS peaks, distinct by InChIKey14) take ranks 2 and 3
                    _seen3 = {_ov3_key(match_smi)}; _extra3 = []
                    for _s3, _c3 in sorted(_ov3.items(), key=lambda kv: -kv[1]):
                        _k3 = _ov3_key(_s3)
                        if _k3 in _seen3:
                            continue
                        _seen3.add(_k3); _extra3.append(_s3)
                        if len(_extra3) == 2:
                            break
                    if _extra3:
                        _ek3 = {_ov3_key(s) for s in _extra3}
                        new_smis = ([new_smis[0]] + _extra3 + [s for s in new_smis[1:] if _ov3_key(s) not in _ek3])[:25]
                        EXP029_OVERLAY_COUNTS['ov3_molecules'] = EXP029_OVERLAY_COUNTS.get('ov3_molecules', 0) + 1
                        EXP029_OVERLAY_COUNTS['ov3_inserted'] = EXP029_OVERLAY_COUNTS.get('ov3_inserted', 0) + len(_extra3)
"""

VARIANTS: dict[str, dict] = {
    "r1": {"note": "the EXP030 reranker exactly as fitted (logit on the chain's evidence columns; score alone, everywhere, 25 + outsiders), before the library overlay",
           "r1_use": {"alpha": None, "gate": None, "scope": "25+out"}, "edits": []},
    "r1s": {"note": "the EXP030 reranker blended with the chain's order: z(-log position) + 1.0 * z(score), everywhere, 25 + outsiders",
            "r1_use": {"alpha": 1.0, "gate": None, "scope": "25+out"}, "edits": []},
    "ov70": {"note": "external-library overlay: minimum cosine for a rank-1 promotion 0.80 -> 0.70",
             "edits": [(OVL, "TAU = 0.80          # Minimum cosine similarity for direct Rank-1 hit",
                        "TAU = 0.70          # EXP031 OV70: 0.80 -> 0.70 (minimum cosine similarity for a direct rank-1 hit)")]},
    "ov3": {"note": "external-library overlay: after the best library structure takes rank 1, the next two distinct library structures (same thresholds) take ranks 2 and 3",
            "edits": [(OVL, OV3_HELPER_OLD, OV3_HELPER_NEW), (OVL, OV3_INIT_OLD, OV3_INIT_NEW), (OVL, OV3_LOOP_OLD, OV3_LOOP_NEW), (OVL, OV3_PROMO_OLD, OV3_PROMO_NEW)]},
    "nt5": {"note": "network cell: edge threshold (modified cosine) 0.6 -> 0.5, LAM stays 0.35",
            "edits": [(NET, "LAM=0.35, TAU=0.6):", "LAM=0.35, TAU=0.5):")]},
}


def find_cell(cells: list, marker: str) -> int:
    hit = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and marker in A.src(c)]
    if len(hit) != 1:
        raise RuntimeError(f"marker matches {len(hit)} cells: {marker[:70]!r}")
    return hit[0]


def build(name: str) -> dict:
    v = VARIANTS[name]
    out = D31 / "package" / name
    if out.exists():
        raise SystemExit(f"refusing existing output {out}")
    rec0 = json.loads((BASE / "package_record.json").read_text())
    base_nb = Path(rec0["notebook"])
    assert A.digest(base_nb) == rec0["notebook_sha256"]
    base_cells = json.loads(base_nb.read_text())["cells"]
    r1 = None
    if v.get("r1_use") is not None:
        shipped = json.loads(R1_MODEL.read_text())
        model = dict(shipped["model"])
        model["use"] = v["r1_use"]
        body = json.dumps(model, sort_keys=True, separators=(",", ":"), default=float)
        msha = hashlib.sha256(body.encode()).hexdigest()
        tmp = D31 / "package" / f".{name}_model.json"
        tmp.write_text(json.dumps({"model": model, "sha256": msha}))
        rec_r1 = BR.build("n1b", tmp, out)
        tmp.unlink()
        old = Path(rec_r1["notebook"])
        nb = json.loads(old.read_text())
        old.unlink()
        r1 = {"model_sha256": msha, "fitted_model_sha256": shipped["sha256"], "use": v["r1_use"], "kind": model["kind"], "cell_index": rec_r1["r1_cell_index"],
              "receipt_cell_index": rec_r1["receipt_cell_index"]}
    else:
        (out / "kaggle").mkdir(parents=True)
        nb = json.loads(base_nb.read_text())
    cells = nb["cells"]
    edited = []
    for marker, old_s, new_s in v["edits"]:
        i = find_cell(cells, marker)
        t = A.replace_once(A.src(cells[i]), old_s, new_s, f"{name} edit in cell {i}")
        assert t.startswith(f"if not {FLAG}:\n"), "an edited cell must stay under the fast-path switch"
        cells[i] = A.code_cell(t)
        edited.append({"cell": i, "old_sha256": hashlib.sha256(old_s.encode()).hexdigest()[:16], "new": new_s if len(new_s) < 400 else new_s[:400] + " ..."})
    assert cells[0]["cell_type"] == "markdown"
    cells[0] = A.md_cell(f"# EXP031 {name.upper()}: N1b (EXP030: the public network chain on our packaging, public .492) with one change\n\n"
                         f"Change: {v['note']}. Base notebook sha256 `{rec0['notebook_sha256']}`; every other cell is the base's. A fast hidden reading "
                         "(EXP031); credits are in the cells below, unchanged.\n\n---\n")
    nb["cells"] = cells
    p = out / "kaggle" / f"exp031_{name}.ipynb"
    p.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((BASE / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{A.OWNER}/exp031-{name}", "title": f"EXP031 {name.upper()}", "code_file": p.name})
    (out / "kaggle/kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    # declared difference against the base: the header, the edited cells, and (R1) one inserted cell + the receipt cell
    inserted = [r1["cell_index"]] if r1 else []
    rest = [c for i, c in enumerate(cells) if i not in inserted]
    assert len(rest) == len(base_cells)
    differing = [i for i, (a, b) in enumerate(zip(rest, base_cells)) if a != b]
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    rec = dict(rec0)
    rec.update({"experiment": "EXP031", "name": name, "note": v["note"], "base": "n1b", "base_notebook": str(base_nb), "base_notebook_sha256": rec0["notebook_sha256"],
                "notebook": str(p), "notebook_sha256": A.digest(p), "kernel": meta["id"], "kernel_metadata_sha256": A.digest(out / "kaggle/kernel-metadata.json"),
                "cells": len(cells), "edits": edited, "r1": r1, "inserted_cells": inserted, "cells_differing_from_base_after_removing_inserted": differing,
                "code_commit": commit})
    (out / "package_record.json").write_text(json.dumps(rec, indent=2, sort_keys=True, default=str) + "\n")
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", choices=sorted(VARIANTS))
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list or not a.name:
        for k, v in VARIANTS.items():
            print(f"{k:6s} {v['note']}")
        return
    rec = build(a.name)
    print(json.dumps({k: rec[k] for k in ("name", "note", "notebook", "notebook_sha256", "kernel", "cells", "edits", "r1", "inserted_cells",
                                          "cells_differing_from_base_after_removing_inserted")}, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
