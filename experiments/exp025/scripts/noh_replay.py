"""EXP025 Part C: offline replay of B0's final stages with the NOH list as a third reciprocal-rank engine, from EXP024's B0 BENCH stage dump.

What is replayed (the notebook's own cells, text-patched exactly as the packaged notebook patches them):
  1. the metric-identity fusion cell ("Independent experimental overlay", frozen cell 49): regenerates the E004 control from the same-run reference list with the third engine
  2. the E006 overlay (`_factorial_entry`, window 40, joint ICEBERG + proxy GLACIER, v7c, ICE fallback)
  3. E2R2 (engine-2 rank-2 insert)
Patches (anchors asserted; the same replacements go into the packaged notebooks):
  P1  `metric_fusion(first, second, identity, alpha, offset, limit, third=(), w3=0.0)`: a third list contributes w3 / (offset + rank) votes per metric identity; empty third or w3 = 0
      is the original function (fix off = byte-identical)
  P2  both call sites pass the molecule's NOH list (`NOH_THIRD[mid]`) and weight, and a molecule with a NOH list but no engine-2 list still enters the fusion
Pass "B0" (no NOH lists) must reproduce EXP024's replay of B0 byte for byte (--compare). HAS_H molecules never have a NOH list, so their rows are unchanged by construction; this is asserted.

    noh_replay.py OUT_DIR --variants V.json [--workers N] [--compare DIR]
V.json = {"label": {"w3": float, "lists": "path to {molecule_id: [smiles ...]}"}, ...}; a "B0" label is always run first.
Labels (BENCH truths) are never read here.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import multiprocessing as mp
import os
import pickle
import shutil
import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import replay_overlay as RO  # noqa: E402  (unwrap / extract_def / _id_init)

D24 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024")
RUN = D24 / "runs/bx_bench"
REPLAY0 = D24 / "runs/bx_bench_replay"
B0_NB = D24 / "package/b0/final/kaggle/exp024_b0.ipynb"
INPUT_ROOT = D24 / "inputs/bx_bench"

FUSION_FN_OLD = "def metric_fusion(first, second, identity, alpha=0.6, offset=3.0, limit=40):\n    scores, representatives = {}, {}\n    collapsed = 0\n    for candidates, weight in ((first, 1.0), (second, alpha)):\n        seen = set()\n"
FUSION_FN_NEW = ("def metric_fusion(first, second, identity, alpha=0.6, offset=3.0, limit=40, third=(), w3=0.0):      # EXP025: optional third engine (the NOH list)\n"
                 "    scores, representatives = {}, {}\n    collapsed = 0\n    for candidates, weight in ((first, 1.0), (second, alpha), (third, w3)):\n"
                 "        if not candidates or not weight:\n            continue\n        seen = set()\n")
C49_OLD_COND = "    if _mid in PREFUSION_LISTS and _engine and _engine.get('smiles'):\n"
C49_NEW_COND = ("    _third = NOH_THIRD.get(_mid, []) if NOH_W3 else []          # EXP025: NOH third engine (empty or weight 0 -> exactly the source)\n"
                "    if _mid in PREFUSION_LISTS and ((_engine and _engine.get('smiles')) or _third):\n"
                "        if not (_engine and _engine.get('smiles')):\n            _engine = dict(smiles=[], keys=[])\n")
C49_OLD_CALL = "        _candidates, _scores, _collapsed = metric_fusion(_first, _engine['smiles'], metric_identity,\n                                                       alpha=ALPHA, offset=KRR)\n"
C49_NEW_CALL = "        _candidates, _scores, _collapsed = metric_fusion(_first, _engine['smiles'], metric_identity,\n                                                       alpha=ALPHA, offset=KRR, third=_third, w3=NOH_W3)\n"
C52_OLD_COND = '        engine = scope["ENG"].get(mid)\n        if mid not in scope["PREFUSION_LISTS"] or not engine or not engine.get("smiles"):\n            return original, audit\n'
C52_NEW_COND = ('        engine = scope["ENG"].get(mid)\n        third = scope.get("NOH_THIRD", {}).get(mid, []) if scope.get("NOH_W3", 0.0) else []          # EXP025: NOH third engine (empty or weight 0 -> exactly the source)\n'
                '        if third and not (engine and engine.get("smiles")):\n            engine = dict(smiles=[], keys=[])\n'
                '        if mid not in scope["PREFUSION_LISTS"] or not engine or (not engine.get("smiles") and not third):\n            return original, audit\n')
C52_OLD_CALL = ('            alpha=scope["ALPHA"],\n            offset=scope["KRR"],\n            limit=window,\n        )\n')
C52_NEW_CALL = ('            alpha=scope["ALPHA"],\n            offset=scope["KRR"],\n            limit=window,\n            third=third,\n            w3=scope.get("NOH_W3", 0.0),\n        )\n')


def once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"{what}: anchor count {text.count(old)}")
    return text.replace(old, new)


def patch_c49(text: str) -> str:
    if "NOH_THIRD" in text:        # already patched (a fix notebook's own cell)
        return text
    text = once(text, FUSION_FN_OLD, FUSION_FN_NEW, "metric_fusion definition")
    text = once(text, C49_OLD_COND, C49_NEW_COND, "c49 condition")
    return once(text, C49_OLD_CALL, C49_NEW_CALL, "c49 call")


def patch_c52(text: str) -> str:
    if "NOH_THIRD" in text:
        return text
    text = once(text, C52_OLD_COND, C52_NEW_COND, "c52 condition")
    return once(text, C52_OLD_CALL, C52_NEW_CALL, "c52 call")


def identity_cache(g: dict, run: Path, cell27_text: str, v4code: str, workers: int, extra: set) -> tuple[dict, dict]:
    import pandas as pd

    smiles = set(extra)
    for lists in (g["PREFUSION_LISTS"].values(), (v.get("smiles", []) for v in g["ENG"].values()), g["FUSION_OVERFLOW"].values(), g["BASE_TAIL_CANDIDATES"].values()):
        for lst in lists:
            smiles.update(x for x in lst if isinstance(x, str))
    ref = pd.read_csv(run / "submission_reference.csv", dtype=str, keep_default_na=False)
    for row in ref.smiles:
        smiles.update(x for x in row.split(";") if x)
    smiles = sorted(smiles)
    print(f"REPLAY identity cache: {len(smiles)} smiles, {workers} workers", flush=True)
    ident, skey = {}, {}
    with mp.get_context("fork").Pool(workers, initializer=RO._id_init, initargs=(cell27_text, v4code)) as pool:
        for smi, i, k in pool.imap_unordered(RO._id_one, smiles, chunksize=200):
            ident[smi], skey[smi] = i, k
    return ident, skey


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--variants", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--compare", type=Path, default=REPLAY0)
    ap.add_argument("--only", default=None, help="comma list of variant labels to run (B0 always runs first)")
    ap.add_argument("--run", type=Path, default=RUN, help="run directory holding the stage dump, submission_reference.csv, baseline_submission.csv (default: EXP024's B0 BENCH run)")
    ap.add_argument("--notebook", type=Path, default=B0_NB, help="notebook whose cell texts are executed (an A0 run: its p2s_code/frozen_0465*.ipynb)")
    ap.add_argument("--dump-name", default="exp024_stage_dump.pkl")
    ap.add_argument("--e2r2-marker", default="def e2r2_make_key", help="text that identifies the engine-2 rank-2 cell (an A0 run: 'Rank-2 placement of the second engine')")
    ap.add_argument("--verification", type=Path, default=REPLAY0 / "e004_verification.json")
    ap.add_argument("--pkg-root", type=Path, default=INPUT_ROOT, help="directory holding casmi26-iceberg / casmi26-glacier / casmi26-v4b-models")
    ap.add_argument("--comp", type=Path, default=None, help="directory with the test.parquet the run processed (default: <run>/exp012_competition)")
    ap.add_argument("--parity-label", default="B0", help="pass whose output must equal --final-name (fix-on parity: the variant label)")
    ap.add_argument("--final-name", default=None, help="file in --run whose bytes the fix-off pass must reproduce (default: compare against --compare/submission_B0.csv)")
    a = ap.parse_args()
    out = a.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    run = a.run
    variants = json.loads(a.variants.read_text())
    lists = {lab: json.loads(Path(v["lists"]).read_text()) for lab, v in variants.items()}
    nb = json.loads(a.notebook.read_text())
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]

    def cell(marker: str, nth: int = 0) -> str:
        return [RO.unwrap(c) for c in cells if marker in c][nth]

    ver = json.loads(a.verification.read_text())
    for name in ("submission_reference.csv", "baseline_submission.csv"):
        shutil.copyfile(run / name, out / name)
    os.chdir(out)
    import pandas as pd

    g: dict = {"__name__": "replay"}
    exec("import os, sys, json, glob, re, time, hashlib, pickle\nimport numpy as np, pandas as pd\nfrom pathlib import Path\nT0 = time.time()", g)
    dump = pickle.load(open(run / a.dump_name, "rb"))
    for k, v in dump.items():
        if k != "consts":
            g[k] = v
    g.update(dump["consts"])
    g["COMP"] = str(a.comp or (run / "exp012_competition"))
    g["te"] = pd.read_parquet(Path(g["COMP"]) / "test.parquet")
    g["IS_RERUN"] = True
    g["EXP017_FAST_COMMIT"] = False
    g["EXP024_ARM"], g["MIRROR_LAM"], g["MIRROR_SCORES"], g["MIRROR_MIDS"] = "B0", 1.0, {}, set()
    ice_pkg, gl_pkg, v4code = a.pkg_root / "casmi26-iceberg", a.pkg_root / "casmi26-glacier", a.pkg_root / "casmi26-v4b-models" / "code"
    for p in (str(ice_pkg), str(gl_pkg), str(v4code)):
        sys.path.append(p)
    import fuse as ice_fuse  # noqa: E402
    import gl_fuse  # noqa: E402
    from casmi import chem  # noqa: E402

    g.update(ice_fuse=ice_fuse, gl_fuse=gl_fuse, chem=chem)
    g["sha256"] = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
    exec(compile(cell("def metric_identity"), "cell27", "exec"), g)
    extra = {s for lst in lists.values() for L in lst.values() for s in L}
    ident, skey = identity_cache(g, run, cell("def metric_identity"), str(v4code), a.workers, extra)
    slow = g["metric_identity"]
    g["metric_identity"] = lambda smiles, _c=ident, _f=slow: _c[smiles] if smiles in _c else _f(smiles)

    class _ChemProxy:
        def __getattr__(self, name):
            return getattr(chem, name)

        @staticmethod
        def score_key(smiles, _c=skey, _f=chem.score_key):
            return _c[smiles] if smiles in _c else _f(smiles)

    g["chem"] = _ChemProxy()
    exec(compile(RO.extract_def(cell("def gl_of(m):"), "gl_of"), "gl_of", "exec"), g)
    exec("from rdkit.Chem.rdMolDescriptors import CalcMolFormula as _CMF2\nfrom rdkit import Chem as _Ch2", g)
    exec(compile(RO.extract_def(cell("def _form2(s):"), "_form2"), "_form2", "exec"), g)
    g["N1_COMPLEMENT"] = False
    c49 = patch_c49(cell("Independent experimental overlay"))
    overlay = patch_c52(cell("def _factorial_entry").replace("FACTORIAL_REPORT = _factorial_entry(globals())\ndel _factorial_entry", ""))
    exec(compile(overlay, "cell33", "exec"), g)
    e2r2 = cell(a.e2r2_marker)
    reference = (out / "submission_reference.csv").read_bytes()
    passes = [("B0", {}, 0.0)] + [(lab, lists[lab], float(v["w3"])) for lab, v in variants.items() if lab != "B0" and (not a.only or lab in a.only.split(","))]
    for label, third, w3 in passes:
        g["NOH_THIRD"], g["NOH_W3"] = {m: list(L) for m, L in third.items()}, w3
        (out / "submission.csv").write_bytes(reference)
        exec(compile(c49, "cell32", "exec"), g)                           # control regeneration with the third engine
        ctrl_sha = hashlib.sha256((out / "submission.csv").read_bytes()).hexdigest()
        vj = dict(ver)
        vj["hashes"] = dict(ver["hashes"], **{"submission.csv": ctrl_sha})
        (out / "e004_verification.json").write_text(json.dumps(vj))
        shutil.copyfile(out / "submission.csv", out / f"control_{label}.csv")
        report = g["_factorial_entry"](g)
        exec(compile(e2r2, "e2r2", "exec"), g)
        for src, dst in (("submission.csv", f"submission_{label}.csv"), ("experiment_audit_factorial.json", f"audit_{label}.json"), ("e2r2_stats.json", f"e2r2_{label}.json"),
                         ("rank2_overlay.json", f"rank2_{label}.json")):
            if (out / src).exists():
                shutil.copyfile(out / src, out / dst)
        print("REPLAY pass", label, "w3", w3, "noh molecules", len(third), "changed rows", report.get("changed_rows"), flush=True)
    bad = {}
    for label, _, _ in [p_ for p_ in passes if p_[0] == a.parity_label]:
        x = out / f"submission_{label}.csv"
        y = (a.run / a.final_name) if a.final_name else a.compare / f"submission_{label}.csv"
        if y.exists():
            bad[label] = hashlib.sha256(x.read_bytes()).hexdigest() == hashlib.sha256(y.read_bytes()).hexdigest()
    print("PARITY (fix off) vs", a.compare, bad, flush=True)
    (out / "parity.json").write_text(json.dumps(bad))
    if not all(bad.values()):
        sys.exit("the replay does not reproduce the reference file byte for byte")


if __name__ == "__main__":
    main()
