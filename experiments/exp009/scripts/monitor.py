"""Persistently monitor, validate, and submit frozen EXP009 notebook versions."""

import argparse
import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp009"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")
COMP = "enveda-CASMI26-molecule-id-mass-spectra"


def event(ledger: Path, kind: str, **values) -> None:
    row = {"utc": datetime.now(timezone.utc).isoformat(), "event": kind, **values}
    with ledger.open("a") as output:
        output.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)


def save(path: Path, state: dict) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2) + "\n")
    temporary.replace(path)


def as_json(value):
    return json.loads(str(value))


def validate(arm: str, folder: Path) -> dict:
    submission = folder / "submission.csv"
    receipt = json.loads((folder / "exp009_receipt.json").read_text())
    digest = hashlib.sha256(submission.read_bytes()).hexdigest()
    assert receipt["arm"] == arm.upper()
    assert receipt["submission_sha256"] == digest
    with submission.open() as source:
        reader = csv.DictReader(source)
        assert reader.fieldnames == ["molecule_id", "smiles"]
        rows = list(reader)
    sample = ROOT / "data/raw/release-34c45718efeb03b9/sample_submission.csv"
    with sample.open() as source:
        expected = [row["molecule_id"] for row in csv.DictReader(source)]
    assert [row["molecule_id"] for row in rows] == expected
    assert len(set(expected)) == len(expected) == receipt["rows"]
    assert all(1 <= len(row["smiles"].split(";")) <= 25 for row in rows)
    return {"rows": len(rows), "sha256": digest, "diagnostics": receipt["diagnostics"]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=("g", "t"), required=True)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--version", type=int, required=True)
    parser.add_argument("--hours", type=float, default=6.0)
    args = parser.parse_args()
    state_path = EXP / "manifests" / f"live_{args.arm}_v{args.version}.json"
    ledger = EXP / "manifests" / f"events_{args.arm}_v{args.version}.jsonl"
    state = json.loads(state_path.read_text()) if state_path.exists() else {
        "arm": args.arm.upper(), "slug": args.slug, "version": args.version
    }
    assert (state["slug"], state["version"]) == (args.slug, args.version)
    message = f"EXP009 frozen {args.arm.upper()} v{args.version}; learned fragmentation"
    api = KaggleApi()
    api.authenticate()
    started = time.monotonic()
    while time.monotonic() - started < args.hours * 3600:
        submissions = [as_json(item) for item in api.competition_submissions(COMP, page_size=20)]
        existing = [item for item in submissions if item.get("description") == message]
        if existing:
            submission = existing[0]
            compact = {key: submission.get(key) for key in
                       ("ref", "status", "publicScore", "errorDescription")}
            if compact != state.get("submission"):
                state["submission"] = compact
                event(ledger, "submission_status", **compact)
            score = submission.get("publicScore")
            if score not in (None, ""):
                state["score"] = float(score)
                save(state_path, state)
                event(ledger, "score", score=state["score"], submission_id=submission.get("ref"))
                return
            if submission.get("status") in ("ERROR", "FAILED", "CANCELLED"):
                state["terminal_error"] = compact
                save(state_path, state)
                event(ledger, "submission_failed", **compact)
                return
            save(state_path, state)
            time.sleep(45)
            continue
        status = as_json(api.kernels_status(args.slug))
        if status != state.get("kernel_status"):
            state["kernel_status"] = status
            save(state_path, state)
            event(ledger, "kernel_status", **status)
        if status["status"] in ("ERROR", "CANCELLED"):
            state["terminal_error"] = status
            save(state_path, state)
            event(ledger, "kernel_failed", **status)
            return
        if status["status"] == "COMPLETE":
            folder = PRIVATE / "runs" / f"kaggle_{args.arm}_v{args.version}"
            if not (folder / "exp009_receipt.json").exists():
                api.kernels_output(
                    f"{args.slug}/{args.version}", str(folder),
                    file_pattern=r"(submission\.csv|exp009_receipt\.json|.*\.log)$",
                )
            state["validation"] = validate(args.arm, folder)
            if not state.get("submit_requested"):
                state["submit_requested"] = True
                save(state_path, state)
                response = as_json(api.competition_submit_code(
                    "submission.csv", message, COMP, args.slug, args.version, quiet=True
                ))
                state["submit_response"] = response
                save(state_path, state)
                event(ledger, "submitted", **response)
        time.sleep(45)
    event(ledger, "monitor_timebox", detail="Inspect saved state; pending work is not terminal.")


if __name__ == "__main__":
    main()
