"""Reconcile, validate, submit, and monitor the one frozen EXP010 C notebook."""
from __future__ import annotations

import csv
import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi
from requests import HTTPError

ROOT = Path(__file__).resolve().parents[3]
BASE_EXP = ROOT / "experiments/exp010"
EXP = Path(os.environ.get("EXP010_STATE_ROOT", str(BASE_EXP)))
PRIVATE = Path(os.environ.get("EXP010_PRIVATE_ROOT", "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010"))
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
SLUG = os.environ.get("EXP010_KERNEL", "menoobedrosian/exp010-c-evidence-ranker")
VERSION = int(os.environ.get("EXP010_KERNEL_VERSION", "1"))
MESSAGE = os.environ.get("EXP010_SUBMISSION_MESSAGE", "EXP010 frozen C v1; learned fragmentation evidence ranker")
MODEL_DATASET = os.environ.get("EXP010_MODEL_DATASET", "menoobedrosian/exp010-c-ranker")


def as_json(value: object) -> dict[str, object]:
    return json.loads(str(value))


def save(path: Path, value: dict[str, object]) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def event(path: Path, kind: str, **values: object) -> None:
    row = {"utc": datetime.now(timezone.utc).isoformat(), "event": kind, **values}
    with path.open("a") as stream:
        stream.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)


def validate(folder: Path) -> dict[str, object]:
    submission = folder / "submission.csv"
    receipt = json.loads((folder / "exp010_receipt.json").read_text())
    actual = hashlib.sha256(submission.read_bytes()).hexdigest()
    if receipt["arm"] != "C" or receipt["submission_sha256"] != actual:
        raise RuntimeError("Kaggle receipt/submission hash mismatch")
    with submission.open() as stream:
        rows = list(csv.DictReader(stream))
    with (ROOT / "data/raw/release-34c45718efeb03b9/sample_submission.csv").open() as stream:
        expected = [row["molecule_id"] for row in csv.DictReader(stream)]
    if [row["molecule_id"] for row in rows] != expected or len(rows) != len(set(expected)):
        raise RuntimeError("Kaggle submission IDs do not match the official sample")
    if any(not 1 <= len(row["smiles"].split(";")) <= 25 for row in rows):
        raise RuntimeError("Kaggle submission has an invalid top-25 row")
    return {"rows": len(rows), "sha256": actual, "diagnostics": receipt["diagnostics"]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--push", action="store_true", help="push the frozen built notebook exactly once")
    args = parser.parse_args()
    state_path = EXP / "manifests/live_c_correction_v1.json"
    ledger = EXP / "manifests/events_c_correction_v1.jsonl"
    state: dict[str, object] = json.loads(state_path.read_text()) if state_path.exists() else {"slug": SLUG, "version": VERSION}
    if (state["slug"], state["version"]) != (SLUG, VERSION):
        raise RuntimeError("refusing to monitor a different deployment")
    api = KaggleApi()
    api.authenticate()
    if args.push and not state.get("kernel_pushed"):
        assets = PRIVATE / "deployment_assets/c_ranker"
        if not state.get("model_dataset"):
            try:
                response = api.dataset_create_new(str(assets), public=False, quiet=True)
                state["model_dataset"] = {"action": "created", "response": as_json(response)}
            except HTTPError as exc:
                if exc.response is None or exc.response.status_code != 409:
                    raise
                response = api.dataset_create_version(str(assets), "EXP010 frozen C ranker", quiet=True)
                state["model_dataset"] = {"action": "versioned", "response": as_json(response)}
            save(state_path, state)
            event(ledger, "model_dataset", dataset=MODEL_DATASET, **state["model_dataset"])
        response = as_json(api.kernels_push(str(PRIVATE / "notebooks/c")))
        # Kaggle may normalize an id from notebook metadata.  Persist the
        # authoritative slug returned by the push rather than polling a stale
        # requested spelling.
        pushed_ref = str(response.get("ref", "")).strip("/")
        if pushed_ref.startswith("code/"):
            pushed_ref = pushed_ref.removeprefix("code/")
        if pushed_ref:
            state["slug"] = pushed_ref
        state["kernel_pushed"] = response
        save(state_path, state)
        event(ledger, "kernel_pushed", **response)
    started = time.monotonic()
    while time.monotonic() - started < 6 * 3600:
        submissions = [as_json(item) for item in api.competition_submissions(COMPETITION, page_size=20)]
        existing = [item for item in submissions if item.get("description") == MESSAGE]
        if existing:
            submission = existing[0]
            compact = {key: submission.get(key) for key in ("ref", "status", "publicScore", "errorDescription")}
            if compact != state.get("submission"):
                state["submission"] = compact
                event(ledger, "submission_status", **compact)
            score = submission.get("publicScore")
            if score not in (None, ""):
                state["score"] = float(score)
                save(state_path, state)
                event(ledger, "score", score=state["score"], submission_id=submission.get("ref"))
                return
            if submission.get("status") in {"ERROR", "FAILED", "CANCELLED"}:
                state["terminal_error"] = compact
                save(state_path, state)
                event(ledger, "submission_failed", **compact)
                return
            save(state_path, state)
            time.sleep(60)
            continue
        status = as_json(api.kernels_status(SLUG))
        if status != state.get("kernel_status"):
            state["kernel_status"] = status
            save(state_path, state)
            event(ledger, "kernel_status", **status)
        if status.get("status") in {"ERROR", "CANCELLED"}:
            state["terminal_error"] = status
            save(state_path, state)
            event(ledger, "kernel_failed", **status)
            return
        if status.get("status") == "COMPLETE":
            folder = PRIVATE / "runs/kaggle_c_correction_v1"
            if not (folder / "exp010_receipt.json").exists():
                api.kernels_output(f"{SLUG}/{VERSION}", str(folder),
                                   file_pattern=r"(submission\.csv|exp010_receipt\.json|.*\.log)$")
            state["validation"] = validate(folder)
            if not state.get("submit_requested"):
                # Reconciling the description above prevents duplicate submits
                # after an ambiguous API response.
                accepted = [item for item in submissions if str(item.get("description", "")).startswith("EXP010 frozen C")]
                if len(accepted) >= 3:
                    raise RuntimeError("EXP010 accepted-submission budget exhausted before C submit")
                state["submit_requested"] = True
                save(state_path, state)
                response = as_json(api.competition_submit_code("submission.csv", MESSAGE, COMPETITION, SLUG, VERSION, quiet=True))
                state["submit_response"] = response
                save(state_path, state)
                event(ledger, "submitted", **response)
        time.sleep(60)
    event(ledger, "monitor_timebox", detail="Inspect saved state; pending work remains resumable.")


if __name__ == "__main__":
    main()
