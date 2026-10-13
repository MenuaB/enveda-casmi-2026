"""EXP020: poll the three EXP020 submissions every 5 min, append every status change with a UTC timestamp to $D20/submission_events.jsonl, exit when all are COMPLETE/ERROR."""
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

PY = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"
OPS = str(Path(__file__).resolve().parent / "kaggle_ops.py")
EV = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/submission_events.jsonl")
REFS = {57150200: "FP1", 57150345: "MF1", 57151100: "GF1"}
last: dict = {}
while True:
    out = subprocess.run([PY, OPS, "submissions"], capture_output=True, text=True).stdout
    rows = {}
    for line in out.splitlines():
        try:
            d = json.loads(line)
            rows[d["ref"]] = d
        except Exception:
            pass
    for ref, name in REFS.items():
        d = rows.get(ref)
        if not d:
            continue
        key = (d["status"], d["publicScore"])
        if last.get(ref) != key:
            last[ref] = key
            with EV.open("a") as f:
                f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ref": ref, "candidate": name, "status": d["status"],
                                    "publicScore": d["publicScore"], "submitted": d["date"]}) + "\n")
    if all(last.get(r, ("",))[0] in ("COMPLETE", "ERROR") for r in REFS):
        break
    time.sleep(300)
