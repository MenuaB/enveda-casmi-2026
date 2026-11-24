"""Quota-aware Kaggle operations with an append-only ledger (EXP031 copy of experiments/exp030/scripts/kaggle_ops.py; only the ledger path differs).

Subcommands: quota | push | wait | submit | submissions.
Every push reads the live quota first and refuses to proceed when used+reserved
already exceeds the weekly allowance (the refusal is recorded; no CPU fallback).
GPU-seconds are logged before and after each push/commit.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from kaggle.api.kaggle_api_extended import KaggleApi

COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
LEDGER = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/ledger.jsonl")


def seconds(value: Any) -> float:
    """Kaggle formats durations as '21600s', '270.85.0s' or '77649.955217.0s' (a float plus '.0s')."""
    text = str(value).strip()
    if text.endswith("s"):
        text = text[:-1]
    if text.endswith(".0") and text.count(".") > 1:
        text = text[:-2]
    return float(text or 0)


def plain(value: object) -> Any:
    return json.loads(str(value))


def log(kind: str, **values: object) -> dict:
    row = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": kind, **values}
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as stream:
        stream.write(json.dumps(row, sort_keys=True, default=str) + "\n")
    print(json.dumps(row, default=str), flush=True)
    return row


def quota(api: KaggleApi) -> dict:
    raw = plain(api.quota_view())
    gpu = raw["gpuQuota"]
    return {
        "gpu_used_s": seconds(gpu["timeUsed"]), "gpu_reserved_s": seconds(gpu["timeReserved"]),
        "gpu_allowed_s": seconds(gpu["totalTimeAllowed"]), "refresh": raw["quotaRefreshTime"],
        "pay_to_scale": gpu.get("isPayToScaleEnabled"),
    }


def retry(call, attempts: int = 6):
    delay = 20
    for attempt in range(attempts):
        try:
            return call()
        except Exception as error:  # rate limits surface as HTTPError 429
            if "429" not in str(error) or attempt == attempts - 1:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 240)


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("quota")
    push = sub.add_parser("push")
    push.add_argument("folder", type=Path)
    push.add_argument("--label", required=True)
    wait = sub.add_parser("wait")
    wait.add_argument("slug")
    wait.add_argument("--label", required=True)
    wait.add_argument("--timeout-hours", type=float, default=6.0)
    submit = sub.add_parser("submit")
    submit.add_argument("slug")
    submit.add_argument("version", type=int)
    submit.add_argument("--message", required=True)
    submit.add_argument("--label", required=True)
    submit.add_argument("--receipt", type=Path, required=True, help="manifests/presubmit_submit.json written by presubmit_f0.py submit (all checks passed, same slug and version)")
    sub.add_parser("submissions")
    args = parser.parse_args()
    api = KaggleApi()
    api.authenticate()

    if args.cmd == "quota":
        log("quota", **quota(api))
    elif args.cmd == "push":
        before = quota(api)
        log("quota_before_push", label=args.label, **before)
        if before["gpu_used_s"] + before["gpu_reserved_s"] >= before["gpu_allowed_s"]:
            log("push_refused_locally_quota_exhausted", label=args.label)
            raise SystemExit("quota exhausted; not pushing (no CPU fallback, no purchase)")
        try:
            response = plain(retry(lambda: api.kernels_push(str(args.folder))))
        except Exception as error:
            body = getattr(getattr(error, "response", None), "text", None)   # Kaggle's own reason (a 400 says nothing else)
            log("push_error", label=args.label, error=repr(error)[:600], body=(body or "")[:800])
            raise SystemExit(f"push failed: {error!r}")
        log("push_response", label=args.label, response=response)
        if response.get("versionNumber") is None or response.get("error"):
            log("push_refused", label=args.label, response=response, quota=quota(api))
            raise SystemExit("Kaggle did not create a version; recorded the exact response")
    elif args.cmd == "wait":
        started, last = time.monotonic(), None
        while time.monotonic() - started < args.timeout_hours * 3600:
            status = plain(retry(lambda: api.kernels_status(args.slug)))
            if status != last:
                last = status
                log("kernel_status", label=args.label, slug=args.slug, **status)
            if status.get("status") in {"COMPLETE", "ERROR", "CANCELLED"}:
                log("quota_after_commit", label=args.label, wall_s=round(time.monotonic() - started), **quota(api))
                return
            time.sleep(30)
        log("wait_timeout", label=args.label, hours=args.timeout_hours)
    elif args.cmd == "submit":
        rec = json.loads(args.receipt.read_text()) if args.receipt.is_file() else {}
        if not (rec.get("stage") == "submit" and rec.get("all_ok") is True and rec.get("slug") == args.slug and rec.get("version") == args.version and time.time() - rec.get("created_epoch", 0) < 6 * 3600):
            log("submit_refused_no_valid_receipt", label=args.label, slug=args.slug, version=args.version, receipt=str(args.receipt))
            raise SystemExit("refused: no passing, recent presubmit receipt for this slug and version (run presubmit_f0.py submit)")
        response = plain(retry(lambda: api.competition_submit_code(
            "submission.csv", args.message, COMPETITION, args.slug, args.version, quiet=True)))
        log("submitted", label=args.label, slug=args.slug, version=args.version, message=args.message, response=response)
    elif args.cmd == "submissions":
        for item in api.competition_submissions(COMPETITION, page_size=100):
            row = plain(item)
            print(json.dumps({k: row.get(k) for k in ("ref", "description", "status", "publicScore", "date")}))


if __name__ == "__main__":
    sys.exit(main())
