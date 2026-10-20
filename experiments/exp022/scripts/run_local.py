"""EXP022: run a packaged observation or deep-probe notebook locally (EXP017's run_local_f.py, full path) while sampling the memory of the whole process tree.

Samples every `--interval` seconds: summed RSS and summed PSS (shared mmap pages counted once) over all descendants, into <output>/ram_samples.csv, and writes
<output>/ram_summary.json (peak RSS/PSS, wall) after the run. The probe cell's receipt carries epoch_start/epoch_end, so the peak before the cell and during it can be split.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def children_map() -> dict[int, list[int]]:
    tree: dict[int, list[int]] = {}
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            stat = open(f"/proc/{entry}/stat").read()
            ppid = int(stat.rsplit(")", 1)[1].split()[1])
        except Exception:
            continue
        tree.setdefault(ppid, []).append(int(entry))
    return tree


def descendants(root: int) -> list[int]:
    tree, out, stack = children_map(), [], [root]
    while stack:
        pid = stack.pop()
        out.append(pid)
        stack.extend(tree.get(pid, []))
    return out


def mem_mb(pid: int) -> tuple[float, float]:
    rss = pss = 0.0
    try:
        rss = int(open(f"/proc/{pid}/statm").read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 2**20
        for line in open(f"/proc/{pid}/smaps_rollup"):
            if line.startswith("Pss:"):
                pss = int(line.split()[1]) / 1024
                break
    except Exception:
        pass
    return rss, pss


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--notebook", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--interval", type=float, default=3.0)
    parser.add_argument("--force-full", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(REPO / "experiments/exp017/scripts/run_local_f.py"), "--input-root", str(args.input_root), "--notebook", str(args.notebook), "--output", str(args.output)]
    if args.force_full:
        cmd.append("--force-full")
    stop = threading.Event()
    samples: list[tuple[float, float, float, int]] = []
    process = subprocess.Popen(cmd)

    def sample() -> None:
        while not stop.is_set():
            pids = descendants(process.pid)
            rss = pss = 0.0
            for pid in pids:
                a, b = mem_mb(pid)
                rss, pss = rss + a, pss + b
            samples.append((time.time(), rss, pss, len(pids)))
            stop.wait(args.interval)

    thread = threading.Thread(target=sample, daemon=True)
    thread.start()
    started = time.time()
    code = process.wait()
    stop.set()
    thread.join()
    with (args.output / "ram_samples.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["epoch", "rss_mb", "pss_mb", "processes"])
        writer.writerows(samples)
    summary = {"returncode": code, "wall_s": round(time.time() - started, 1), "samples": len(samples),
               "peak_rss_mb": round(max((s[1] for s in samples), default=0)), "peak_pss_mb": round(max((s[2] for s in samples), default=0)),
               "epoch_start": started, "epoch_end": time.time()}
    (args.output / "ram_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))
    raise SystemExit(code)


if __name__ == "__main__":
    main()
