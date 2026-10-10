"""Assert two F-arm notebooks differ only in the guard's fixture-manifest hash (rehearsed vs final)."""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path


def main() -> None:
    a, b = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
    if len(a["cells"]) != len(b["cells"]):
        raise SystemExit("cell counts differ")
    differing = [i for i, (x, y) in enumerate(zip(a["cells"], b["cells"])) if x["source"] != y["source"]]
    smoke_cells = []
    for i in differing:
        x, y = "".join(a["cells"][i]["source"]), "".join(b["cells"][i]["source"])
        if "verify the private Mirror dataset" in x and "verify the private Mirror dataset" in y:
            smoke_cells.append(i)  # dataset-mount verification cell (not scientific code)
            continue
        if "EXP017 Mirror smoke" in x and "EXP017 Mirror smoke" in y:
            smoke_cells.append(i)  # fast-commit-only cell (never executed by a full-path rehearsal)
            continue
        pattern = r'EXP017_ASSET_MANIFEST_SHA256 = "[0-9a-f]{64}"'

        def norm(text: str) -> str:
            text = re.sub(pattern, "X", text)

            def canon(match):
                expr = match.group(1).strip()
                if expr.startswith("set(") and expr.endswith(")"):
                    expr = expr[4:-1]
                return "MIRROR_ADDUCTS = " + repr(sorted(ast.literal_eval(expr)))

            # a set literal's element order is not semantic (older builds used repr(set(...)))
            return re.sub(r"MIRROR_ADDUCTS = (.*?)(?=   #)", canon, text)

        if norm(x) != norm(y):
            raise SystemExit(f"cell {i} differs beyond the fixture manifest constant")
    print(json.dumps({"differing_cells": differing, "fast_commit_only_smoke_cells": smoke_cells,
                     "scientific_cells_identical_except_manifest_constant_and_set_order": True}))


if __name__ == "__main__":
    main()
