#!/usr/bin/env python3
"""Disk and compute used by EXP015 (sacct for jobs named exp015-*; du for the data trees). Writes manifests/usage.json."""
import json, os, subprocess, re
def hms(s):
    d = 0
    if "-" in s: d, s = s.split("-")
    p = [float(x) for x in s.split(":")]; p = [0] * (3 - len(p)) + p
    return int(d) * 86400 + p[0] * 3600 + p[1] * 60 + p[2]
out = subprocess.check_output(["sacct", "-u", os.environ.get("USER", "mbedrosian"), "-S", "2026-10-06", "-X", "-n", "-P", "-o", "JobID,JobName,Elapsed,AllocCPUS,AllocTRES,State"], text=True)
cpu_h = gpu_h = 0.0; njobs = 0; gpu_jobs = 0; peak_gpus = 0
for l in out.splitlines():
    jid, name, el, cpus, tres, st = l.split("|")
    if not name.startswith("exp015"): continue
    njobs += 1; s = hms(el); cpu_h += s * int(cpus) / 3600
    m = re.search(r"gres/gpu=(\d+)", tres)
    if m: gpu_h += s * int(m.group(1)) / 3600; gpu_jobs += 1
du = lambda p: int(subprocess.check_output(["du", "-sb", p], text=True).split()[0])
A = "/mnt/weka/mbedrosian/data/enveda-casmi-2026"
disk = {"CASMI_Experiment_015": du(A + "/CASMI_Experiment_015"), "external_v2": du(A + "/external_v2")}
json.dump(dict(slurm_jobs=njobs, cpu_hours=round(cpu_h, 1), gpu_hours=round(gpu_h, 2), gpu_node_days_h100x8=round(gpu_h / 192, 3), gpu_jobs=gpu_jobs,
               disk_bytes=disk, disk_tb=round(sum(disk.values()) / 1e12, 3), note="gpu_hours = GPU-allocated hours (idle GPU time while CPU-bound fingerprinting included)"),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "manifests", "usage.json"), "w"), indent=1)
print(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "manifests", "usage.json")).read())
