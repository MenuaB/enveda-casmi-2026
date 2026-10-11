"""EXP018 A2: notebooks for the local SHADOW runs.

P : the EXP013 P-control notebook (f15716d2...) with only the E arm removed (EXP017's exact removal functions) plus
    two observation-only dump hooks (before and after the forward-model rerank loop). P's scientific path is the
    control's: BASE_ICE on, post-fusion ICEBERG on, no promotion rule. The E arm ran after P had written its output
    in the control notebook, so removing it cannot change P.
F1/F3 : EXP017's final notebooks, byte-identical (sha256 recorded). Nothing is rebuilt.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
D17 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017")
D18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018")
F_SHA = {"F1": "138b3c04312bf84801f85c6fec2fb0b1a70e19c9d63b61b838c6e29734314c7d",
         "F3": "ec4b1b2e9791c36f5d5295c39e90d5ec05792e12cf9db9241ca17ee4fc0cdf91"}

spec = importlib.util.spec_from_file_location("build_f_arms", ROOT / "experiments/exp017/scripts/build_f_arms.py")
bf = importlib.util.module_from_spec(spec)
sys.modules["build_f_arms"] = bf
spec.loader.exec_module(bf)

PRE_DUMP_ANCHOR = "for m in list(BASE):\n    smis, keys, lib_max, scs, forms = BASE[m]\n"
PRE_DUMP = '''# EXP018: persist the PRE-rerank state (best effort, observation only: copies, never touches the pipeline's objects).
try:
    import pickle as _pk0, copy as _cp0
    _pk0.dump(dict(BASE_PRE=_cp0.deepcopy(BASE), PC_PRE=_cp0.deepcopy(PC), ENG=ENG, ICE_SCORES=ICE_SCORES, GL_SCORES=GL_SCORES,
                   CANDS=_cp0.deepcopy(cands), BASE_ICE=BASE_ICE, ICE_PC=ICE_PC,
                   consts=dict(LIB_TAU=LIB_TAU, REL_TH=REL_TH, SLOTS_AGG=SLOTS_AGG, SLOTS_GENTLE=SLOTS_GENTLE,
                               ICE_LAM=ICE_LAM, GL_LAM=GL_LAM, TOPN=TOPN)),
              open('/kaggle/working/exp018_pre_dump.pkl', 'wb'))
except Exception as _pre_dump_error:
    print('EXP018 pre dump skipped:', repr(_pre_dump_error))
'''


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_p(out_dir: Path) -> dict:
    if digest(bf.CTRL) != bf.CTRL_SHA:
        raise RuntimeError("control notebook hash changed")
    ctrl = json.loads(bf.CTRL.read_text())
    if len(ctrl["cells"]) != 22:
        raise RuntimeError("unexpected control cell count")
    cells = {i: bf.src(c) for i, c in enumerate(ctrl["cells"]) if c["cell_type"] == "code"}
    cells[8] = bf.remove_e_arm_cell8(cells[8])
    cells[13] = bf.remove_e_arm_cell13(cells[13])
    cells[19] = bf.fusion_part_cell19(cells[19])
    cells[15] = bf.replace_once(cells[15], PRE_DUMP_ANCHOR, PRE_DUMP + PRE_DUMP_ANCHOR, "P pre-dump anchor")
    cells[15] = cells[15].rstrip("\n") + "\n" + bf.stage_dump_hook()
    for i in (8, 13, 15, 19):
        bf.ast.parse(cells[i])
    new_cells = []
    for index, cell in enumerate(ctrl["cells"]):
        if index == 21:  # control-alias cell is E/control plumbing
            continue
        if cell["cell_type"] == "markdown":
            text = bf.src(cell)
            if index == 0:
                text = ("# EXP018 P (EXP013 P-control path, E arm removed) for the SHADOW rehearsal\n\n"
                        "BASE_ICE on, post-fusion ICEBERG on, GLACIER [M+H]+, no promotion rule. Two observation-only dump hooks.\n\n---\n\n" + text)
            new_cells.append(bf.md_cell(text))
        else:
            new_cells.append(bf.code_cell(cells[index]))
    notebook = dict(ctrl)
    notebook["cells"] = new_cells
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "exp018_p.ipynb"
    path.write_text(json.dumps(notebook, indent=1) + "\n")
    return {"arm": "P", "notebook": str(path), "sha256": digest(path), "base_control_sha256": bf.CTRL_SHA,
            "changes": ["remove E arm (cells 8, 13, 19 tails, alias cell 21): EXP017 functions", "pre-rerank and post-rerank dump hooks"]}


def main() -> None:
    out = D18 / "notebooks"
    res = {"P": build_p(out / "p")}
    for arm in ("F1", "F3"):
        src = D17 / f"deployment/final/{arm.lower()}/exp017_{arm.lower()}.ipynb"
        if digest(src) != F_SHA[arm]:
            raise RuntimeError(f"{arm} final notebook hash changed")
        dst = out / arm.lower() / src.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        res[arm] = {"arm": arm, "notebook": str(dst), "sha256": digest(dst), "note": "EXP017 final notebook, byte-identical"}
    path = ROOT / "experiments/exp018/manifests/shadow_notebooks.json"
    path.write_text(json.dumps(res, indent=2, sort_keys=True) + "\n")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
