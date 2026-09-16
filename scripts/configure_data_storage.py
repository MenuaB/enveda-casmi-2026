#!/usr/bin/env python3
"""Safely configure the CASMI repository's data symlink onto private Weka."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from casmi_exp001.storage import StorageError, configure_data_storage


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--storage-root",
        required=True,
        help="Absolute, project-specific path beneath /mnt/weka/<your-user>/.",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=PROJECT_ROOT,
        help="Repository containing the data entry (default: this repository).",
    )
    parser.add_argument(
        "--weka-root",
        type=Path,
        default=Path("/mnt/weka"),
        help="Weka mount root (default: /mnt/weka).",
    )
    parser.add_argument(
        "--user",
        help="Weka user directory name (default: current user).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        layout = configure_data_storage(
            args.repo_root,
            args.storage_root,
            user=args.user,
            weka_root=args.weka_root,
        )
    except (StorageError, OSError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "status": "configured" if layout.changed else "already_configured",
                "data_link": str(layout.data_link),
                "storage_root": str(layout.storage_root),
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
