"""Push one exact EXP013 version, submit both outputs, and monitor both scores."""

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
DEPLOY = PRIVATE / "deployment/exhaustive"
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
SLUG = "menoobedrosian/exp013-exhaustive-pubchem-paired-control"
MESSAGES = {
    "E": "EXP013 E exhaustive PubChem full-fingerprint retrieval",
    "P-control": "EXP013 P-control contemporaneous parent",
}
FILES = {"E": "submission.csv", "P-control": "submission_parent_control.csv"}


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


def ready_error(state_path: Path, state: dict, stage: str, error: object) -> None:
    state["ready_for_submission"] = {
        "stage": stage,
        "error": repr(error),
        "resume_command": (
            ".venv/bin/python experiments/exp013/scripts/monitor_deployment.py "
            "--push --hours 16"
        ),
        "notebook_sha256": state["notebook_sha256"],
    }
    save(state_path, state)


def validate(folder: Path, notebook_sha256: str) -> dict[str, Any]:
    receipt_path = folder / "exp013_receipt.json"
    receipt = json.loads(receipt_path.read_text())
    if receipt.get("experiment") != "EXP013" or receipt.get("arms") != ["P-control", "E"]:
        raise RuntimeError("Kaggle receipt does not identify the paired EXP013 contract")
    if receipt.get("parent_notebook_sha256") != "1133d843ec5a598c69d07f4cdead7b79bb432ffd03e53acd200b72547ee0d145":
        raise RuntimeError("Kaggle parent hash differs from EXP012 v4")
    if receipt.get("test_only_routing_override") or receipt.get("accuracy_claim") is False:
        raise RuntimeError("test-only routing override reached deployment")
    if receipt.get("assets", {}).get("files") != 216 or receipt.get("assets", {}).get("bytes") != 15_370_477_622:
        raise RuntimeError("Kaggle assets differ from the frozen 216-file inventory")
    stages = receipt.get("stages", {})
    required = {
        "second_engine", "pubchem_channel", "main_engine_and_ranker", "public_popularity",
        "iceberg", "glacier_hplus", "exp013_exhaustive_retrieval",
        "iceberg_e_additional", "glacier_hplus_e_additional", "gated_merge",
    }
    if not required.issubset(stages):
        raise RuntimeError(f"missing component stages: {required - set(stages)}")
    for name in ("iceberg", "glacier_hplus"):
        if stages[name].get("status") != "ok" or int(stages[name].get("non_null_scores", 0)) <= 0:
            raise RuntimeError(f"unhealthy parent forward stage: {name}")
    enumeration = receipt.get("retrieval", {}).get("enumeration", {})
    if enumeration.get("status") not in {"ok", "not_applicable_all_queries_protected"}:
        raise RuntimeError(f"unhealthy exhaustive receipt: {enumeration}")
    if enumeration.get("status") == "ok":
        if int(enumeration.get("full_scored_rows", 0)) + int(
            enumeration.get("unsupported_full_fingerprint", 0)
        ) != int(enumeration.get("window_rows", -1)):
            raise RuntimeError("incomplete hidden exhaustive enumeration")
    outputs = {}
    expected_path = ROOT / "data/raw/release-34c45718efeb03b9/sample_submission.csv"
    with expected_path.open() as stream:
        expected = [row["molecule_id"] for row in csv.DictReader(stream)]
    for arm, file_name in FILES.items():
        path = folder / file_name
        actual = digest(path)
        if receipt["outputs"][arm]["sha256"] != actual:
            raise RuntimeError(f"{arm} output differs from its receipt")
        with path.open() as stream:
            rows = list(csv.DictReader(stream))
        if [row["molecule_id"] for row in rows] != expected:
            raise RuntimeError(f"{arm} IDs/order differ from the official interface")
        if not all(1 <= len(row["smiles"].split(";")) <= 25 for row in rows):
            raise RuntimeError(f"{arm} has invalid output lengths")
        outputs[arm] = {"sha256": actual, "rows": len(rows)}
    return {
        "notebook_sha256": notebook_sha256,
        "receipt_sha256": digest(receipt_path),
        "outputs": outputs,
        "receipt": receipt,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--push", action="store_true")
    parser.add_argument("--hours", type=float, default=16.0)
    args = parser.parse_args()
    build = json.loads((EXP / "manifests/deployment_build.json").read_text())
    notebook = Path(build["notebook"])
    if digest(notebook) != build["notebook_sha256"]:
        raise RuntimeError("deployment notebook differs from its build manifest")
    full = json.loads((PRIVATE / "runs/full/run_state.json").read_text())
    if full.get("status") != "complete" or full.get("notebook_sha256") != build["notebook_sha256"]:
        raise RuntimeError("exact notebook lacks a complete local full rehearsal")
    state_path = EXP / "manifests/live_pair.json"
    ledger = EXP / "manifests/events_pair.jsonl"
    state = json.loads(state_path.read_text()) if state_path.exists() else {
        "slug": SLUG, "notebook_sha256": build["notebook_sha256"], "scores": {},
    }
    if state["notebook_sha256"] != build["notebook_sha256"]:
        raise RuntimeError("live state belongs to a different notebook")
    api = KaggleApi()
    api.authenticate()
    if args.push and not state.get("kernel_pushed"):
        state["quota_before_push"] = plain(api.quota_view())
        state["push_started_utc"] = datetime.now(timezone.utc).isoformat()
        save(state_path, state)
        try:
            response = plain(api.kernels_push(str(DEPLOY)))
        except Exception as error:
            ready_error(state_path, state, "kernels_push", error)
            event(ledger, "release_blocked", stage="kernels_push", error=repr(error))
            return
        invalid = response.get("invalidDatasetSources") or response.get("invalidCompetitionSources") or []
        if invalid:
            ready_error(state_path, state, "kernels_push_sources", invalid)
            event(ledger, "release_blocked", stage="kernels_push_sources", error=invalid)
            return
        state["kernel_pushed"] = response
        state["version"] = int(response["versionNumber"])
        ref = str(response.get("ref", "")).strip("/")
        state["slug"] = ref.removeprefix("code/") if ref else SLUG
        state.pop("ready_for_submission", None)
        save(state_path, state)
        event(ledger, "kernel_pushed", **response)
    if "version" not in state:
        raise RuntimeError("no exact Kaggle version recorded; invoke with --push")

    started = time.monotonic()
    while time.monotonic() - started < args.hours * 3600:
        submissions = [plain(item) for item in api.competition_submissions(COMPETITION, page_size=50)]
        by_arm = {
            arm: next((item for item in submissions if item.get("description") == message), None)
            for arm, message in MESSAGES.items()
        }
        for arm, item in by_arm.items():
            if not item:
                continue
            compact = {
                key: item.get(key)
                for key in ("ref", "status", "publicScore", "errorDescription", "url")
            }
            if compact != state.get("submissions", {}).get(arm):
                state.setdefault("submissions", {})[arm] = compact
                save(state_path, state)
                event(ledger, "submission_status", arm=arm, **compact)
            score = item.get("publicScore")
            if score not in (None, ""):
                state["scores"][arm] = float(score)
            elif item.get("status") in {"ERROR", "FAILED", "CANCELLED"}:
                state.setdefault("terminal_errors", {})[arm] = compact
        if len(state["scores"]) == 2 or state.get("terminal_errors"):
            state["quota_terminal"] = plain(api.quota_view())
            save(state_path, state)
            event(ledger, "paired_terminal", scores=state["scores"], errors=state.get("terminal_errors"))
            return

        if not state.get("validated_version"):
            status = plain(api.kernels_status(state["slug"]))
            if status != state.get("kernel_status"):
                state["kernel_status"] = status
                save(state_path, state)
                event(ledger, "kernel_status", **status)
            if status.get("status") in {"ERROR", "CANCELLED"}:
                ready_error(state_path, state, "version_execution", status)
                state["quota_terminal"] = plain(api.quota_view())
                save(state_path, state)
                event(ledger, "release_blocked", stage="version_execution", error=status)
                return
            if status.get("status") == "COMPLETE":
                folder = PRIVATE / f"runs/kaggle_pair_v{state['version']}"
                if not (folder / "exp013_receipt.json").exists():
                    api.kernels_output(
                        f"{state['slug']}/{state['version']}", str(folder),
                        file_pattern=r"(submission.*\.csv|exp013_receipt\.json|run_manifest\.json|.*\.log)$",
                    )
                state["validation"] = validate(folder, build["notebook_sha256"])
                state["validated_version"] = True
                state["quota_after_version"] = plain(api.quota_view())
                save(state_path, state)

        if state.get("validated_version"):
            # Both requests use the same frozen version before either score can guide changes.
            for arm in ("E", "P-control"):
                if by_arm[arm] or state.get("submit_responses", {}).get(arm):
                    continue
                response = plain(
                    api.competition_submit_code(
                        FILES[arm], MESSAGES[arm], COMPETITION,
                        state["slug"], state["version"], quiet=True,
                    )
                )
                state.setdefault("submit_responses", {})[arm] = response
                save(state_path, state)
                event(ledger, "submitted", arm=arm, **response)
        time.sleep(60)
    state["monitor_timebox"] = {
        "hours": args.hours,
        "resume_command": (
            ".venv/bin/python experiments/exp013/scripts/monitor_deployment.py --hours 16"
        ),
    }
    save(state_path, state)
    event(ledger, "monitor_timebox", scores=state["scores"])


if __name__ == "__main__":
    main()
