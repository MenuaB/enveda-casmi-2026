"""Push the packaging-only P-control twin and monitor its numeric score."""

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


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp013"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
DEPLOY = PRIVATE / "deployment/control"
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
SLUG = "menoobedrosian/exp013-contemporaneous-parent-control"
MESSAGE = "EXP013 P-control contemporaneous parent"


def plain(value: object) -> Any:
    return json.loads(str(value))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True, default=str) + "\n")
    temporary.replace(path)


def event(path: Path, kind: str, **values: object) -> None:
    row = {"utc": datetime.now(timezone.utc).isoformat(), "event": kind, **values}
    with path.open("a") as stream:
        stream.write(json.dumps(row, sort_keys=True, default=str) + "\n")
    print(json.dumps(row, default=str), flush=True)


def validate(folder: Path, build: dict[str, str]) -> dict[str, Any]:
    receipt_path = folder / "exp013_receipt.json"
    alias_path = folder / "exp013_control_alias.json"
    receipt = json.loads(receipt_path.read_text())
    alias = json.loads(alias_path.read_text())
    if receipt.get("experiment") != "EXP013" or receipt.get("test_only_routing_override"):
        raise RuntimeError("control receipt violates the EXP013 deployment contract")
    if receipt.get("assets", {}).get("files") != 216:
        raise RuntimeError("control receipt has the wrong asset inventory")
    for name in ("iceberg", "glacier_hplus"):
        stage = receipt.get("stages", {}).get(name, {})
        if stage.get("status") != "ok" or int(stage.get("non_null_scores", 0)) <= 0:
            raise RuntimeError(f"unhealthy control forward stage: {name}")
    if alias.get("status") != "ok" or alias.get("submission_csv_arm") != "P-control":
        raise RuntimeError("P-control alias receipt is invalid")
    if alias.get("scientific_notebook_sha256") != build["scientific_notebook_sha256"]:
        raise RuntimeError("control alias does not derive from the frozen scientific notebook")
    expected_p = receipt["outputs"]["P-control"]["sha256"]
    expected_e = receipt["outputs"]["E"]["sha256"]
    paths = {
        "submission": folder / "submission.csv",
        "parent": folder / "submission_parent_control.csv",
        "challenger": folder / "submission_challenger.csv",
    }
    actual = {name: digest(path) for name, path in paths.items()}
    if actual["submission"] != expected_p or actual["parent"] != expected_p:
        raise RuntimeError("scored control bytes differ from the frozen P-control")
    if actual["challenger"] != expected_e:
        raise RuntimeError("control package did not preserve the frozen challenger")
    expected_path = ROOT / "data/raw/release-34c45718efeb03b9/sample_submission.csv"
    with expected_path.open() as stream:
        expected_ids = [row["molecule_id"] for row in csv.DictReader(stream)]
    with paths["submission"].open() as stream:
        rows = list(csv.DictReader(stream))
    if [row["molecule_id"] for row in rows] != expected_ids:
        raise RuntimeError("control submission IDs/order differ from the interface")
    return {
        "receipt_sha256": digest(receipt_path),
        "alias_sha256": digest(alias_path),
        "outputs": actual,
        "receipt": receipt,
        "alias": alias,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--push", action="store_true")
    parser.add_argument("--hours", type=float, default=16.0)
    args = parser.parse_args()
    build = json.loads((EXP / "manifests/deployment_control_build.json").read_text())
    notebook = Path(build["notebook"])
    if digest(notebook) != build["notebook_sha256"]:
        raise RuntimeError("control notebook differs from its build manifest")
    local = json.loads((PRIVATE / "runs/full_control/run_state.json").read_text())
    if local.get("status") != "complete" or local.get("notebook_sha256") != build["notebook_sha256"]:
        raise RuntimeError("exact control package lacks a complete local rehearsal")

    state_path = EXP / "manifests/live_control.json"
    ledger = EXP / "manifests/events_control.jsonl"
    state = json.loads(state_path.read_text()) if state_path.exists() else {
        "slug": SLUG,
        "notebook_sha256": build["notebook_sha256"],
        "scientific_notebook_sha256": build["scientific_notebook_sha256"],
    }
    api = KaggleApi()
    api.authenticate()
    if args.push and not state.get("kernel_pushed"):
        state["quota_before_push"] = plain(api.quota_view())
        response = plain(api.kernels_push(str(DEPLOY)))
        invalid = response.get("invalidDatasetSources") or response.get("invalidCompetitionSources") or []
        if invalid:
            raise RuntimeError(f"control kernel sources rejected: {invalid}")
        state["kernel_pushed"] = response
        state["version"] = int(response["versionNumber"])
        ref = str(response.get("ref", "")).strip("/")
        state["slug"] = ref.removeprefix("code/") if ref else SLUG
        save(state_path, state)
        event(ledger, "kernel_pushed", **response)
    if "version" not in state:
        raise RuntimeError("invoke with --push for the first control run")

    started = time.monotonic()
    while time.monotonic() - started < args.hours * 3600:
        submissions = [plain(item) for item in api.competition_submissions(COMPETITION, page_size=50)]
        item = next((row for row in submissions if row.get("description") == MESSAGE), None)
        if item:
            compact = {
                key: item.get(key)
                for key in ("ref", "status", "publicScore", "errorDescription", "url")
            }
            if compact != state.get("submission"):
                state["submission"] = compact
                save(state_path, state)
                event(ledger, "submission_status", **compact)
            if item.get("publicScore") not in (None, ""):
                state["score"] = float(item["publicScore"])
                state["quota_terminal"] = plain(api.quota_view())
                save(state_path, state)
                event(ledger, "control_terminal", score=state["score"])
                return
            if item.get("status") in {"ERROR", "FAILED", "CANCELLED"}:
                state["terminal_error"] = compact
                save(state_path, state)
                event(ledger, "control_terminal", error=compact)
                return

        if not state.get("validated_version"):
            status = plain(api.kernels_status(state["slug"]))
            if status != state.get("kernel_status"):
                state["kernel_status"] = status
                save(state_path, state)
                event(ledger, "kernel_status", **status)
            if status.get("status") in {"ERROR", "CANCELLED"}:
                state["terminal_error"] = status
                save(state_path, state)
                event(ledger, "control_release_error", **status)
                return
            if status.get("status") == "COMPLETE":
                folder = PRIVATE / f"runs/kaggle_control_v{state['version']}"
                required_outputs = (
                    "submission.csv",
                    "submission_parent_control.csv",
                    "submission_challenger.csv",
                    "exp013_receipt.json",
                    "exp013_control_alias.json",
                )
                if any(not (folder / name).exists() for name in required_outputs):
                    api.kernels_output(
                        f"{state['slug']}/{state['version']}", str(folder),
                        file_pattern=r"(submission.*\.csv|exp013_.*\.json)$",
                    )
                state["validation"] = validate(folder, build)
                state["validated_version"] = True
                state["quota_after_version"] = plain(api.quota_view())
                save(state_path, state)

        if state.get("validated_version") and not state.get("submit_response") and not item:
            response = plain(
                api.competition_submit_code(
                    "submission.csv", MESSAGE, COMPETITION,
                    state["slug"], state["version"], quiet=True,
                )
            )
            state["submit_response"] = response
            save(state_path, state)
            event(ledger, "submitted", **response)
        time.sleep(60)
    state["monitor_timebox"] = {
        "hours": args.hours,
        "resume_command": ".venv/bin/python experiments/exp013/scripts/monitor_control.py --hours 16",
    }
    save(state_path, state)
    event(ledger, "monitor_timebox")


if __name__ == "__main__":
    main()
