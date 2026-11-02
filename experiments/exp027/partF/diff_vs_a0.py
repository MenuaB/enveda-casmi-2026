"""EXP027 Part F: exact cell-level diff of a built MW2 / MW20 notebook against A0's packaged notebook (outer cells and the embedded frozen pipeline's cells).

    diff_vs_a0.py NOTEBOOK [--full OUT.diff]      prints the summary; --full writes the unified diffs of every changed cell and the text of every new cell
"""
from __future__ import annotations

import argparse
import base64
import difflib
import hashlib
import json
import re
from pathlib import Path

A0_NB = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/package/a0_final/kaggle/exp025_a0.ipynb")


def text(c) -> str:
    return c["source"] if isinstance(c["source"], str) else "".join(c["source"])


def frozen_cells(nb) -> list[dict]:
    cell = next(c for c in nb["cells"] if c["cell_type"] == "code" and "FROZEN_B64 = '" in text(c))
    return json.loads(base64.b64decode(re.search(r"^FROZEN_B64 = '([A-Za-z0-9+/=]+)'$", text(cell), re.M).group(1)))["cells"]


def align(a: list[str], b: list[str]) -> list[tuple[str, int | None, int | None]]:
    """Cells of b matched to cells of a: identical text first (SequenceMatcher on the cell lists), then inside each differing block the most similar unmatched cell (ratio > .6, in order);
    the rest are 'new' / 'removed'."""
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            out += [("same", i, j) for i, j in zip(range(i1, i2), range(j1, j2))]
            continue
        free = list(range(i1, i2))
        for j in range(j1, j2):
            best = max(free, key=lambda i: difflib.SequenceMatcher(a=a[i][:4000], b=b[j][:4000], autojunk=False).ratio(), default=None)
            if best is not None and difflib.SequenceMatcher(a=a[best][:4000], b=b[j][:4000], autojunk=False).ratio() > 0.6:
                free = [i for i in free if i != best]
                out.append(("changed", best, j))
            else:
                out.append(("new", None, j))
        out += [("removed", i, None) for i in free]
    return sorted(out, key=lambda r: (r[2] if r[2] is not None else 10**6, r[1] if r[1] is not None else 10**6))


def report(label: str, a: list[str], b: list[str], full: list[str]) -> dict:
    rows = align(a, b)
    s = {k: sum(r[0] == k for r in rows) for k in ("same", "changed", "new", "removed")}
    print(f"{label}: {len(a)} cells in A0, {len(b)} in the notebook -> {s}")
    for kind, i, j in rows:
        if kind == "changed":
            d = list(difflib.unified_diff(a[i].splitlines(), b[j].splitlines(), f"A0 {label} cell {i}", f"new {label} cell {j}", lineterm="", n=2))
            added = sum(1 for l in d if l.startswith("+") and not l.startswith("+++"))
            removed = sum(1 for l in d if l.startswith("-") and not l.startswith("---"))
            print(f"  changed  A0 cell {i:>2} -> {j:>2}: +{added} -{removed} lines | {b[j][:70]!r}")
            full += d + [""]
        elif kind == "new":
            print(f"  new      cell {j:>2}: {len(b[j].splitlines())} lines | {b[j][:70]!r}")
            full += [f"=== new {label} cell {j} ===", b[j], ""]
        elif kind == "removed":
            print(f"  REMOVED  A0 cell {i:>2} | {a[i][:70]!r}")
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("notebook", type=Path)
    ap.add_argument("--full", type=Path, default=None)
    args = ap.parse_args()
    a0, nb = json.loads(A0_NB.read_text()), json.loads(args.notebook.read_text())
    full: list[str] = []
    report("outer", [text(c) for c in a0["cells"]], [text(c) for c in nb["cells"]], full)
    # the blob cell differs only by the re-embedded pipeline; its other text is compared after masking the two blob constants
    mask = lambda t: re.sub(r"^FROZEN_B64 = '[A-Za-z0-9+/=]+'$", "FROZEN_B64 = <blob>", re.sub(r"^FROZEN_SHA256 = '[0-9a-f]{64}'$", "FROZEN_SHA256 = <sha>", t, flags=re.M), flags=re.M)
    ia = next(i for i, c in enumerate(a0["cells"]) if "FROZEN_B64 = '" in text(c))
    ib = next(i for i, c in enumerate(nb["cells"]) if "FROZEN_B64 = '" in text(c))
    print(f"outer pinned-sources cell (A0 {ia}, new {ib}) identical apart from the blob and its sha constant: {mask(text(a0['cells'][ia])) == mask(text(nb['cells'][ib]))}")
    report("frozen", [text(c) for c in frozen_cells(a0)], [text(c) for c in frozen_cells(nb)], full)
    if args.full:
        clip = lambda l: l if len(l) <= 400 else l[:200] + f" [... {len(l) - 400} chars clipped ...] " + l[-200:]      # the asset table and the base64 blob are single huge lines
        args.full.write_text("\n".join(clip(l) for l in "\n".join(full).splitlines()) + "\n")
        print("wrote", args.full, hashlib.sha256(args.full.read_bytes()).hexdigest()[:16])


if __name__ == "__main__":
    main()
