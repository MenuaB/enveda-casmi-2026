#!/usr/bin/env python3
"""Resumable downloader. usage: fetch.py ITEM URL [URL...] --dest DIR [--licence L] [--note N]
Uses curl -C - with retries; writes SOURCE.json (url, access date, bytes, sha256, licence)."""
import argparse, hashlib, json, os, subprocess, sys, time, datetime
ap = argparse.ArgumentParser()
ap.add_argument("item"); ap.add_argument("urls", nargs="+")
ap.add_argument("--root", default="/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2")
ap.add_argument("--licence", default="UNKNOWN"); ap.add_argument("--note", default="")
ap.add_argument("--quarantine", action="store_true")
a = ap.parse_args()
d = os.path.join(a.root, "quarantine" if a.quarantine else "", a.item); os.makedirs(d, exist_ok=True)
files = []
for u in a.urls:
    fn = os.path.join(d, u.split("?")[0].rstrip("/").split("/")[-1] if "/content" not in u else u.split("/files/")[1].split("/content")[0])
    for t in range(20):
        r = subprocess.run(["curl", "-sSfL", "-C", "-", "--retry", "5", "--retry-delay", "10", "-o", fn, u])
        if r.returncode in (0, 33): break   # 33: range error when already complete
        time.sleep(30)
    else:
        print("FAILED", u, file=sys.stderr); sys.exit(1)
    h = hashlib.sha256()
    with open(fn, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    files.append({"url": u, "file": os.path.basename(fn), "bytes": os.path.getsize(fn), "sha256": h.hexdigest()})
json.dump({"item": a.item, "access_date": datetime.date.today().isoformat(), "licence": a.licence,
           "note": a.note, "filter": None, "files": files}, open(os.path.join(d, "SOURCE.json"), "w"), indent=1)
print("DONE", a.item, sum(f["bytes"] for f in files))
