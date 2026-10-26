"""EXP024: sample the whole process tree of a local notebook run (PSS anon / file, RSS) every N seconds; writes a CSV and prints the peaks.

    rss_tree.py --match 'run_local_f.py.*--output .*RUN_NAME' --out FILE.csv [--interval 5]
The root is found by command-line match (first match wins, re-scanned until it exists); the sampler ends when the root exits.
"""
import argparse
import os
import re
import subprocess
import time


def children_of(pid_map, root):
    out, stack = [], [root]
    while stack:
        p = stack.pop()
        out.append(p)
        stack.extend(pid_map.get(p, []))
    return out


def snapshot():
    pid_map, cmd = {}, {}
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            with open(f"/proc/{d}/stat") as f:
                stat = f.read()
            ppid = int(stat.rsplit(")", 1)[1].split()[1])
            pid_map.setdefault(ppid, []).append(int(d))
            with open(f"/proc/{d}/cmdline", "rb") as f:
                cmd[int(d)] = f.read().replace(b"\0", b" ").decode(errors="replace")
        except Exception:
            continue
    return pid_map, cmd


def pss(pid):
    anon = file = rss = 0
    try:
        with open(f"/proc/{pid}/smaps_rollup") as f:
            for line in f:
                m = re.match(r"(Pss_Anon|Pss_File|Pss_Shmem|Rss):\s+(\d+) kB", line)
                if m:
                    k, v = m.group(1), int(m.group(2))
                    if k == "Pss_Anon":
                        anon += v
                    elif k in ("Pss_File", "Pss_Shmem"):
                        file += v
                    else:
                        rss += v
    except Exception:
        pass
    return anon, file, rss


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--interval", type=float, default=5.0)
    a = ap.parse_args()
    root = None
    while root is None:
        pid_map, cmd = snapshot()
        hits = [p for p, c in cmd.items() if re.search(a.match, c) and p != os.getpid() and "rss_tree.py" not in c]
        root = min(hits) if hits else None
        if root is None:
            time.sleep(2)
    peak = {"anon_gb": 0.0, "total_gb": 0.0, "rss_gb": 0.0}
    t0 = time.time()
    with open(a.out, "w") as f:
        f.write("t_s,n_procs,pss_anon_gb,pss_file_gb,rss_gb\n")
        while True:
            pid_map, cmd = snapshot()
            if root not in cmd:
                break
            tree = children_of(pid_map, root)
            an = fl = rs = 0
            for p in tree:
                x, y, z = pss(p)
                an, fl, rs = an + x, fl + y, rs + z
            row = (an / 1048576, fl / 1048576, rs / 1048576)
            f.write(f"{time.time() - t0:.0f},{len(tree)},{row[0]:.3f},{row[1]:.3f},{row[2]:.3f}\n")
            f.flush()
            peak["anon_gb"] = max(peak["anon_gb"], row[0])
            peak["total_gb"] = max(peak["total_gb"], row[0] + row[1])
            peak["rss_gb"] = max(peak["rss_gb"], row[2])
            time.sleep(a.interval)
    print("PEAKS", peak, flush=True)


if __name__ == "__main__":
    main()
