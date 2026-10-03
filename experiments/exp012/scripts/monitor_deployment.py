"""Push, validate, submit, and monitor the exact EXP012 P notebook version."""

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
EXP = ROOT / "experiments/exp012"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")
DEPLOY = PRIVATE / "deployment/v29"
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
REQUESTED_SLUG = "menoobedrosian/exp012-v29-public-reproduction"
MESSAGE = "EXP012 pinned public Wang v29 complete reproduction"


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


def validate(folder: Path, notebook_sha256: str) -> dict[str, Any]:
    submission = folder / "submission.csv"
    receipt = json.loads((folder / "exp012_receipt.json").read_text())
    actual = digest(submission)
    if receipt.get("experiment") != "EXP012" or receipt.get("arm") != "P":
        raise RuntimeError("Kaggle receipt does not identify EXP012 primary P")
    if receipt.get("source_sha256") != "092249f5be321e64c418332accc0c2ace6e7721d7e9c566ef47072375ef0237f":
        raise RuntimeError("Kaggle receipt source hash differs from pinned v29")
    if receipt.get("output", {}).get("submission_sha256") != actual:
        raise RuntimeError("Kaggle output hash differs from its receipt")
    if not receipt.get("full_input_mode") or receipt.get("validation_mode"):
        raise RuntimeError("Kaggle notebook did not use the full-input deployment path")
    if receipt.get("assets", {}).get("files") != 216 or receipt.get("assets", {}).get("bytes") != 15_370_477_622:
        raise RuntimeError("Kaggle mounted-asset audit differs from the frozen manifest")
    stages = receipt.get("stages", {})
    required = {"second_engine", "pubchem_channel", "main_engine_and_ranker", "public_popularity",
                "iceberg", "glacier_hplus", "gated_merge"}
    if not required.issubset(stages):
        raise RuntimeError(f"Kaggle receipt lacks required component stages: {required - set(stages)}")
    for name in ("iceberg", "glacier_hplus"):
        if stages[name].get("status") != "ok" or int(stages[name].get("non_null_scores", 0)) <= 0:
            raise RuntimeError(f"Kaggle forward component is unhealthy: {name}={stages[name]}")
    with submission.open() as stream:
        rows = list(csv.DictReader(stream))
    with (ROOT / "data/raw/release-34c45718efeb03b9/sample_submission.csv").open() as stream:
        expected = [row["molecule_id"] for row in csv.DictReader(stream)]
    if [row["molecule_id"] for row in rows] != expected or len(rows) != len(set(expected)):
        raise RuntimeError("Kaggle output molecule IDs/order differ from the official interface")
    if not all(1 <= len(row["smiles"].split(";")) <= 25 for row in rows):
        raise RuntimeError("Kaggle output contains an invalid list length")
    return {"rows": len(rows), "submission_sha256": actual, "notebook_sha256": notebook_sha256,
            "receipt_sha256": digest(folder / "exp012_receipt.json"), "receipt": receipt}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--push", action="store_true")
    parser.add_argument("--hours", type=float, default=12.0)
    args = parser.parse_args()
    build = json.loads((EXP / "manifests/deployment_build.json").read_text())
    notebook = Path(build["notebook_path"])
    if digest(notebook) != build["notebook_sha256"]:
        raise RuntimeError("deployment notebook differs from the frozen build manifest")
    full = json.loads((PRIVATE / "runs/full/run_state.json").read_text())
    if full.get("status") != "complete" or full.get("notebook_sha256") != build["notebook_sha256"]:
        raise RuntimeError("the exact deployment notebook has not completed full local rehearsal")
    state_path = EXP / "manifests/live_p.json"
    ledger = EXP / "manifests/events_p.jsonl"
    state = json.loads(state_path.read_text()) if state_path.exists() else {
        "slug": REQUESTED_SLUG, "notebook_sha256": build["notebook_sha256"]
    }
    if state["notebook_sha256"] != build["notebook_sha256"]:
        raise RuntimeError("live state belongs to a different notebook build")
    api = KaggleApi()
    api.authenticate()
    if args.push and not state.get("kernel_pushed"):
        state["quota_before_push"] = plain(api.quota_view())
        response = plain(api.kernels_push(str(DEPLOY)))
        invalid = response.get("invalidDatasetSources") or []
        if invalid:
            raise RuntimeError(f"Kaggle rejected mounted sources: {invalid}")
        slug = str(response.get("ref", "")).strip("/")
        if slug.startswith("code/"):
            slug = slug.removeprefix("code/")
        state["slug"] = slug or REQUESTED_SLUG
        state["version"] = int(response["versionNumber"])
        state["kernel_pushed"] = response
        save(state_path, state)
        event(ledger, "kernel_pushed", notebook_sha256=build["notebook_sha256"], **response)
    if "version" not in state:
        raise RuntimeError("no exact Kaggle version is recorded; invoke with --push")

    started = time.monotonic()
    while time.monotonic() - started < args.hours * 3600:
        submissions = [plain(item) for item in api.competition_submissions(COMPETITION, page_size=40)]
        existing = [item for item in submissions if item.get("description") == MESSAGE]
        if existing:
            submission = existing[0]
            compact = {key: submission.get(key) for key in ("ref", "status", "publicScore", "errorDescription", "url")}
            if compact != state.get("submission"):
                state["submission"] = compact
                save(state_path, state)
                event(ledger, "submission_status", **compact)
            score = submission.get("publicScore")
            if score not in (None, ""):
                state["score"] = float(score)
                state["quota_terminal"] = plain(api.quota_view())
                save(state_path, state)
                event(ledger, "score", score=state["score"], submission_id=submission.get("ref"))
                return
            if submission.get("status") in {"ERROR", "FAILED", "CANCELLED"}:
                state["terminal_error"] = compact
                state["quota_terminal"] = plain(api.quota_view())
                save(state_path, state)
                event(ledger, "submission_failed", **compact)
                return
            time.sleep(60)
            continue
        status = plain(api.kernels_status(state["slug"]))
        if status != state.get("kernel_status"):
            state["kernel_status"] = status
            save(state_path, state)
            event(ledger, "kernel_status", **status)
        if status.get("status") in {"ERROR", "CANCELLED"}:
            state["terminal_error"] = status
            state["quota_terminal"] = plain(api.quota_view())
            save(state_path, state)
            event(ledger, "kernel_failed", **status)
            return
        if status.get("status") == "COMPLETE":
            folder = PRIVATE / f"runs/kaggle_p_v{state['version']}"
            if not (folder / "exp012_receipt.json").exists():
                api.kernels_output(f"{state['slug']}/{state['version']}", str(folder),
                                   file_pattern=r"(submission\.csv|exp012_receipt\.json|run_manifest\.json|.*\.log)$")
            state["validation"] = validate(folder, build["notebook_sha256"])
            save(state_path, state)
            if not state.get("submit_requested"):
                collisions = [item for item in submissions if str(item.get("description", "")).startswith("EXP012")]
                if collisions:
                    raise RuntimeError("an EXP012 submission already exists under another description")
                state["submit_requested"] = True
                save(state_path, state)
                response = plain(api.competition_submit_code("submission.csv", MESSAGE, COMPETITION,
                                                             state["slug"], state["version"], quiet=True))
                state["submit_response"] = response
                save(state_path, state)
                event(ledger, "submitted", **response)
        time.sleep(60)
    event(ledger, "monitor_timebox", detail="saved state is resumable; numeric score is still pending")


if __name__ == "__main__":
    main()
