"""EXP030 (copied from EXP025, ledger under CASMI_Experiment_030): create / inspect a PRIVATE Kaggle dataset from a folder holding dataset-metadata.json (the candidate's visible-fixture dataset).

    kaggle_dataset.py create DIR      private dataset (never public), logged to the EXP025 ledger
    kaggle_dataset.py status SLUG     e.g. menoobedrosian/exp019-fixture-r
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

LEDGER = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/ledger.jsonl")


def log(kind: str, **values: object) -> None:
    row = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": kind, **values}
    with LEDGER.open("a") as f:
        f.write(json.dumps(row, sort_keys=True, default=str) + "\n")
    print(json.dumps(row, default=str), flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create")
    c.add_argument("folder", type=Path)
    v = sub.add_parser("version")
    v.add_argument("folder", type=Path)
    v.add_argument("--notes", required=True)
    s = sub.add_parser("status")
    s.add_argument("slug")
    a = ap.parse_args()
    api = KaggleApi()
    api.authenticate()
    if a.cmd == "version":
        meta = json.loads((a.folder / "dataset-metadata.json").read_text())
        resp = api.dataset_create_version(str(a.folder), a.notes, quiet=True, convert_to_csv=False, delete_old_versions=False, dir_mode="zip")
        log("dataset_version", slug=meta["id"], notes=a.notes, response=str(resp)[:400])
        return 0
    if a.cmd == "create":
        meta = json.loads((a.folder / "dataset-metadata.json").read_text())
        resp = api.dataset_create_new(str(a.folder), public=False, quiet=True, convert_to_csv=False, dir_mode="zip")
        log("dataset_create", slug=meta["id"], response=str(resp)[:400])
        try:
            for _ in range(40):
                st = str(api.dataset_status(meta["id"]))
                if st.lower() in ("ready", "datasetstatus.ready"):
                    break
                time.sleep(15)
            log("dataset_status", slug=meta["id"], status=str(api.dataset_status(meta["id"])))
        except Exception as e:  # the status endpoint answers 403 for brand-new datasets
            log("dataset_status_unavailable", slug=meta["id"], error=repr(e)[:200])
    else:
        log("dataset_status", slug=a.slug, status=str(api.dataset_status(a.slug)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
