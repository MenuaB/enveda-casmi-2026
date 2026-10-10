"""Assert two F-arm notebooks differ only in the guard's fixture-manifest hash (rehearsed vs final)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def main() -> None:
    a, b = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
    if len(a["cells"]) != len(b["cells"]):
        raise SystemExit("cell counts differ")
    differing = [i for i, (x, y) in enumerate(zip(a["cells"], b["cells"])) if x["source"] != y["source"]]
    for i in differing:
        x, y = "".join(a["cells"][i]["source"]), "".join(b["cells"][i]["source"])
        pattern = r'EXP017_ASSET_MANIFEST_SHA256 = "[0-9a-f]{64}"'
        if re.sub(pattern, "X", x) != re.sub(pattern, "X", y):
            raise SystemExit(f"cell {i} differs beyond the fixture manifest constant")
    print(json.dumps({"differing_cells": differing, "only_manifest_constant_differs": True}))


if __name__ == "__main__":
    main()
