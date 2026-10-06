"""Freeze the rehearsed visible probe outputs into the private fast-path asset."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp014"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014")
ASSET = PRIVATE / "assets/exp014-probe-assets"
PROBES = ("A-TRAIN", "B-PUBCHEM", "C-GEN", "D-TOP1", "E-LIBGATE")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    run = args.run.resolve()
    receipt = json.loads((run / "exp014_probe_receipt.json").read_text())
    if receipt.get("status") != "ok" or receipt.get("path") != "full":
        raise RuntimeError("source run is not a complete full-path rehearsal")
    files = {}
    for name in ("train_keys.txt", "TRAIN_KEYS.json"):
        path = ASSET / name
        files[name] = {"bytes": path.stat().st_size, "sha256": digest(path)}
    for probe in PROBES:
        source = run / f"probe_{probe}.csv"
        if digest(source) != receipt["probe_sha256"][probe]:
            raise RuntimeError(f"rehearsal probe hash mismatch: {probe}")
        # Kaggle archives dataset subdirectories instead of mounting them as
        # directories, so fast-path fixtures must live at the dataset root.
        target = ASSET / source.name
        shutil.copyfile(source, target)
        files[str(target.relative_to(ASSET))] = {"bytes": target.stat().st_size, "sha256": digest(target)}
    manifest = {
        "schema": "exp014-probe-assets-v1",
        "train_key_count": receipt["train_key_count"],
        "files": files,
        "fixture_complete": True,
        "fixture_source_run": str(run),
        "fixture_unmasked_p_control_sha256": receipt["unmasked_p_control_sha256"],
    }
    manifest_path = ASSET / "ASSET_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    assets = json.loads((EXP / "manifests/assets.json").read_text())
    assets["private_dataset"] = {
        "slug": "menoobedrosian/exp014-probe-assets",
        "path": str(ASSET),
        "fixture_complete": True,
        "files": len(files),
        "bytes": sum(value["bytes"] for value in files.values()),
        "manifest_sha256": digest(manifest_path),
        "fixture_source_run": str(run),
    }
    (EXP / "manifests/assets.json").write_text(json.dumps(assets, indent=2, sort_keys=True) + "\n")
    print(json.dumps(assets, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
