"""EXP024: Mirror parity on the 200 (query, candidate) pairs of the EXP017 parity set (79 queries: [M+H]+, [M-H]-, [M+Na]+, [M+NH4]+, [M-H2O+H]+, ... native spectra).

Reference: the EXP016 harness scorer (OnlineMirror, float64 re-computation) = `ref_online.json`. Candidates: the exp020-mirror-v2 runner on `items.json` with
  (a) the harness RDKit (2026.03.3 site) and the production arguments of the notebook stage (--adducts trained --workers 2, default atom batching)
  (b) the same with --batching fixed --bs 32 (the harness batch)
  (c) the Kaggle-style forward site (RDKit 2025.03.6) with the production arguments
Reports max / mean absolute difference, the share of pairs within 1e-6 and 1e-4, and the number of scored pairs.

    mirror_parity.py OUTDIR
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

P = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/mirror_pkg/parity")
PKG = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2")
SITE_HARNESS = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/mirror_pkg/site_nordkit")
SITE_KAGGLE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/runs/bench_g1i/ice_site")
WHEELS = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/casmi26-iceberg/wheels")
GPU_PY = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
items = json.load(open(P / "items.json"))
ref = json.load(open(P / "ref_online.json"))
ref_aligned = json.load(open(P / "ref_online_aligned.json"))
pairs = [(it["mid"], c) for it in items for c in it["cands"]]
assert len(pairs) == 200, len(pairs)
settings = {
    "a_harness_rdkit_production": (SITE_HARNESS, ["--adducts", "trained", "--workers", "2"]),
    "b_harness_rdkit_fixed32": (SITE_HARNESS, ["--adducts", "trained", "--workers", "2", "--batching", "fixed", "--bs", "32"]),
    "c_kaggle_site_production": (SITE_KAGGLE, ["--adducts", "trained", "--workers", "2"]),
}
report = {"pairs": len(pairs), "settings": {}}
for name, (site, extra) in settings.items():
    res = out / f"{name}.json"
    cmd = [GPU_PY, str(PKG / "gl_runner.py"), str(PKG), str(P / "items.json"), str(res), "--device", "cuda", "--site", str(site), "--wheels", str(WHEELS), "--quiet"] + extra
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (out / f"{name}.log").write_text(r.stdout)
    got = json.load(open(res))
    meta = json.load(open(str(res) + ".meta.json"))
    row = {"returncode": r.returncode, "seconds": round(time.time() - t0, 1), "status": meta.get("status"), "n_scored": meta.get("n_scored"), "rdkit": meta.get("rdkit"), "device": meta.get("device")}
    for rname, rr in (("ref_online", ref), ("ref_online_aligned", ref_aligned)):
        d, n_ref = [], 0
        for mid, smi in pairs:
            v = (got.get(mid) or {}).get(smi)
            x = rr.get(f"{mid}|{smi}")
            if x is None or x.get("f64") is None:
                continue
            n_ref += 1
            if v is None:
                d.append(np.inf)
            else:
                d.append(abs(float(v) - float(x["f64"])))
        d = np.asarray(d)
        row[rname] = {"compared": int(len(d)), "max_abs": float(np.max(d)) if len(d) else None, "mean_abs": float(np.mean(d)) if len(d) else None,
                      "within_1e-6": float(np.mean(d <= 1e-6)) if len(d) else None, "within_1e-4": float(np.mean(d <= 1e-4)) if len(d) else None,
                      "unscored_in_runner": int(np.sum(~np.isfinite(d)))}
    report["settings"][name] = row
    print(name, json.dumps(row), flush=True)
json.dump(report, open(out / "parity_report.json", "w"), indent=2)
