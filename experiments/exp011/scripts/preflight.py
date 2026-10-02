"""Verify frozen assets, native compatibility, and current submission eligibility."""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp011"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_011")
SOURCE = PRIVATE / "deps/mist"
PYDEPS = PRIVATE / "deps/python"
CHECKPOINT = PRIVATE / "models/mist_msg/mist_fp.ckpt"
sys.path[:0] = [str(PYDEPS), str(SOURCE / "src"), str(EXP)]

from casmi_exp011.mist_runtime import MODEL_SHA256, SOURCE_COMMIT, digest, load_model, native_fingerprint


def as_json(value: object) -> object:
    return json.loads(str(value))


def atomic_json(path: Path, value: object) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True, default=str) + "\n")
    temporary.replace(path)


def main() -> None:
    champion = json.loads((ROOT / "experiments/exp009/manifests/champion.json").read_text())
    if digest(champion["notebook_path"]) != champion["notebook_sha256"]:
        raise RuntimeError("EXP009 G notebook no longer matches its champion manifest")
    if digest(CHECKPOINT) != MODEL_SHA256:
        raise RuntimeError("pinned MIST checkpoint hash mismatch")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=SOURCE, text=True).strip()
    if commit != SOURCE_COMMIT:
        raise RuntimeError("MIST source is not at the pinned revision")
    if not (SOURCE / "LICENSE.md").is_file():
        raise RuntimeError("MIST MIT notice is absent")
    model, hparams = load_model(CHECKPOINT, device="cpu")
    fingerprint = native_fingerprint("CCO")
    if fingerprint is None or fingerprint.shape != (4096,) or model.output_size != 4096:
        raise RuntimeError("native Morgan4096/checkpoint dimensionality mismatch")

    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate()
    competition = "enveda-CASMI26-molecule-id-mass-spectra"
    listing = as_json(api.competitions_list(search="CASMI26"))
    matches = [item for item in listing["competitions"] if str(item["ref"]).rstrip("/").endswith(competition)]
    if len(matches) != 1:
        raise RuntimeError("current competition listing is ambiguous")
    current = matches[0]
    if current.get("submissionsDisabled") or not current.get("isKernelsSubmissionsOnly"):
        raise RuntimeError("competition is not accepting the planned notebook-only submission")
    limits = as_json(api.competition_get_submission_limits(competition))
    leaderboard = [as_json(item) for item in api.competition_leaderboard_view(competition)[:3]]
    result = {
        "stage": "preflight",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "python": sys.version,
        "platform": platform.platform(),
        "champion": {"score": champion["public_score"], "submission_id": champion["submission_id"], "notebook_sha256": champion["notebook_sha256"]},
        "model": {"path": str(CHECKPOINT), "sha256": digest(CHECKPOINT), "size": CHECKPOINT.stat().st_size,
                  "epoch": hparams.get("_checkpoint_epoch"), "output_dimension": int(model.output_size),
                  "native_morgan4096_dimension": int(fingerprint.shape[0]), "native_morgan4096_ethanol_bits": int(fingerprint.sum())},
        "source": {"path": str(SOURCE), "commit": commit, "license_path": str(SOURCE / "LICENSE.md")},
        "competition": {"ref": competition, "deadline": current.get("deadline"), "metric": current.get("evaluationMetric"),
                        "max_daily_submissions": current.get("maxDailySubmissions"), "submissions_disabled": current.get("submissionsDisabled"),
                        "kernels_only": current.get("isKernelsSubmissionsOnly"), "submission_limits": limits,
                        "leading_public_scores": [float(item["score"]) for item in leaderboard]},
        "compatibility": {"native_checkpoint_strict_load": True, "inference_only_lightning_shim": True,
                          "training_augmentation_disabled": True, "target_helpers_disabled": True},
    }
    atomic_json(EXP / "manifests/preflight.json", result)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
