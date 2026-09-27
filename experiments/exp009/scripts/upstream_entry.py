"""Run a pinned upstream script with EXP009's torch compatibility modules."""

from __future__ import annotations

import runpy
import sys
import types
from pathlib import Path

from casmi_exp009 import pygmtools_compat, torch_scatter_compat


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("usage: upstream_entry.py SCRIPT [ARGS ...]")
    script = Path(sys.argv.pop(1)).resolve()
    sys.modules.setdefault("torch_scatter", torch_scatter_compat)
    sys.modules.setdefault("pygmtools", pygmtools_compat)
    sys.modules.setdefault("rdkit.Chem.Draw", types.ModuleType("rdkit.Chem.Draw"))
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
