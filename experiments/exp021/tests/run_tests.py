"""Minimal test runner (no pytest in the harness env). Usage: python experiments/exp021/tests/run_tests.py"""

from __future__ import annotations

import inspect
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_probes  # noqa: E402


def main() -> None:
    tests = [v for n, v in inspect.getmembers(test_probes, inspect.isfunction) if n.startswith("test_") and v.__module__ == test_probes.__name__]
    started = time.monotonic()
    failed = 0
    for test in tests:
        try:
            test()
            print(f"PASS {test.__name__}", flush=True)
        except Exception as error:  # noqa: BLE001
            failed += 1
            import traceback
            traceback.print_exc()
            print(f"FAIL {test.__name__}: {error!r}", flush=True)
    print(f"{len(tests) - failed}/{len(tests)} passed in {time.monotonic() - started:.1f}s")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
