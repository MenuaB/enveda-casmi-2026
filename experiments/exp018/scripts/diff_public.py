"""EXP018 B1: align each public notebook's code cells with a reference notebook and write per-cell unified diffs.

Usage: python -I diff_public.py REF.ipynb PUBLIC.ipynb OUT_DIR [--unwrap]
`--unwrap` strips the EXP017 `if not EXP017_FAST_COMMIT:` wrapper (and its indentation) from the reference first.
Markdown-looking cells (triple-quoted prose in code cells) are kept but labelled.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import sys
import textwrap
from pathlib import Path


def cells(path: Path, unwrap: bool) -> list[dict]:
    out = []
    for i, c in enumerate(json.loads(path.read_text())["cells"]):
        text = "".join(c["source"])
        if unwrap and text.startswith("if not EXP017_FAST_COMMIT:\n"):
            text = textwrap.dedent(text[len("if not EXP017_FAST_COMMIT:\n"):])
        if c["cell_type"] == "code" and text.strip():
            out.append({"index": i, "text": text, "sha": hashlib.sha256(text.encode()).hexdigest()[:10],
                        "prose": text.lstrip().startswith(("'''", '"""')) and "import" not in text[:200]})
    return out


def main() -> None:
    ref_path, pub_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    unwrap = "--unwrap" in sys.argv
    ref, pub = cells(ref_path, unwrap), cells(pub_path, False)
    out_dir.mkdir(parents=True, exist_ok=True)
    used, rows = set(), []
    report = []
    for p in pub:
        best, best_ratio = None, 0.0
        for r in ref:
            if r["index"] in used:
                continue
            ratio = difflib.SequenceMatcher(None, r["text"][:6000], p["text"][:6000], autojunk=False).quick_ratio()
            if ratio > best_ratio:
                best, best_ratio = r, ratio
        if best is not None and best_ratio >= 0.6:
            full = difflib.SequenceMatcher(None, best["text"], p["text"], autojunk=False).ratio()
            if full >= 0.6:
                used.add(best["index"])
            else:
                best = None
        else:
            best = None
        if best is None:
            rows.append((p["index"], None, 0.0, p))
            continue
        rows.append((p["index"], best["index"], full, p))
        diff = list(difflib.unified_diff(best["text"].splitlines(), p["text"].splitlines(),
                                         f"ref[{best['index']}]", f"pub[{p['index']}]", lineterm="", n=2))
        if diff:
            (out_dir / f"cell_pub{p['index']:02d}_vs_ref{best['index']:02d}.diff").write_text("\n".join(diff) + "\n")
        report.append({"pub_cell": p["index"], "ref_cell": best["index"], "ratio": round(full, 4), "identical": not diff,
                       "diff_lines": len(diff), "pub_sha": p["sha"], "ref_sha": best["sha"]})
    unmatched = [{"pub_cell": i, "chars": len(p["text"]), "prose": p["prose"], "sha": p["sha"], "head": p["text"][:120]}
                 for i, ref_i, _, p in rows if ref_i is None]
    ref_only = [{"ref_cell": r["index"], "chars": len(r["text"]), "head": r["text"][:100]} for r in ref if r["index"] not in used]
    summary = {"ref": str(ref_path), "pub": str(pub_path), "matched": report, "pub_unmatched": unmatched, "ref_unmatched": ref_only}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"matched": len(report), "identical": sum(r["identical"] for r in report),
                      "pub_unmatched": [(u["pub_cell"], u["chars"], u["prose"]) for u in unmatched],
                      "ref_unmatched": [(u["ref_cell"], u["chars"]) for u in ref_only]}))


if __name__ == "__main__":
    main()
