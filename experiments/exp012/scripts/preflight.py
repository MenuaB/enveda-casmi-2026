"""Capture current Kaggle versions, quota, and competition state for EXP012."""

from __future__ import annotations

import json
import time
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp012"
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
REFS = [
    "prvsiyan/casmi26-fp-models-v2",
    "dmitriigluzdov/casmi26-pubchem-popularity-prior",
    "prvsiyan/casmi26-ranker-features",
    "megayak/casmi26-simulated-ranker-rows",
    "ahmedberatozer/casmi26-fpnet-full1",
    "ahmedberatozer/casmi26-glacier",
    "ahmedberatozer/casmi26-iceberg",
    "ahmedberatozer/casmi26-pubchem-tier",
    "ahmedberatozer/casmi26-v2-pool",
    "ahmedberatozer/casmi26-v3-models",
    "ahmedberatozer/casmi26-v4b-models",
    "prvsiyan/chebi-lipidmaps-casmi26",
    "prvsiyan/coconut-casmi26-candidates",
    "metric/rdkit-2026-3-3-wheel",
]


def plain(value: object) -> dict:
    return json.loads(str(value))


def main() -> None:
    api = KaggleApi()
    api.authenticate()
    datasets = []
    for ref in REFS:
        owner, slug = ref.split("/")
        hits = [plain(item) for item in api.dataset_list(search=slug, user=owner)]
        exact = [item for item in hits if item.get("ref") == ref]
        if len(exact) != 1:
            raise RuntimeError(f"ambiguous Kaggle dataset lookup for {ref}: {len(exact)}")
        item = exact[0]
        datasets.append({key: item.get(key) for key in (
            "ref", "id", "currentVersionNumber", "lastUpdated", "totalBytes", "licenseName", "isPrivate"
        )})
    listings = plain(api.competitions_list(search="CASMI26"))["competitions"]
    current = [item for item in listings if str(item.get("ref", "")).rstrip("/").endswith(COMPETITION)]
    if len(current) != 1 or current[0].get("submissionsDisabled") or not current[0].get("isKernelsSubmissionsOnly"):
        raise RuntimeError("competition is missing or no longer accepts notebook-only submissions")
    result = {
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "datasets": datasets,
        "quota": plain(api.quota_view()),
        "submission_limits": plain(api.competition_get_submission_limits(COMPETITION)),
        "competition": {key: current[0].get(key) for key in (
            "ref", "deadline", "evaluationMetric", "maxDailySubmissions", "submissionsDisabled",
            "isKernelsSubmissionsOnly"
        )},
    }
    path = EXP / "manifests/preflight.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
