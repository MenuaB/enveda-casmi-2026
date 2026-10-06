"""Create the Kaggle-like EXP014 input root without duplicating frozen assets."""

from __future__ import annotations

import json
from pathlib import Path


PRIVATE12 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")
PRIVATE14 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014")


def main() -> None:
    source = PRIVATE12 / "inputs/full"
    target = PRIVATE14 / "inputs/full"
    asset = PRIVATE14 / "assets/exp014-probe-assets"
    if not source.is_dir() or not (asset / "ASSET_MANIFEST.json").is_file():
        raise RuntimeError("source inputs or EXP014 assets are absent")
    target.mkdir(parents=True, exist_ok=True)
    expected = {}
    for path in source.iterdir():
        destination = target / path.name
        expected[path.name] = str(path.resolve())
        if not destination.exists() and not destination.is_symlink():
            destination.symlink_to(path.resolve(), target_is_directory=True)
        if destination.resolve() != path.resolve():
            raise RuntimeError(f"unexpected existing input link: {destination}")
    destination = target / "exp014-probe-assets"
    expected[destination.name] = str(asset.resolve())
    if not destination.exists() and not destination.is_symlink():
        destination.symlink_to(asset.resolve(), target_is_directory=True)
    if destination.resolve() != asset.resolve():
        raise RuntimeError(f"unexpected existing probe asset link: {destination}")
    print(json.dumps({"input_root": str(target), "links": expected}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
