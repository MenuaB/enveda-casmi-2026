"""EXP030 Part A2: compare re-pulled public notebooks with the pinned copies of 2026-11-15 and with each other, as data (nothing is executed).

    diff_sources.py --out manifests/source_diff.json NEW.ipynb=PINNED.ipynb [...]

Per pair: code cells matched by sha256 (any position), cells only in the new copy (index, sha256, characters, first line), cells only in the pinned copy, and whether the
N-1c cell (sha256 b6c76c01...) is present. Each notebook is also compared with F0's source (alexchilton .487, sha256 380e2c82...), so a new cell can be named against the chain.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

N1C_SHA = "b6c76c01f3f7b66cee4074b630259994932ce9f76f8485b732a544739e6b35f4"
F0_SRC = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/sources/alexchilton__casmi26-lb-0-487-peaks-to-structures-scorer/casmi26-lb-0-487-peaks-to-structures-scorer.ipynb")


def cells(p: Path) -> list[tuple[str, str]]:
    nb = json.loads(p.read_text())
    out = []
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        s = "".join(c["source"]) if isinstance(c["source"], list) else str(c["source"])
        out.append((hashlib.sha256(s.encode()).hexdigest(), s))
    return out


def compare(new: Path, old: Path) -> dict:
    a, b = cells(new), cells(old)
    sb = {h for h, _ in b}
    sa = {h for h, _ in a}
    only_new = [{"index": i, "sha256": h, "chars": len(s), "first_line": s.splitlines()[0][:160] if s else ""} for i, (h, s) in enumerate(a) if h not in sb]
    only_old = [{"index": i, "sha256": h, "chars": len(s), "first_line": s.splitlines()[0][:160] if s else ""} for i, (h, s) in enumerate(b) if h not in sa]
    return {"new": str(new), "old": str(old), "new_file_sha256": hashlib.sha256(new.read_bytes()).hexdigest(), "old_file_sha256": hashlib.sha256(old.read_bytes()).hexdigest(),
            "new_code_cells": len(a), "old_code_cells": len(b), "identical_code": [h for h, _ in a] == [h for h, _ in b],
            "only_in_new": only_new, "only_in_old": only_old, "n1c_in_new": N1C_SHA in sa}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    doc = {}
    for pr in a.pairs:
        new, old = (Path(x) for x in pr.split("="))
        row = compare(new, old)
        row["vs_f0_source"] = {k: v for k, v in compare(new, F0_SRC).items() if k in ("only_in_new", "only_in_old", "new_code_cells", "old_code_cells")}
        doc[new.parent.name + " vs " + old.parent.name] = row
        print(new.parent.name, "vs", old.parent.name, "| identical code:", row["identical_code"], "| new-only:", [(c["index"], c["chars"], c["first_line"][:90]) for c in row["only_in_new"]],
              "| old-only:", [(c["index"], c["chars"], c["first_line"][:90]) for c in row["only_in_old"]], "| N-1c:", row["n1c_in_new"])
        print("   vs F0 source: new-only", [(c["index"], c["chars"], c["first_line"][:90]) for c in row["vs_f0_source"]["only_in_new"]],
              "old-only", [(c["index"], c["chars"], c["first_line"][:60]) for c in row["vs_f0_source"]["only_in_old"]])
    a.out.write_text(json.dumps(doc, indent=1) + "\n")


if __name__ == "__main__":
    main()
