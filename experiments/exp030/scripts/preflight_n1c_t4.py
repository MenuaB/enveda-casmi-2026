"""EXP030 Part B preflight (b): the N-1c cell (our audited copy, verbatim function) on F0's real 400-molecule T4 rehearsal outputs.

    preflight_n1c_t4.py --out manifests/preflight_n1c_t4.json

Input: CASMI_Experiment_029/kaggle_out/f0_t4/submission_pre_apex_extlib.csv (the list N-1c sees: written by the overlay before it acts; = submission.csv there, 0 promotions)
and the visible test.parquet the rehearsal read (spectra only; no label is read). For LAM .25 (N1) and .35 (N1b): the verbatim cell's output, its seconds, and the refactor's
parity (identical lists). PLAN 2.1 (b): fail above 600 s.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import n1c_audited as N  # noqa: E402

T4 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/kaggle_out/f0_t4")
TEST = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition/test.parquet")
PINNED = "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/sources/alexchilton__casmi26-lb-0-488-peaks-to-structures-network/casmi26-lb-0-488-peaks-to-structures-network.ipynb"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    t0 = time.time()
    sub = T4 / "submission_pre_apex_extlib.csv"
    v = N.verify(PINNED)
    p = N.parity(str(sub), str(TEST), lams=(0.25, 0.35))
    worst = max(p[k]["cell_seconds"] for k in p if k.startswith("LAM"))
    rec = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "input_submission": str(sub), "input_sha256": hashlib.sha256(sub.read_bytes()).hexdigest(),
           "test": str(TEST), "test_sha256": hashlib.sha256(TEST.read_bytes()).hexdigest(), "audited_copy": v, "parity": p, "worst_cell_seconds": worst,
           "bar_seconds": 600, "ok": bool(v["ok"] and p["ok"] and worst <= 600), "wall_s": round(time.time() - t0, 1)}
    a.out.write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1))
    sys.exit(0 if rec["ok"] else 1)


if __name__ == "__main__":
    main()
