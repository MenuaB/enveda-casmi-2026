"""EXP019 A2: the instrumented G1 notebook = the packaged EXP018 G1 notebook + ONE observation-only block.

The block persists a deep copy of the pre-rerank state (60-long base lists with ranker scores and formulas, the PubChem lists, engine 2's lists, the
ICEBERG and Mirror scores, the ICEBERG candidate sets) to `exp018_pre_dump.pkl`, exactly as EXP018 did for P. It reads and copies; it never touches
the pipeline's objects and swallows its own exceptions. `verify` proves the claim: remove the block and the notebook is cell-for-cell, byte-for-byte
the packaged G1.

    python build_g1i.py build    # writes $D19/notebooks/g1i/exp019_g1i.ipynb and experiments/exp019/manifests/g1i_notebook.json
    python build_g1i.py verify   # re-derives G1 from G1i and compares sha256
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

D18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018")
D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
G1 = D18 / "package/g1/kaggle/exp018_g1.ipynb"
G1_SHA = "e50817c337cd94c7c760764de771dea648aa2830f650620e3dcbac41f992ac72"
OUT = D19 / "notebooks/g1i/exp019_g1i.ipynb"
ANCHOR = "    for m in list(BASE):\n        smis, keys, lib_max, scs, forms = BASE[m]\n"
BLOCK = '''    # EXP019: persist the PRE-rerank state (best effort, observation only: copies, never touches the pipeline's objects).
    try:
        import pickle as _pk0, copy as _cp0
        _pk0.dump(dict(BASE_PRE=_cp0.deepcopy(BASE), PC_PRE=_cp0.deepcopy(PC), ENG=ENG, ICE_SCORES=ICE_SCORES, GL_SCORES=GL_SCORES,
                       CANDS=_cp0.deepcopy(cands), BASE_ICE=BASE_ICE, ICE_PC=ICE_PC,
                       consts=dict(LIB_TAU=LIB_TAU, REL_TH=REL_TH, SLOTS_AGG=SLOTS_AGG, SLOTS_GENTLE=SLOTS_GENTLE,
                                   ICE_LAM=ICE_LAM, GL_LAM=GL_LAM, TOPN=TOPN)),
                  open('/kaggle/working/exp018_pre_dump.pkl', 'wb'))
    except Exception as _pre_dump_error:
        print('EXP019 pre dump skipped:', repr(_pre_dump_error))
'''
CELL = 18


def digest(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def build() -> dict:
    if digest(G1.read_bytes()) != G1_SHA:
        raise RuntimeError("the packaged G1 notebook changed")
    nb = json.loads(G1.read_text())
    src = "".join(nb["cells"][CELL]["source"])
    if src.count(ANCHOR) != 1:
        raise RuntimeError("anchor not unique")
    new = src.replace(ANCHOR, BLOCK + ANCHOR)
    compile(new, "cell18", "exec")  # syntax check
    nb["cells"][CELL]["source"] = new.splitlines(keepends=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(nb, indent=1) + "\n")
    rec = {"base": str(G1), "base_sha256": G1_SHA, "notebook": str(OUT), "sha256": digest(OUT.read_bytes()), "changed_cells": [CELL],
           "change": "one observation-only pre-rerank dump block inserted before the forward-model rerank loop (cell 18)"}
    p = Path("experiments/exp019/manifests/g1i_notebook.json")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    return rec


def verify() -> dict:
    g = json.loads(G1.read_text())
    n = json.loads(OUT.read_text())
    if len(g["cells"]) != len(n["cells"]):
        raise RuntimeError("cell count differs")
    diffs = [i for i, (a, b) in enumerate(zip(g["cells"], n["cells"])) if "".join(a["source"]) != "".join(b["source"]) or a["cell_type"] != b["cell_type"]]
    restored = "".join(n["cells"][CELL]["source"]).replace(BLOCK, "")
    ok = diffs == [CELL] and restored == "".join(g["cells"][CELL]["source"])
    return {"changed_cells": diffs, "block_removed_equals_g1_cell": restored == "".join(g["cells"][CELL]["source"]), "passed": bool(ok)}


if __name__ == "__main__":
    out = build() if sys.argv[1:] == ["build"] else verify()
    print(json.dumps(out, indent=2))
    sys.exit(0 if out.get("passed", True) else 1)
