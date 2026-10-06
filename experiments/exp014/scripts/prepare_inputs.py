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
        if path.name == "competition":
            if destination.is_symlink():
                destination.unlink()
            destination.mkdir(parents=True, exist_ok=True)
            for source_file in path.iterdir():
                target_file = destination / source_file.name
                expected[f"competition/{source_file.name}"] = str(source_file.resolve())
                if not target_file.exists() and not target_file.is_symlink():
                    target_file.symlink_to(source_file.resolve())
                if target_file.resolve() != source_file.resolve():
                    raise RuntimeError(f"unexpected existing competition link: {target_file}")
            continue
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
