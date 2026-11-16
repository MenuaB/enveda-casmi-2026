"""EXP030 Part A2 (copied from EXP029; --dest-root added so a re-pull never overwrites the pinned copies): pull public notebooks (latest version, the only one the API serves) into their own directories as untrusted data, hash them, and read what their text states.

    pull_sources.py REF [REF ...] [--out manifests/pulled_sources.json]

Each notebook goes to CASMI_Experiment_030/sources/<owner>__<slug>/ (the .ipynb + kernel-metadata.json). Nothing is executed. Per notebook: sha256, cell counts, code sha256 (code cells only,
concatenated, so byte-identical code can be detected across forks), attached sources from the metadata, and the score / submission statements found in the text
(numbers 0.4xx / 0.5xx near "LB", "public", "score"; 8-digit submission ids). Appends to the manifest by ref.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
REPO = Path(__file__).resolve().parents[3]
SCORE_CTX = re.compile(r"(?i)(?:lb|public|score|scored|leaderboard|pb)[^\n]{0,60}?(?<![0-9])(0\.(?:4[5-9][0-9]|5[0-9]{2}))(?![0-9])|(?<![0-9])(0\.(?:4[5-9][0-9]|5[0-9]{2}))(?![0-9])[^\n]{0,30}?(?i:lb|public|leaderboard)")
SUB_ID = re.compile(r"(?<![0-9])(5[6-9][0-9]{6})(?![0-9])")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_nb(path: Path) -> dict:
    nb = json.loads(path.read_text())
    cells = nb.get("cells", [])
    src = lambda c: "".join(c.get("source", [])) if isinstance(c.get("source"), list) else str(c.get("source", ""))
    code = [src(c) for c in cells if c.get("cell_type") == "code"]
    md = [src(c) for c in cells if c.get("cell_type") == "markdown"]
    text = "\n".join(md + code)
    scores = sorted({m.group(1) or m.group(2) for m in SCORE_CTX.finditer(text)})
    subs = sorted(set(SUB_ID.findall(text)))
    return {"cells": len(cells), "code_cells": len(code), "markdown_cells": len(md), "code_sha256": sha("\n#----\n".join(code).encode()),
            "code_cell_sha256": [sha(c.encode())[:16] for c in code], "stated_scores": scores, "submission_ids": subs, "chars": len(text)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("refs", nargs="+")
    ap.add_argument("--out", type=Path, default=REPO / "experiments/exp030/manifests/pulled_sources.json")
    ap.add_argument("--dest-root", type=Path, required=True, help="new directory; the pinned copies in sources/ are never touched")
    a = ap.parse_args()
    api = KaggleApi()
    api.authenticate()
    doc = json.loads(a.out.read_text()) if a.out.exists() else {}
    for ref in a.refs:
        owner, slug = ref.split("/")
        dest = a.dest_root / f"{owner}__{slug}"
        if dest.exists() and any(dest.iterdir()):
            raise SystemExit(f"refusing to overwrite {dest}")
        dest.mkdir(parents=True, exist_ok=True)
        row = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "dir": str(dest)}
        try:
            api.kernels_pull(ref, path=str(dest), metadata=True)
            files = sorted(p for p in dest.iterdir() if p.is_file())
            row["files"] = {p.name: {"bytes": p.stat().st_size, "sha256": sha(p.read_bytes())} for p in files}
            nbs = [p for p in files if p.suffix in (".ipynb", ".py")]
            meta = json.loads((dest / "kernel-metadata.json").read_text()) if (dest / "kernel-metadata.json").exists() else {}
            row["metadata"] = {k: meta.get(k) for k in ("id", "title", "code_file", "language", "kernel_type", "is_private", "enable_gpu", "enable_internet",
                                                         "dataset_sources", "competition_sources", "kernel_sources", "model_sources", "machine_shape")}
            if nbs and nbs[0].suffix == ".ipynb":
                row["notebook"] = nbs[0].name
                row.update(read_nb(nbs[0]))
            elif nbs:
                row["notebook"] = nbs[0].name
                row["code_sha256"] = sha(nbs[0].read_bytes())
        except Exception as e:  # recorded, not fatal: one unpullable source must not stop the survey
            row["error"] = repr(e)[:300]
        doc[ref] = row
        print(ref, {k: row.get(k) for k in ("notebook", "cells", "stated_scores", "submission_ids", "error")})
    a.out.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
