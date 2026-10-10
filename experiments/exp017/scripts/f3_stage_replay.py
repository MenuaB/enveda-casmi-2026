"""Replay the exact F3 Mirror-stage code from the built notebook on a few real molecules (GPU, ~minutes).

Guards the multi-hour rehearsal against stage-level mistakes: dataset routing, item building, runner call,
meta/health gate. Not a substitute for the full rehearsal.
"""

from __future__ import annotations

import argparse
import ast
import gc
import json
import os
import sys
import textwrap
import time
from pathlib import Path

import pandas as pd
import torch


def cell_sources(path: Path) -> list[str]:
    return ["".join(c["source"]) for c in json.loads(path.read_text())["cells"] if c["cell_type"] == "code"]


def unwrap(source: str) -> str:
    head = "if not EXP017_FAST_COMMIT:\n"
    return textwrap.dedent(source[len(head):]) if source.startswith(head) else source


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--notebook", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--ice-in", type=Path, required=True)
    parser.add_argument("--ice-site", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--n-each", type=int, default=6)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if not (out / "ice_site").exists():
        (out / "ice_site").symlink_to(args.ice_site.resolve(), target_is_directory=True)
    cells = cell_sources(args.notebook)
    cell2 = next(c for c in cells if "_FIND_ROUTE = {" in c)
    tree = ast.parse(cell2)
    keep = [n for n in tree.body if (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "_FIND_ROUTE")
            or (isinstance(n, ast.FunctionDef) and n.name in ("_route", "find"))]
    ns: dict = {
        "os": os, "sys": sys, "json": json, "gc": gc, "time": time, "torch": torch, "pd": pd, "T0": time.time(),
        "Path": Path, "DATASET_ROOTS": {p.name: p.resolve() for p in args.inputs.iterdir() if p.is_dir()},
        "COMPETITION_ROOT": (args.inputs / "competition").resolve(), "EXP012_STAGE_RECEIPTS": {},
    }
    exec(compile(ast.Module(body=keep, type_ignores=[]), "<cell2-find>", "exec"), ns)
    ns["ICE_PKG"] = os.path.dirname(ns["find"]("casmi26-iceberg/**/ice_runner.py"))
    sys.path.append(ns["ICE_PKG"])
    import fuse as ice_fuse
    ns["ice_fuse"] = ice_fuse
    te = pd.read_parquet(args.inputs / "competition/test.parquet")
    ns["te"] = te
    ns["EXP017_MIRROR_ROOT"] = (args.inputs / "exp017-mirror-v1").resolve()
    items = json.loads(args.ice_in.read_text())
    neg = set(te[te.adduct == "[M-H]-"].molecule_id)
    pos_only = set(te[te.adduct == "[M+H]+"].molecule_id) - neg
    chosen = [it for it in items if it["mid"] in neg][: args.n_each] + [it for it in items if it["mid"] in pos_only][: args.n_each]
    ns["cands"] = {it["mid"]: it["cands"] for it in chosen}
    cell15 = unwrap(next(c for c in cells if "EXP017 F3: the EXP016 Mirror" in c))
    start = cell15.index("# EXP017 F3: the EXP016 Mirror")
    health_def = cell15.index("def _require_forward_health(")
    first_call = cell15.index("_require_forward_health('iceberg'")
    mirror_call = next(line for line in cell15.splitlines() if line.startswith("_require_forward_health('mirror'"))
    stage = (cell15[start:first_call] + mirror_call + "\n").replace("/kaggle/working", str(out))
    assert health_def < first_call
    exec(compile(stage, "<f3-stage>", "exec"), ns)
    scores = ns["GL_SCORES"]
    meta = json.loads((out / "mirror_work/gl_out.json.meta.json").read_text())
    nonnull_mols = sum(any(v is not None for v in row.values()) for row in scores.values())
    result = {
        "molecules_in": len(ns["cands"]), "items_scored": len(ns["gl_items"]), "molecules_nonnull": nonnull_mols,
        "stage_receipt": {k: v for k, v in ns["EXP012_STAGE_RECEIPTS"]["mirror"].items() if k != "meta"},
        "by_polarity": meta.get("by_polarity"), "status": meta.get("status"), "rdkit": meta.get("rdkit"),
        "seconds": meta.get("seconds"), "errors": meta.get("errors"),
    }
    assert nonnull_mols == len(ns["gl_items"]) > 0
    assert meta["by_polarity"]["positive"]["n_cands_scored"] > 0 and meta["by_polarity"]["negative"]["n_cands_scored"] > 0
    (out / "replay_result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
