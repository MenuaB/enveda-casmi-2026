"""Push, validate, submit, and monitor the five authorized EXP014 probes."""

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
EXP = ROOT / "experiments/exp014"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014")
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
PROBES = {
    "A-TRAIN": ("a-train", "EXP014 probe A TRAIN"),
    "B-PUBCHEM": ("b-pubchem", "EXP014 probe B PUBCHEM"),
    "C-GEN": ("c-gen", "EXP014 probe C GEN"),
    "D-TOP1": ("d-top1", "EXP014 probe D TOP1"),
    "E-LIBGATE": ("e-libgate", "EXP014 probe E LIBGATE"),
}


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


def block(state_path: Path, ledger: Path, state: dict, probe: str, stage: str, error: object) -> None:
    value = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "probe": probe,
        "stage": stage,
        "exact_error": repr(error),
        "quota": state.get("quota_latest"),
        "resume_after_utc": "2026-10-10T00:00:00Z",
    }
    state["blocked"] = value
    save(state_path, state)
    save(EXP / "manifests/kaggle_quota_blocker.json", value)
    event(ledger, "release_blocked", **value)


def validate_visible(folder: Path, probe: str, expected_hash: str) -> dict[str, Any]:
    output = folder / "submission.csv"
    receipt_path = folder / "exp014_probe_receipt.json"
    receipt = json.loads(receipt_path.read_text())
    actual = digest(output)
    if receipt.get("status") != "ok" or receipt.get("path") not in {"fast_commit", "full"}:
        raise RuntimeError(f"{probe}: visible receipt has an invalid execution path")
    if receipt.get("selected_probe") != probe or receipt.get("submission_sha256") != actual:
        raise RuntimeError(f"{probe}: visible receipt/output mismatch")
    if receipt["path"] == "fast_commit" and actual != expected_hash:
        raise RuntimeError(f"{probe}: visible output differs from rehearsed fixture")
    if receipt["path"] == "full" and receipt.get("probe_sha256", {}).get(probe) != actual:
        raise RuntimeError(f"{probe}: full-path output differs from its probe receipt")
    expected_path = ROOT / "data/raw/release-34c45718efeb03b9/sample_submission.csv"
    with expected_path.open() as stream:
        expected_ids = [row["molecule_id"] for row in csv.DictReader(stream)]
    with output.open() as stream:
        rows = list(csv.DictReader(stream))
    if [row["molecule_id"] for row in rows] != expected_ids:
        raise RuntimeError(f"{probe}: visible molecule order mismatch")
    return {
        "execution_path": receipt["path"], "submission_sha256": actual,
        "receipt_sha256": digest(receipt_path), "rows": len(rows),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--push", action="store_true")
    parser.add_argument("--hours", type=float, default=24.0)
    args = parser.parse_args()
    build = json.loads((EXP / "manifests/deployment_build.json").read_text())
    assets = json.loads((PRIVATE / "assets/exp014-probe-assets/ASSET_MANIFEST.json").read_text())
    builds = {row["probe"]: row for row in build["builds"]}
    full = json.loads((PRIVATE / "runs/final_full_v2/run_state.json").read_text())
    full_receipt = full.get("receipt", {})
    fast = json.loads((PRIVATE / "runs/final_fast_v2/run_state.json").read_text())
    if (full.get("status") != "complete" or full_receipt.get("path") != "full"
            or full_receipt.get("unmasked_p_control_sha256") != "7ec17cf7edb2ead4c40d6a62cbd08fb3186dd1e2365e939980c7c11d749af0ed"):
        raise RuntimeError("final scientific full path lacks a valid local rehearsal")
    if fast.get("status") != "complete" or fast.get("notebook_sha256") != builds["A-TRAIN"]["notebook_sha256"]:
        raise RuntimeError("current commit guard lacks an exact local fast-path rehearsal")
    state_path = EXP / "manifests/live_probes.json"
    ledger = EXP / "manifests/events_probes.jsonl"
    state = json.loads(state_path.read_text()) if state_path.exists() else {"probes": {}, "scores": {}}
    api = KaggleApi()
    api.authenticate()

    # Start all authorized commit versions before waiting, since their cold
    # dataset mounts dominate commit time and Kaggle can run them concurrently.
    if args.push:
        for probe, (short, _) in PROBES.items():
            row = state["probes"].setdefault(probe, {})
            if row.get("version"):
                continue
            state["quota_latest"] = plain(api.quota_view())
            save(state_path, state)
            try:
                response = plain(api.kernels_push(str(PRIVATE / "deployment" / short)))
            except Exception as error:
                block(state_path, ledger, state, probe, "kernels_push", error)
                return
            invalid = response.get("invalidDatasetSources") or response.get("invalidCompetitionSources") or []
            if invalid:
                block(state_path, ledger, state, probe, "kernels_push_sources", invalid)
                return
            if response.get("versionNumber") is None:
                block(state_path, ledger, state, probe, "kernels_push", response)
                return
            row.update({"push": response, "version": int(response["versionNumber"])})
            row["slug"] = str(response.get("ref", "")).strip("/").removeprefix("code/")
            save(state_path, state)
            event(ledger, "kernel_pushed", probe=probe, **response)

    for probe, (short, message) in PROBES.items():
        row = state["probes"].setdefault(probe, {})
        notebook = Path(builds[probe]["notebook"])
        if digest(notebook) != builds[probe]["notebook_sha256"]:
            raise RuntimeError(f"{probe}: notebook differs from build manifest")
        if not row.get("version"):
            if not args.push:
                raise RuntimeError("invoke with --push to create the authorized versions")
            state["quota_latest"] = plain(api.quota_view())
            save(state_path, state)
            try:
                response = plain(api.kernels_push(str(PRIVATE / "deployment" / short)))
            except Exception as error:
                block(state_path, ledger, state, probe, "kernels_push", error)
                return
            invalid = response.get("invalidDatasetSources") or response.get("invalidCompetitionSources") or []
            if invalid:
                block(state_path, ledger, state, probe, "kernels_push_sources", invalid)
                return
            if response.get("versionNumber") is None:
                block(state_path, ledger, state, probe, "kernels_push", response)
                return
            row.update({"push": response, "version": int(response["versionNumber"])})
            row["slug"] = str(response.get("ref", "")).strip("/").removeprefix("code/")
            save(state_path, state)
            event(ledger, "kernel_pushed", probe=probe, **response)

        while not row.get("validated_version"):
            status = plain(api.kernels_status(row["slug"]))
            if status != row.get("kernel_status"):
                row["kernel_status"] = status
                save(state_path, state)
                event(ledger, "kernel_status", probe=probe, **status)
            if status.get("status") in {"ERROR", "CANCELLED"}:
                state["quota_latest"] = plain(api.quota_view())
                block(state_path, ledger, state, probe, "kernel_version", status)
                return
            if status.get("status") == "COMPLETE":
                folder = PRIVATE / f"runs/kaggle_{short}_v{row['version']}"
                if not (folder / "submission.csv").exists() or not (folder / "exp014_probe_receipt.json").exists():
                    api.kernels_output(
                        f"{row['slug']}/{row['version']}", str(folder),
                        file_pattern=r"(submission\.csv|exp014_probe_receipt\.json)$",
                    )
                expected = assets["files"][f"probe_{probe}.csv"]["sha256"]
                row["validation"] = validate_visible(folder, probe, expected)
                row["validated_version"] = True
                state["quota_latest"] = plain(api.quota_view())
                save(state_path, state)
                event(ledger, "kernel_validated", probe=probe, **row["validation"])
                break
            time.sleep(30)

        if not row.get("submit_response"):
            response = plain(api.competition_submit_code(
                "submission.csv", message, COMPETITION, row["slug"], row["version"], quiet=True,
            ))
            row["submit_response"] = response
            save(state_path, state)
            event(ledger, "submitted", probe=probe, **response)

    started = time.monotonic()
    while time.monotonic() - started < args.hours * 3600:
        submissions = [plain(item) for item in api.competition_submissions(COMPETITION, page_size=100)]
        terminal = 0
        for probe, (_, message) in PROBES.items():
            item = next((entry for entry in submissions if entry.get("description") == message), None)
            if not item:
                continue
            compact = {key: item.get(key) for key in ("ref", "status", "publicScore", "errorDescription", "url")}
            row = state["probes"][probe]
            if compact != row.get("submission"):
                row["submission"] = compact
                save(state_path, state)
                event(ledger, "submission_status", probe=probe, **compact)
            if item.get("publicScore") not in (None, ""):
                state["scores"][probe] = float(item["publicScore"])
                terminal += 1
            elif item.get("status") in {"ERROR", "FAILED", "CANCELLED"}:
                row["scoring_error"] = compact
                terminal += 1
        save(state_path, state)
        if terminal == len(PROBES):
            state["terminal_utc"] = datetime.now(timezone.utc).isoformat()
            state["quota_terminal"] = plain(api.quota_view())
            save(state_path, state)
            event(ledger, "all_terminal", scores=state["scores"])
            return
        time.sleep(60)
    state["monitor_timebox_hours"] = args.hours
    save(state_path, state)
    event(ledger, "monitor_timebox", hours=args.hours)


if __name__ == "__main__":
    main()
