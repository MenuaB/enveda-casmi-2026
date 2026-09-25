"""Persistent single-controller Slurm watcher for EXP006.

Adapted from EXP005: queue disappearance is never treated as success without a
terminal accounting state.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

from .core import atomic_json


def command(*args: str) -> str:
    return subprocess.run(args, text=True, capture_output=True, check=False).stdout.strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--job", required=True)
    parser.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    lock = args.state.with_suffix(".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise SystemExit(f"watcher already owns {lock}") from exc
    try:
        with os.fdopen(descriptor, "w") as handle:
            handle.write(str(os.getpid()))
        cursor = 0
        previous = None
        while True:
            queue = command("squeue", "-h", "-j", args.job, "-o", "%T|%M|%R")
            accounting = command("sacct", "-n", "-X", "-j", args.job, "--format=JobIDRaw,State,ExitCode,Elapsed,AllocTRES")
            state = {"job_id": args.job, "queue": queue, "accounting": accounting,
                     "checked_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event_cursor": cursor}
            comparable = json.dumps({"queue": queue, "accounting": accounting}, sort_keys=True)
            if comparable != previous:
                cursor += 1
                state["event_cursor"] = cursor
                atomic_json(args.state, state)
                previous = comparable
            terminal = any(token in accounting for token in ("COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "OUT_OF_MEMORY"))
            if terminal and not queue:
                return
            time.sleep(120 if queue else 300)
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
