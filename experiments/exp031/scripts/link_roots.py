"""EXP031: local input roots for a variant that mounts several of our scorer datasets (the replay and the fast-path proof read them as /kaggle/input).

    link_roots.py --name kk --base n1b --runs k16a k16b k16c k16d k52a k52b k52c k52d
        -> CASMI_Experiment_031/inputs/kk_{mini,visible}, proof_inputs/kk/{altered,reencoded}

A root is the base's root as a tree of file links plus one folder `exp031-scorer-<run>` per run (scorer/package/<run>/dataset, files at the folder's root, as Kaggle
mounts them). Bases: `n1b` (N1b's roots), `own` (N1b + the Mirror dataset, and in the replay root the wide GNPS library: OWN3's roots). The list of runs must equal
the variant's `extra_datasets`: a model that is linked here but not mounted on Kaggle would pass the replay and fail in the hidden run.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
BASES = {"n1b": {"mini": D30 / "inputs/n1b_mini", "visible": D30 / "inputs/n1b_visible", "proof": D30 / "proof_inputs/n1b"},
         "own": {"mini": D31 / "inputs/own_mini", "visible": D31 / "inputs/mir_visible", "proof": D31 / "proof_inputs/mir"}}


def link(src: Path, dst: Path, runs: list) -> None:
    if dst.exists():
        raise SystemExit(f"refusing existing {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-rs", str(src.resolve()), str(dst)], check=True)
    for r in runs:
        ds = D31 / "scorer/package" / r / "dataset"
        assert (ds / "final_model.pt").is_file() and (ds / "config_used.json").is_file(), ds
        subprocess.run(["cp", "-rs", str(ds.resolve()), str(dst / f"exp031-scorer-{r}")], check=True)
    have = sorted(p.name for p in dst.iterdir() if p.name.startswith("exp031-scorer-"))
    assert have == sorted(f"exp031-scorer-{r}" for r in runs), have


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--base", choices=sorted(BASES), default="n1b")
    ap.add_argument("--runs", nargs="+", required=True)
    a = ap.parse_args()
    b = BASES[a.base]
    link(b["mini"], D31 / f"inputs/{a.name}_mini", a.runs)
    link(b["visible"], D31 / f"inputs/{a.name}_visible", a.runs)
    for k in ("altered", "reencoded"):
        link(b["proof"] / k, D31 / f"proof_inputs/{a.name}" / k, a.runs)
    print(json.dumps({"name": a.name, "base": a.base, "runs": a.runs, "mini": sorted(p.name for p in (D31 / f"inputs/{a.name}_mini").iterdir())}))


if __name__ == "__main__":
    main()
