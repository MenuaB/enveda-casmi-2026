"""Minimal scheduler test runner; keeps EXP014's runtime environment unchanged."""

from __future__ import annotations

import inspect
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import test_fastpath
import test_probes


def main() -> None:
    tests = [
        value
        for module in (test_probes, test_fastpath)
        for name, value in inspect.getmembers(module, inspect.isfunction)
        if name.startswith("test_") and value.__module__ == module.__name__
    ]
    started = time.monotonic()
    for test in tests:
        test()
        print(f"PASS {test.__name__}", flush=True)
    print(f"{len(tests)} passed in {time.monotonic() - started:.3f}s")


if __name__ == "__main__":
    main()
