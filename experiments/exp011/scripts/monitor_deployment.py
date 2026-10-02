"""Upload, validate, submit, and monitor the frozen EXP011 M challenger."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from kaggle.api.kaggle_api_extended import KaggleApi
from requests import HTTPError

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp011"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_011")
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
DATASET = "menoobedrosian/exp011-mist-msg-runtime"
REQUESTED_SLUG = "menoobedrosian/exp011-m-mist-isomer-ranking"
MESSAGE = "EXP011 frozen M; MSG MIST same-formula isomer ranking"
G_VISIBLE_SHA256 = "5a0d3866028ba24b7fad07cc63d69c8b824d74b687a2fff361b068669d649754"


def as_json(value: object) -> Any:
    return json.loads(str(value))


def save(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, default=str) + "\n")
    temporary.replace(path)


def event(path: Path, kind: str, **values: object) -> None:
    row = {"utc": datetime.now(timezone.utc).isoformat(), "event": kind, **values}
    with path.open("a") as stream:
        stream.write(json.dumps(row, default=str) + "\n")
    print(json.dumps(row, default=str), flush=True)


def validate(folder: Path) -> dict[str, Any]:
    submission = folder / "submission.csv"
    control = folder / "submission_g_control.csv"
    receipt = json.loads((folder / "exp011_receipt.json").read_text())
    actual = hashlib.sha256(submission.read_bytes()).hexdigest()
    control_hash = hashlib.sha256(control.read_bytes()).hexdigest()
    if receipt["arm"] != "M" or receipt["submission_sha256"] != actual or receipt["g_control_sha256"] != control_hash:
        raise RuntimeError("packaged receipt hashes do not match output files")
    if control_hash != G_VISIBLE_SHA256:
        raise RuntimeError("packaged disabled-adapter G output differs from scored G v4")
    with submission.open() as stream:
        rows = list(csv.DictReader(stream))
    with control.open() as stream:
        control_rows = list(csv.DictReader(stream))
    with (ROOT / "data/raw/release-34c45718efeb03b9/sample_submission.csv").open() as stream:
        expected = [row["molecule_id"] for row in csv.DictReader(stream)]
    if [row["molecule_id"] for row in rows] != expected or len(rows) != len(set(expected)):
        raise RuntimeError("submission IDs do not exactly match the official sample")
    for row, control_row in zip(rows, control_rows, strict=True):
        identities = row["smiles"].split(";")
        control_identities = control_row["smiles"].split(";")
        if len(identities) != 25:
            raise RuntimeError(f"submission row does not have 25 slots: {row['molecule_id']}")
        if len(set(identities)) != 25:
            duplicate_positions = [index for index, value in enumerate(identities)
                                   if value in identities[:index]]
            control_duplicates = [index for index, value in enumerate(control_identities)
                                  if value in control_identities[:index]]
            if duplicate_positions != control_duplicates or any(
                    identities[index] != control_identities[index] for index in duplicate_positions):
                raise RuntimeError(f"submission introduced duplicate identities: {row['molecule_id']}")
    changed = int(receipt["diagnostics"].get("exp011_visible_changed_rows", 0))
    if changed <= 0:
        raise RuntimeError("packaged M is a no-op on the visible interface fixture")
    return {"rows": len(rows), "sha256": actual, "g_control_sha256": control_hash,
            "visible_changed_rows": changed, "diagnostics": receipt["diagnostics"]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--push", action="store_true")
    parser.add_argument("--asset-only", action="store_true", help="upload the private runtime asset without pushing a kernel")
    parser.add_argument("--hours", type=float, default=8.0)
    args = parser.parse_args()
    state_path = EXP / "manifests/live_m.json"
    ledger = EXP / "manifests/events_m.jsonl"
    state = json.loads(state_path.read_text()) if state_path.exists() else {"slug": REQUESTED_SLUG}
    api = KaggleApi(); api.authenticate()
    if args.push and not state.get("dataset_uploaded"):
        folder = PRIVATE / "deployment_assets/mist_runtime"
        try:
            response = api.dataset_create_new(str(folder), public=False, quiet=True)
            action = "created"
        except HTTPError as exc:
            if exc.response is None or exc.response.status_code != 409:
                raise
            response = api.dataset_create_version(str(folder), "EXP011 frozen checkpoint/source package", quiet=True)
            action = "versioned"
        state["dataset_uploaded"] = {"action": action, "response": as_json(response)}
        save(state_path, state); event(ledger, "dataset_uploaded", dataset=DATASET, **state["dataset_uploaded"])
    if args.asset_only:
        if not state.get("dataset_uploaded"):
            raise RuntimeError("--asset-only requires --push on the first invocation")
        return
    if args.push and not state.get("kernel_pushed"):
        status = str(api.dataset_status(DATASET)).lower()
        if "ready" not in status:
            state["dataset_status"] = status; save(state_path, state)
            raise RuntimeError(f"private runtime dataset is not ready: {status}")
        response = as_json(api.kernels_push(str(PRIVATE / "notebooks/m")))
        invalid = response.get("invalidDatasetSources") or []
        if invalid:
            raise RuntimeError(f"Kaggle rejected private dataset sources: {invalid}")
        pushed_ref = str(response.get("ref", "")).strip("/")
        if pushed_ref.startswith("code/"):
            pushed_ref = pushed_ref.removeprefix("code/")
        state["slug"] = pushed_ref or REQUESTED_SLUG
        state["version"] = int(response["versionNumber"])
        state["kernel_pushed"] = response
        save(state_path, state); event(ledger, "kernel_pushed", **response)
    if "version" not in state:
        raise RuntimeError("no frozen kernel version is recorded; invoke once with --push")

    started = time.monotonic()
    while time.monotonic() - started < args.hours * 3600:
        submissions = [as_json(item) for item in api.competition_submissions(COMPETITION, page_size=30)]
        existing = [item for item in submissions if item.get("description") == MESSAGE]
        if existing:
            submission = existing[0]
            compact = {key: submission.get(key) for key in ("ref", "status", "publicScore", "errorDescription", "url")}
            if compact != state.get("submission"):
                state["submission"] = compact; save(state_path, state); event(ledger, "submission_status", **compact)
            score = submission.get("publicScore")
            if score not in (None, ""):
                state["score"] = float(score); save(state_path, state)
                event(ledger, "score", score=state["score"], submission_id=submission.get("ref"))
                return
            if submission.get("status") in {"ERROR", "FAILED", "CANCELLED"}:
                state["terminal_error"] = compact; save(state_path, state); event(ledger, "submission_failed", **compact)
                return
            time.sleep(60); continue
        status = as_json(api.kernels_status(state["slug"]))
        if status != state.get("kernel_status"):
            state["kernel_status"] = status; save(state_path, state); event(ledger, "kernel_status", **status)
        if status.get("status") in {"ERROR", "CANCELLED"}:
            state["terminal_error"] = status; save(state_path, state); event(ledger, "kernel_failed", **status)
            return
        if status.get("status") == "COMPLETE":
            output = PRIVATE / f"runs/kaggle_m_v{state['version']}"
            if not (output / "exp011_receipt.json").exists():
                api.kernels_output(f"{state['slug']}/{state['version']}", str(output),
                                   file_pattern=r"(submission(_g_control)?\.csv|exp011_receipt\.json|.*\.log)$")
            state["validation"] = validate(output); save(state_path, state)
            if not state.get("submit_requested"):
                accepted = [item for item in submissions if str(item.get("description", "")).startswith("EXP011 frozen M")]
                if accepted:
                    raise RuntimeError("an EXP011 scientific submission already exists under another description")
                state["submit_requested"] = True; save(state_path, state)
                response = as_json(api.competition_submit_code("submission.csv", MESSAGE, COMPETITION,
                                                                state["slug"], state["version"], quiet=True))
                state["submit_response"] = response; save(state_path, state); event(ledger, "submitted", **response)
        time.sleep(60)
    event(ledger, "monitor_timebox", detail="saved state is resumable; numeric score is still pending")


if __name__ == "__main__":
    main()
