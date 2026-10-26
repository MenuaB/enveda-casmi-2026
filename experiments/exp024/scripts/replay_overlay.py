"""EXP024: offline replay of the final overlay (E006 joint re-rank + E2R2) for B0 / B1 / B2 / Mirror-weight variants from a BX run's stage dump.

The BX notebook writes `exp024_stage_dump.pkl` right before the overlay cell, and every file the overlay needs (`submission.csv` = the E004 bytes, `submission_reference.csv`,
`e004_verification.json`) exists by then. This script rebuilds the overlay's namespace from the dump, executes the notebook's OWN overlay cell (the patched cell 33 text) and
E2R2 cell for each pass, so a BX run that is cut off (a scheduler time limit) still yields every arm. Used as the fallback for the BENCH run; parity against a completed run
(`--compare RUN_DIR`) proves it reproduces the notebook's outputs.

    replay_overlay.py RUN_DIR OUT_DIR [--input-root ROOT] [--compare RUN_DIR]
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import pickle
import shutil
import sys
import textwrap
from pathlib import Path

PASSES = [("B0", "B0", 1.0), ("B1", "B1", 1.0), ("B2", "B2", 1.0), ("B1W05", "B1", 0.5), ("B1W20", "B1", 2.0)]


def unwrap(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].strip() == "if not EXP017_FAST_COMMIT:":
        return textwrap.dedent("\n".join(lines[1:]))
    return text


def extract_def(text: str, name: str) -> str:
    tree = ast.parse(text)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(text, node)
    raise KeyError(name)


_ID_FN = None
_SK_FN = None


def _id_init(cell27_text: str, v4code: str) -> None:
    global _ID_FN, _SK_FN
    ns: dict = {}
    exec(compile(cell27_text, "cell27", "exec"), ns)
    _ID_FN = ns["metric_identity"]
    sys.path.append(v4code)
    from casmi import chem

    _SK_FN = chem.score_key


def _id_one(smiles: str):
    out = []
    for fn in (_ID_FN, _SK_FN):
        try:
            out.append(fn(smiles))
        except Exception:
            out.append(None)
    return smiles, out[0], out[1]


def identity_cache(g: dict, run: Path, cell27_text: str, v4code: str, workers: int) -> tuple[dict, dict]:
    """metric_identity (RDKit tautomer canonicalisation, ~30 ms per SMILES) is pure: precompute it for every SMILES the overlay can touch in a worker pool."""
    import multiprocessing as mp

    import pandas as pd

    smiles = set()
    for lists in (g["PREFUSION_LISTS"].values(), (v.get("smiles", []) for v in g["ENG"].values()), g["FUSION_OVERFLOW"].values(), g["BASE_TAIL_CANDIDATES"].values()):
        for lst in lists:
            smiles.update(x for x in lst if isinstance(x, str))
    ref = pd.read_csv(run / "submission_reference.csv", dtype=str, keep_default_na=False)
    for row in ref.smiles:
        smiles.update(x for x in row.split(";") if x)
    smiles = sorted(smiles)
    print(f"REPLAY identity cache: {len(smiles)} smiles, {workers} workers", flush=True)
    ident, skey = {}, {}
    with mp.get_context("fork").Pool(workers, initializer=_id_init, initargs=(cell27_text, v4code)) as pool:
        for smi, i, k in pool.imap_unordered(_id_one, smiles, chunksize=200):
            ident[smi], skey[smi] = i, k
    return ident, skey


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--input-root", type=Path, default=None)
    ap.add_argument("--compare", type=Path, default=None)
    ap.add_argument("--labels", default=None, help="comma list of pass labels to run (default: all)")
    ap.add_argument("--mirror", type=Path, default=None, help="mirror_scores.pkl (from mirror_offline.py) overriding the dump's Mirror scores")
    ap.add_argument("--workers", type=int, default=1, help="worker processes that precompute metric_identity (1 = compute on demand)")
    a = ap.parse_args()
    run, out = a.run_dir.resolve(), a.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    state = json.loads((run / "run_state.json").read_text())
    nb = json.loads(Path(state["notebook"]).read_text())
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]

    def cell(marker: str, nth: int = 0) -> str:
        hits = [unwrap(c) for c in cells if marker in c]
        return hits[nth]

    input_root = a.input_root or Path(state["input_root"])
    # files the overlay needs (the E004 bytes = the control the overlay asserts against)
    ctrl = run / "submission_e004_control.csv" if (run / "submission_e004_control.csv").exists() else run / "submission.csv"
    ver = json.loads((run / "e004_verification.json").read_text())
    if hashlib.sha256(ctrl.read_bytes()).hexdigest() != ver["hashes"]["submission.csv"]:
        raise RuntimeError("the control bytes do not match e004_verification.json")
    for name in ("e004_verification.json", "submission_reference.csv", "baseline_submission.csv"):
        shutil.copyfile(run / name, out / name)
    shutil.copyfile(ctrl, out / "submission_e004_control.csv")
    shutil.copyfile(ctrl, out / "submission.csv")
    os.chdir(out)

    g: dict = {"__name__": "replay"}
    exec("import os, sys, json, glob, re, time, hashlib, pickle\nimport numpy as np, pandas as pd\nfrom pathlib import Path\nT0 = time.time()", g)
    dump = pickle.load(open(run / "exp024_stage_dump.pkl", "rb"))
    for k, v in dump.items():
        if k != "consts":
            g[k] = v
    g.update(dump["consts"])
    if a.mirror:
        m = pickle.load(open(a.mirror, "rb"))
        g["MIRROR_SCORES"], g["MIRROR_MIDS"], g["MIRROR_STATS"] = m["MIRROR_SCORES"], m["MIRROR_MIDS"], m["MIRROR_STATS"]
    g.setdefault("MIRROR_SCORES", {})
    g.setdefault("MIRROR_MIDS", set())
    g["COMP"] = str(run / "exp012_competition")
    g["te"] = g["pd"].read_parquet(Path(g["COMP"]) / "test.parquet")
    g["IS_RERUN"] = True
    g["EXP017_FAST_COMMIT"] = False
    # packages: the notebook's own modules
    ice_pkg = input_root / "casmi26-iceberg"
    gl_pkg = input_root / "casmi26-glacier"
    v4code = input_root / "casmi26-v4b-models" / "code"
    for p in (str(ice_pkg), str(gl_pkg), str(v4code)):
        sys.path.append(p)
    import fuse as ice_fuse  # noqa: E402
    import gl_fuse  # noqa: E402
    from casmi import chem  # noqa: E402

    g.update(ice_fuse=ice_fuse, gl_fuse=gl_fuse, chem=chem)
    exec(compile(cell("def metric_identity"), "cell27", "exec"), g)                       # metric_identity, safe_extend, first_ranks, assert_monotone
    if a.workers > 1:
        ident, skey = identity_cache(g, run, cell("def metric_identity"), str(v4code), a.workers)
        slow = g["metric_identity"]
        g["metric_identity"] = lambda smiles, _c=ident, _f=slow: _c[smiles] if smiles in _c else _f(smiles)

        class _ChemProxy:                      # chem.score_key is pure but uncached (17 ms per SMILES); everything else is delegated
            def __getattr__(self, name):
                return getattr(chem, name)

            @staticmethod
            def score_key(smiles, _c=skey, _f=chem.score_key):
                return _c[smiles] if smiles in _c else _f(smiles)

        g["chem"] = _ChemProxy()
    exec(compile(extract_def(cell("def metric_fusion"), "metric_fusion"), "metric_fusion", "exec"), g)
    exec(compile(extract_def(cell("def gl_of(m):"), "gl_of"), "gl_of", "exec"), g)
    exec("from rdkit.Chem.rdMolDescriptors import CalcMolFormula as _CMF2\nfrom rdkit import Chem as _Ch2", g)   # the imports _form2 uses (cell 25)
    exec(compile(extract_def(cell("def _form2(s):"), "_form2"), "_form2", "exec"), g)
    g["N1_COMPLEMENT"] = False
    overlay = cell("def _factorial_entry")
    overlay = overlay.replace("FACTORIAL_REPORT = _factorial_entry(globals())      # EXP024 BX: the function is kept for the multi-arm loop below", "")
    overlay = overlay.replace("FACTORIAL_REPORT = _factorial_entry(globals())\ndel _factorial_entry", "")
    if os.environ.get("REPLAY_DIAGNOSE") == "1":   # report control-reconstruction mismatches instead of asserting
        key = 'assert ";".join(rebuilt) == controls[mid], f"E004 control reconstruction mismatch: {mid}"'
        assert key in overlay
        overlay = overlay.replace(key, 'if ";".join(rebuilt) != controls[mid]:\n                print("MISMATCH", mid, ";".join(rebuilt).split(";")[:6], controls[mid].split(";")[:6], flush=True)')
    exec(compile(overlay, "cell33", "exec"), g)
    e2r2 = cell("def e2r2_make_key")
    want = set(a.labels.split(",")) if a.labels else None
    control = (out / "submission_e004_control.csv").read_bytes()
    for label, arm, lam in PASSES:
        if want and label not in want:
            continue
        g["EXP024_ARM"], g["MIRROR_LAM"] = arm, lam
        (out / "submission.csv").write_bytes(control)
        report = g["_factorial_entry"](g)
        exec(compile(e2r2, "e2r2", "exec"), g)
        for src, dst in (("submission.csv", f"submission_{label}.csv"), ("experiment_audit_factorial.json", f"audit_{label}.json"), ("e2r2_stats.json", f"e2r2_{label}.json")):
            shutil.copyfile(out / src, out / dst)
        print("REPLAY pass", label, arm, lam, report.get("exp024"), flush=True)
    if a.compare:
        bad = {}
        for label, _, _ in PASSES:
            if want and label not in want:
                continue
            x, y = out / f"submission_{label}.csv", a.compare / f"submission_{label}.csv"
            if y.exists():
                bad[label] = hashlib.sha256(x.read_bytes()).hexdigest() == hashlib.sha256(y.read_bytes()).hexdigest()
        print("PARITY vs", a.compare, bad, flush=True)


if __name__ == "__main__":
    main()
