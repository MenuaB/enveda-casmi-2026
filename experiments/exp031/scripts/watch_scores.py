"""EXP031: wait until at least --done of the day's EXP031 submissions have left PENDING, then print the day's rows and return.
Run it in the background right after the submissions (the harness notifies when it returns).   watch_scores.py --day 2026-11-17 --done 5
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_ops import COMPETITION, log, plain, retry  # noqa: E402
from kaggle.api.kaggle_api_extended import KaggleApi  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--day", required=True)
ap.add_argument("--done", type=int, required=True)
ap.add_argument("--poll-min", type=float, default=5)
ap.add_argument("--timeout-hours", type=float, default=14)
a = ap.parse_args()
api = KaggleApi()
api.authenticate()
t0 = time.time()
while True:
    rows = [plain(s) for s in retry(lambda: api.competition_submissions(COMPETITION, page_size=100))]
    mine = [r for r in rows if str(r.get("date", ""))[:10] == a.day and str(r.get("description", "")).startswith("EXP031")]
    fin = [r for r in mine if "PENDING" not in str(r.get("status")).upper()]
    if len(fin) >= a.done or time.time() - t0 > a.timeout_hours * 3600:
        break
    time.sleep(a.poll_min * 60)
for r in sorted(mine, key=lambda r: str(r["date"])):
    print(json.dumps({k: r.get(k) for k in ("ref", "date", "status", "publicScore", "description")}, default=str)[:300])
log("scores_seen", day=a.day, finished=len(fin), rows=[{k: r.get(k) for k in ("ref", "status", "publicScore")} for r in mine])
