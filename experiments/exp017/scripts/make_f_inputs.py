"""Kaggle-like local input roots for the F1/F3 rehearsals (all dataset mounts symlinked)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

BASE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/inputs/full")


def build(target: Path, fixtures: Path, mirror: Path | None, arm: str) -> dict:
    target.mkdir(parents=True, exist_ok=True)
    links = {}
    for entry in BASE.iterdir():
        if entry.name == "exp014-probe-assets":
            continue
        links[entry.name] = entry.resolve()
    links[f"exp017-fixture-{arm.lower()}"] = fixtures.resolve()
    if mirror is not None:
        links["exp017-mirror-v1"] = mirror.resolve()
    for name, destination in links.items():
        link = target / name
        if name == "competition":  # glob("**") does not traverse symlinked dirs: use a real dir of file links
            link.mkdir(exist_ok=True)
            for source_file in destination.iterdir():
                file_link = link / source_file.name
                if not file_link.exists() and not file_link.is_symlink():
                    file_link.symlink_to(source_file.resolve())
            continue
        if link.is_symlink() or link.exists():
            if link.resolve() != destination:
                link.unlink()
            else:
                continue
        link.symlink_to(destination, target_is_directory=True)
    return {name: str(path) for name, path in links.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--mirror", type=Path, default=None)
    parser.add_argument("--arm", choices=("F1", "F3"), required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.out, args.fixtures, args.mirror, args.arm), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
