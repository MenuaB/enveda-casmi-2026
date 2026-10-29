"""EXP025: simulated Kaggle input roots for the F-arm fast-path proof (fixture variants of an arm input root).

Each root mirrors EXP014's `inputs/full` (all dataset mounts symlinked) and only
`competition/` differs:
  altered   - one molecule dropped, every other molecule ID renamed (must go full)
  reencoded - identical rows, different parquet bytes (decoded content still matches)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

BASE = Path("/dev/null")  # set from --base


def mirror_tree(src: Path, dst: Path) -> None:
    """Real directories with file symlinks (pathlib's rglob does not descend into symlinked directories; the A0 notebook's bundle finder uses it)."""
    dst.mkdir(parents=True, exist_ok=True)
    for entry in sorted(src.iterdir()):
        target = dst / entry.name
        if entry.is_dir():
            mirror_tree(entry, target)
        elif not (target.is_symlink() or target.exists()):
            target.symlink_to(entry.resolve())


def build(name: str, target: Path, base: Path) -> dict:
    comp_rel = "competition" if (base / "competition").is_dir() else "competitions/enveda-CASMI26-molecule-id-mass-spectra"   # EXP024 / EXP025 input layouts
    source = base / comp_rel
    test = pd.read_parquet(source / "test.parquet")
    sample = pd.read_csv(source / "sample_submission.csv")
    if name == "altered":
        dropped = sorted(sample.molecule_id)[0]
        test = test[test.molecule_id != dropped].copy()
        sample = sample[sample.molecule_id != dropped].copy()
        test["molecule_id"] = "alt_" + test.molecule_id
        sample["molecule_id"] = "alt_" + sample.molecule_id
    elif name == "reencoded":
        pass
    else:
        raise ValueError(name)
    target.mkdir(parents=True, exist_ok=True)
    for entry in base.iterdir():
        link = target / entry.name
        if entry.name == comp_rel.split("/")[0] or link.exists() or link.is_symlink():
            continue
        if comp_rel != "competition":      # EXP025 layout: real directory trees
            mirror_tree(entry, link)
        else:
            link.symlink_to(entry.resolve(), target_is_directory=True)
    competition = target / comp_rel
    competition.mkdir(parents=True, exist_ok=True)
    options = {"compression": "zstd", "row_group_size": 97} if name == "reencoded" else {}
    test.to_parquet(competition / "test.parquet", index=False, **options)
    if name == "reencoded":
        (competition / "sample_submission.csv").write_bytes((source / "sample_submission.csv").read_bytes())
    else:
        sample.to_csv(competition / "sample_submission.csv", index=False)
    train = competition / "train.parquet"
    if not train.exists() and not train.is_symlink():
        train.symlink_to((source / "train.parquet").resolve())
    return {"name": name, "root": str(target), "molecules": int(sample.shape[0]), "spectra": int(test.shape[0])}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base", type=Path, required=True, help="arm input root with the final fixture dataset")
    args = parser.parse_args()
    print(json.dumps([build(n, args.out / n, args.base) for n in ("altered", "reencoded")], indent=2))


if __name__ == "__main__":
    main()
