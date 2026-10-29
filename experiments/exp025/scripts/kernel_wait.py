"""Block until every named Kaggle kernel's latest run is COMPLETE/ERROR/CANCELLED; print one line per status change. Usage: kernel_wait.py owner/slug [owner/slug ...]"""
import json
import sys
import time

from kaggle.api.kaggle_api_extended import KaggleApi

api = KaggleApi()
api.authenticate()
pending, last = set(sys.argv[1:]), {}
while pending:
    for slug in sorted(pending):
        status = json.loads(str(api.kernels_status(slug)))
        if last.get(slug) != status.get("status"):
            last[slug] = status.get("status")
            print(time.strftime("%H:%M:%S"), slug, status.get("status"), status.get("failureMessage") or "", flush=True)
        if status.get("status") in {"COMPLETE", "ERROR", "CANCELLED"}:
            pending.discard(slug)
    if pending:
        time.sleep(30)
