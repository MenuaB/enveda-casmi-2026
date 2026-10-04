"""Capture live Kaggle route/quota state without creating a version or submission."""

from __future__ import annotations

import inspect
import json
import time
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp013"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"


def plain(value: object) -> object:
    return json.loads(str(value))


def main() -> None:
    api = KaggleApi()
    api.authenticate()
    listings = plain(api.competitions_list(search="CASMI26"))["competitions"]
    matches = [
        item for item in listings
        if str(item.get("ref", "")).rstrip("/").endswith(COMPETITION)
    ]
    if len(matches) != 1:
        raise RuntimeError(f"competition lookup is ambiguous: {len(matches)}")
    competition = matches[0]
    if competition.get("submissionsDisabled") or not competition.get("isKernelsSubmissionsOnly"):
        raise RuntimeError("competition is not accepting code submissions")
    metadata = json.loads(
        (PRIVATE / "deployment/exhaustive/kernel-metadata.json").read_text()
    )
    if not metadata.get("enable_gpu") or metadata.get("machine_shape") != "NvidiaTeslaT4":
        raise RuntimeError("packaged version does not explicitly request a T4 GPU")
    result = {
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "quota": plain(api.quota_view()),
        "submission_limits": plain(api.competition_get_submission_limits(COMPETITION)),
        "competition": {
            key: competition.get(key)
            for key in (
                "ref", "deadline", "evaluationMetric", "maxDailySubmissions",
                "submissionsDisabled", "isKernelsSubmissionsOnly",
            )
        },
        "route": {
            "save": "KaggleApi.kernels_push / SaveKernel",
            "submit": "KaggleApi.competition_submit_code",
            "save_signature": str(inspect.signature(api.kernels_push)),
            "submit_signature": str(inspect.signature(api.competition_submit_code)),
            "no_run_option_exposed": "run" not in inspect.signature(api.kernels_push).parameters,
        },
        "requested_accelerator": {
            "enable_gpu": metadata["enable_gpu"],
            "machine_shape": metadata["machine_shape"],
            "docker_image_present": "docker_image" in metadata,
        },
        "version_creation_attempted": False,
        "submission_attempted": False,
    }
    path = EXP / "manifests/preflight.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
