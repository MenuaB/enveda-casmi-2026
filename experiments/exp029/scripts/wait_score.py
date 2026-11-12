"""EXP029: wait for one competition submission to leave PENDING, then write its row (status, public score, timestamps) and return.

    wait_score.py REF --label F0 --out manifests/score_f0.json [--poll-min 5] [--timeout-hours 12]

Polls `competition_submissions` every --poll-min minutes and logs each status change to the ledger (event `score_status`). The submission timestamp
(`date`) and the time the status was first seen complete give the hidden runtime bound; Kaggle exposes no end time, so that bound is up to one poll late.
The score is written only together with the status; reading it is the caller's step after the receipt checks (PLAN §5 rule 5).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_ops import COMPETITION, log, plain, retry  # noqa: E402

from kaggle.api.kaggle_api_extended import KaggleApi  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ref", type=int)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--poll-min", type=float, default=5)
    ap.add_argument("--timeout-hours", type=float, default=12)
    a = ap.parse_args()
    api = KaggleApi()
    api.authenticate()
    t0, last = time.time(), None
    while True:
        rows = [plain(s) for s in retry(lambda: api.competition_submissions(COMPETITION, page_size=100))]
        row = next((r for r in rows if int(r.get("ref") or 0) == a.ref), None)
        status = str((row or {}).get("status"))
        if status != last:
            last = status
            log("score_status", label=a.label, ref=a.ref, status=status)
        if row is not None and "PENDING" not in status.upper():
            seen = datetime.now(timezone.utc).isoformat(timespec="seconds")
            out = {"ref": a.ref, "label": a.label, "status": status, "public_score": row.get("publicScore"), "private_score": row.get("privateScore"),
                   "submitted_utc": row.get("date"), "first_seen_done_utc": seen, "poll_min": a.poll_min, "description": row.get("description"),
                   "error_description": row.get("errorDescription")}
            a.out.write_text(json.dumps(out, indent=1, default=str) + "\n")
            log("score_done", label=a.label, ref=a.ref, status=status, first_seen_done_utc=seen)
            return
        if time.time() - t0 > a.timeout_hours * 3600:
            log("score_wait_timeout", label=a.label, ref=a.ref, status=status)
            raise SystemExit(f"timeout after {a.timeout_hours} h, status {status}")
        time.sleep(a.poll_min * 60)


if __name__ == "__main__":
    main()
