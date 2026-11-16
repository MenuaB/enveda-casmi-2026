"""EXP030 Part B: build N1 / N1b = F0 (EXP029, experiments/exp029/scripts/build_f0.py, unchanged) + the public N-1c cell at the source's position + receipt D10.

Source of the new cell (untrusted, read as data, hash-pinned): alexchilton/casmi26-lb-0-488-peaks-to-structures-network, pinned 2026-11-15, notebook sha256 9bc6431e...;
its 17 code cells are F0's source's 16 cells byte for byte plus N-1c (cell sha256 b6c76c01...), placed after the v8 rank-1 rule and before the extlib overlay. Same ten
datasets, same docker image. The cell text enters N1 verbatim; the constants are the source's (LAM .25, TAU .6, 6 matched peaks, top 120 peaks, top-5 neighbour candidates, w^4).

    N1   LAM .25 (the source)
    N1b  LAM .35 and nothing else (the one-line edit of mathleteutd's '.492' page)

Deviations on top of F0's D1-D9, all packaging:
  D10  receipt for the network stage: three anchored lines in the cell record molecules, with spectra, with neighbours, edges, changed lists, rank-1 changes, seconds and
       the exception text (if any) into EXP030_N1C; a cell after it writes exp030_n1c_receipt.json beside the other stage receipts and the final receipt carries it. The
       cell's own rule stands: on an exception the submission is left as it was (no fail-closed here: the plan keeps the source's behaviour).
  Names: arm, fixture dataset (exp030-fixture-<arm>), kernel id (exp030-<arm>), experiment label EXP030 in the guard and final receipts.

    build_n1.py --visible-csv sample_submission.csv --out DIR --arm N1|N1B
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
sys.path.insert(0, str(REPO / "experiments/exp029/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_f0 as B  # noqa: E402
import n1c_audited as NA  # noqa: E402

A = B.A
D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
SRC_488 = D30 / "sources/alexchilton__casmi26-lb-0-488-peaks-to-structures-network/casmi26-lb-0-488-peaks-to-structures-network.ipynb"
SRC_488_SHA = "9bc6431ef5062876e973b7b7bbcd106ccc4cfaadeea01e3924c42ead8a03d95f"
SOURCE_488 = "alexchilton/casmi26-lb-0-488-peaks-to-structures-network"
F0_NOTEBOOK = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/package/f0/kaggle/exp029_f0.ipynb")
F0_NOTEBOOK_SHA = "24998e46a3d10fa5d6411a300dea435fc082f5195e94ff7a543346c5a3e652b9"
LAMS = {"N1": 0.25, "N1B": 0.35}
FLAG = A.FLAG

# --- D10 anchors inside the cell -------------------------------------------------------------------------------------------------------
PRINT_LINE = "    print(f'[n1c] molecules {len(L)}, with spectra {len(K)}, with neighbors {len(E)}, edges {sum(len(v) for v in E.values()) // 2}, changed lists {nch}, top1 changed {nt1}, {time.time() - t0:.0f}s', flush=True)\n"
PRINT_NEW = PRINT_LINE + ("    EXP030_N1C.update({'status': 'ran', 'LAM': LAM, 'TAU': TAU, 'molecules': len(L), 'with_spectra': len(K), 'with_neighbors': len(E), "
                          "'edges': sum(len(v) for v in E.values()) // 2, 'changed_lists': nch, 'top1_changed': nt1, 'seconds': round(time.time() - t0, 1)})   # EXP030 D10 receipt\n")
EXC_LINE = "    import traceback; traceback.print_exc(); print('[n1c] FAILED -> submission unchanged', flush=True)\n"
EXC_NEW = EXC_LINE + "    EXP030_N1C.update({'status': 'exception', 'exception': traceback.format_exc()[-3000:]})   # EXP030 D10 receipt\n"
DEF_25 = "def _n1c(work='/kaggle/working', inp='/kaggle/input', LAM=0.25, TAU=0.6):\n"
DEF_35 = "def _n1c(work='/kaggle/working', inp='/kaggle/input', LAM=0.35, TAU=0.6):   # EXP030 N1b: LAM 0.25 -> 0.35, the one-line edit of the '.492' page; nothing else\n"
HEAD = ("EXP030_N1C = {'status': 'not run', 'source': " + repr(SOURCE_488) + ", 'cell_sha256': " + repr(NA.N1C_CELL_SHA256) + "}   "
        "# EXP030 D10: filled inside the cell below (status stays 'not run' when it returns early)\n")

D10_CELL = """# EXP030 D10: network-stage receipt, written beside the other stage receipts. The cell's own rule stands: on an exception the list was left as it was.
EXP030_N1C['submission_before_sha256'] = _sha256(ROOT / 'submission_pre_n1c.csv') if (ROOT / 'submission_pre_n1c.csv').is_file() else None
EXP030_N1C['submission_after_sha256'] = _sha256(ROOT / 'submission.csv') if (ROOT / 'submission.csv').is_file() else None
json.dump(EXP030_N1C, open(ROOT / 'exp030_n1c_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP030 network receipt', {k: v for k, v in EXP030_N1C.items() if k != 'exception'}, flush=True)
"""


def pinned_cell() -> str:
    if A.digest(SRC_488) != SRC_488_SHA:
        raise RuntimeError("pinned .488 notebook hash changed")
    code = [A.src(c) for c in json.loads(SRC_488.read_text())["cells"] if c["cell_type"] == "code"]
    cell = code[14]
    if hashlib.sha256(cell.encode()).hexdigest() != NA.N1C_CELL_SHA256:
        raise RuntimeError("N-1c cell hash differs from the audited one")
    if not NA.verify(str(SRC_488))["ok"]:
        raise RuntimeError("the audited copy differs from the pinned cell")
    return cell


def n1c_cell(lam: float) -> str:
    c = pinned_cell()
    c = A.replace_once(c, PRINT_LINE, PRINT_NEW, "n1c print line")
    c = A.replace_once(c, EXC_LINE, EXC_NEW, "n1c except line")
    if lam == 0.35:
        c = A.replace_once(c, DEF_25, DEF_35, "n1c LAM")
    elif lam != 0.25:
        raise ValueError("LAM exists at .25 and .35 only (PLAN 8)")
    return HEAD + c


def patched_receipt(arm: str) -> str:
    r = B_RECEIPT(arm)
    r = A.replace_once(r, "# EXP029 {arm}: validate".replace("{arm}", arm), f"# EXP030 {arm} (F0's receipt, EXP029 D5 / D9, + D10): validate", "receipt head")
    r = A.replace_once(r, "    'experiment': 'EXP029', 'arm': EXP017_ARM,", "    'experiment': 'EXP030', 'arm': EXP017_ARM,", "receipt experiment")
    r = A.replace_once(r, "    'overlay': EXP029_OVERLAY_RECEIPT,\n", "    'overlay': EXP029_OVERLAY_RECEIPT,\n    'network': {k: v for k, v in EXP030_N1C.items() if k != 'exception'} | {'exception': str(EXP030_N1C.get('exception', ''))[-600:]},\n", "receipt network")
    r = A.replace_once(r, "json.dump(_receipt, open(ROOT / 'exp017_receipt.json', 'w')",
                       "if str(EXP030_N1C.get('status')) != 'ran':\n    _receipt['status'] = 'degraded: network stage ' + str(EXP030_N1C.get('status'))\njson.dump(_receipt, open(ROOT / 'exp017_receipt.json', 'w')", "receipt network status")
    r = A.replace_once(r, "print('EXP029 receipt'", "print('EXP030 receipt'", "receipt print")
    return r


B_RECEIPT = B.receipt_cell


def build(visible_csv: Path, out: Path, note: str, arm: str, docker: str = "original") -> dict:
    lam = LAMS[arm]
    slug = arm.lower()
    if out.exists():
        raise SystemExit(f"refusing existing output {out}")
    B.receipt_cell = patched_receipt            # F0's receipt + D10 (restored below)
    try:
        rec0 = B.build(visible_csv, out, note, arm=arm, docker=docker, rehearsal=False)
    finally:
        B.receipt_cell = B_RECEIPT
    folder = out / "kaggle"
    old_nb = Path(rec0["notebook"])
    nb = json.loads(old_nb.read_text())
    cells = nb["cells"]
    # --- insert N-1c + D10 before the overlay cell (the source's position: after the v8 rank-1 rule) ---------------------------------
    ov = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and A.src(c).startswith(f"if not {FLAG}:\n    EXP029_OVERLAY_COUNTS = {{}}")]
    rr = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "_RR8_MODEL_Z = " in A.src(c)]
    assert len(ov) == 1 and len(rr) == 1 and rr[0] < ov[0], (ov, rr)
    between = [i for i in range(rr[0] + 1, ov[0]) if cells[i]["cell_type"] == "code"]
    assert not between, f"code cells between the rank-1 rule and the overlay: {between}"
    n1c_wrapped = A.wrap_cell(n1c_cell(lam))
    d10_wrapped = A.wrap_cell(D10_CELL)
    assert n1c_wrapped.startswith(f"if not {FLAG}:\n    EXP030_N1C") and "exp025_cell" not in n1c_wrapped, "N-1c must wrap without the exec fallback"
    cells[ov[0]:ov[0]] = [A.code_cell(n1c_wrapped), A.code_cell(d10_wrapped)]
    # --- names --------------------------------------------------------------------------------------------------------------------------
    g = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and f"INPUT.glob('**/exp029-fixture-{slug}')" in A.src(c)]
    assert len(g) == 1
    t = A.src(cells[g[0]])
    t = A.replace_once(t, f"INPUT.glob('**/exp029-fixture-{slug}')", f"INPUT.glob('**/exp030-fixture-{slug}')", "fixture mount")
    t = A.replace_once(t, "'experiment': 'EXP029', 'arm': EXP017_ARM, 'status': 'ok', 'path': 'fast_commit'", "'experiment': 'EXP030', 'arm': EXP017_ARM, 'status': 'ok', 'path': 'fast_commit'", "guard receipt")
    t = t.replace(f"# EXP029 {arm} (A0's guard, EXP025 D3): visible-fixture", f"# EXP030 {arm} (A0's guard, EXP025 D3): visible-fixture", 1)
    cells[g[0]] = A.code_cell(t)
    assert cells[0]["cell_type"] == "markdown"
    cells[0] = A.md_cell(
        f"# EXP030 {arm}: F0 (EXP029, the .487 chain on our packaging) + the N-1c network cell of {SOURCE_488} (`LAM` {lam})\n\n"
        f"F0 is `alexchilton/casmi26-lb-0-487-peaks-to-structures-scorer` (sha256 `{B.SRC_SHA}`) with packaging-only deviations D1-D9 (EXP029). The N-1c cell is the "
        f".488 notebook's (sha256 `{SRC_488_SHA}`, cell `{NA.N1C_CELL_SHA256}`), verbatim, at its position before the external-library overlay"
        + (", with `LAM` 0.35 in place of 0.25 (nothing else)" if lam == 0.35 else "") + ". D10: a receipt for the network stage. Credits are in the cells below, unchanged.\n\n---\n")
    nb["cells"] = cells
    nb_path = folder / f"exp030_{slug}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    old_nb.unlink()
    # --- fixture and kernel metadata ------------------------------------------------------------------------------------------------------
    fx_dir_old = Path(rec0["fixture_dir"])
    fx_dir = out / f"fixture_{slug}"
    assert fx_dir_old == fx_dir
    dm = json.loads((fx_dir / "dataset-metadata.json").read_text())
    dm.update({"title": f"EXP030 fixture {arm}", "id": f"{A.OWNER}/exp030-fixture-{slug}",
               "description": f"Private EXP030 {arm} visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."})
    (fx_dir / "dataset-metadata.json").write_text(json.dumps(dm, indent=2) + "\n")
    meta = json.loads((folder / "kernel-metadata.json").read_text())
    meta.update({"id": f"{A.OWNER}/exp030-{slug}", "title": f"EXP030 {arm}", "code_file": nb_path.name,
                 "dataset_sources": [d.replace(f"exp029-fixture-{slug}", f"exp030-fixture-{slug}") for d in meta["dataset_sources"]]})
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    # --- structural diff against F0's packaged notebook (EXP029) ------------------------------------------------------------------------------
    f0 = json.loads(F0_NOTEBOOK.read_text())["cells"]
    assert A.digest(F0_NOTEBOOK) == F0_NOTEBOOK_SHA
    n1 = cells
    ins = {ov[0], ov[0] + 1}
    rest = [c for i, c in enumerate(n1) if i not in ins]
    diff_cells = [i for i, (a, b) in enumerate(zip(rest, f0)) if a != b]
    diff_detail = []
    for i in diff_cells:
        a, b = A.src(rest[i]), A.src(f0[i])
        norm = b.replace("exp029-fixture-f0", f"exp030-fixture-{slug}").replace("EXP029", "EXP030").replace("'F0'", repr(arm)).replace("fixture_F0", f"fixture_{arm}")
        diff_detail.append({"cell": i, "kind": rest[i]["cell_type"], "first_line_n1": a.splitlines()[0][:120] if a else "", "equal_after_name_map": a == norm,
                            "chars_n1": len(a), "chars_f0": len(b)})
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    rec = dict(rec0)
    rec.update({"arm": arm, "experiment": "EXP030", "notebook": str(nb_path), "notebook_sha256": A.digest(nb_path), "kernel_metadata_sha256": A.digest(folder / "kernel-metadata.json"),
                "kernel": meta["id"], "fixture_dataset": f"{A.OWNER}/exp030-fixture-{slug}", "dataset_sources": meta["dataset_sources"], "cells": len(cells),
                "wrapped_cells": sum(1 for c in cells if c["cell_type"] == "code" and A.src(c).startswith("if not ")),
                "exec_fallback_cells": [i for i, c in enumerate(cells) if "exp025_cell" in A.src(c)], "code_commit": commit,
                "deviations": rec0["deviations"] + ["D10"], "n1c": {"source": SOURCE_488, "source_notebook_sha256": SRC_488_SHA, "cell_sha256": NA.N1C_CELL_SHA256, "LAM": lam, "TAU": 0.6,
                "inserted_at": [ov[0], ov[0] + 1], "after_cell_with": "_RR8_MODEL_Z = (v8 rank-1 rule)", "before_cell_with": "EXP029_OVERLAY_COUNTS (extlib overlay)"},
                "f0_notebook": str(F0_NOTEBOOK), "f0_notebook_sha256": F0_NOTEBOOK_SHA, "f0_cells": len(f0),
                "diff_vs_f0": {"inserted": sorted(ins), "other_cells_differing": diff_detail, "same_count_after_removal": len(rest) == len(f0)}})
    (out / "package_record.json").write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--visible-csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--note", default="host sample_submission.csv as the placeholder fixture")
    ap.add_argument("--arm", choices=sorted(LAMS), required=True)
    a = ap.parse_args()
    rec = build(a.visible_csv, a.out, a.note, a.arm)
    print(json.dumps({k: v for k, v in rec.items() if k != "dataset_sources"}, indent=2))


if __name__ == "__main__":
    main()
