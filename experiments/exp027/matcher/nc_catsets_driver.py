"""EXP027 (local analysis only): run EXP026's nc_stage.py unchanged, and additionally save every molecule's preselected catalogue candidate set (the <= N_max structures phase A hands to
the Mirror: smiles, prior, formulas) to OUT/catsets/<mid>.json, so that the matcher can be scored on exactly the set the Mirror orders. Nothing in the stage is modified: `prepare` is wrapped.

    python nc_catsets_driver.py CONFIG.json       (CONFIG as written by run_catsets.py; run with the EXP026 stage interpreter)
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp026/stage"))
import nc_stage as S  # noqa: E402

cfg = json.loads(Path(sys.argv[1]).read_text())
catdir = Path(cfg["out"]) / "catsets"
catdir.mkdir(parents=True, exist_ok=True)
_orig = S.prepare


def prepare_and_save(mid):
    p = _orig(mid)
    if "smiles" in p:
        (catdir / f"{mid}.json").write_text(json.dumps({"smiles": p["smiles"], "prior": [float(x) for x in p["prior"]], "formulas": p["formulas"], "n_all": p["n_all"], "n_cat": p["n_cat"]}))
    return p


S.prepare = prepare_and_save
r = S.main(cfg)
print("done", {k: r.get(k) for k in ("molecules", "prepared", "scored", "failed_open", "not_reached", "total_s", "fatal")})
