"""EXP031: local input roots for a variant that mounts several of our scorer datasets (the replay and the fast-path proof read them as /kaggle/input).

    link_roots.py --name kk --base n1b --runs k16a k16b k16c k16d k52a k52b k52c k52d
        -> CASMI_Experiment_031/inputs/kk_{mini,visible}, proof_inputs/kk/{altered,reencoded}

A root is the base's root as a tree of file links plus one folder `exp031-scorer-<run>` per run (scorer/package/<run>/dataset, files at the folder's root, as Kaggle
mounts them). Bases: `n1b` (N1b's roots), `own` (N1b + the Mirror dataset, and in the replay root the wide GNPS library: OWN3's roots), `n2` (N2's roots, made once
by `link_roots.py --make-n2`: N1b's without exp029-extlib, plus the pinned snapshots exp031-extlib-gnps-full and exp031-fr3to25). The list of runs must equal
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
         "own": {"mini": D31 / "inputs/own_mini", "visible": D31 / "inputs/mir_visible", "proof": D31 / "proof_inputs/mir"},
         "n2": {"mini": D31 / "inputs/n2_mini", "visible": D31 / "inputs/n2_visible", "proof": D31 / "proof_inputs/n2"}}
N2_DROP, N2_ADD = "exp029-extlib", ("exp031-extlib-gnps-full", "exp031-fr3to25")
EXTRA = {"exp031-gnps-wide": D31 / "inputs/own_mini/exp031-gnps-wide", "exp020-mirror-v2": D31 / "inputs/mir_visible/exp020-mirror-v2"}   # as OWN3's roots hold them


def link(src: Path, dst: Path, runs: list, extra: tuple = ()) -> None:
    if dst.exists():
        raise SystemExit(f"refusing existing {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-rs", str(src.resolve()), str(dst)], check=True)
    for name in extra:
        assert EXTRA[name].is_dir() and not (dst / name).exists(), name
        subprocess.run(["cp", "-rs", str(EXTRA[name].resolve()), str(dst / name)], check=True)
    for r in runs:
        ds = D31 / "scorer/package" / r / "dataset"
        assert (ds / "final_model.pt").is_file() and (ds / "config_used.json").is_file(), ds
        subprocess.run(["cp", "-rs", str(ds.resolve()), str(dst / f"exp031-scorer-{r}")], check=True)
    have = sorted(p.name for p in dst.iterdir() if p.name.startswith("exp031-scorer-"))
    assert have == sorted(f"exp031-scorer-{r}" for r in runs), have


def make_n2() -> None:
    import shutil
    b, n = BASES["n1b"], BASES["n2"]
    for src, dst in ((b["mini"], n["mini"]), (b["visible"], n["visible"]), (b["proof"] / "altered", n["proof"] / "altered"), (b["proof"] / "reencoded", n["proof"] / "reencoded")):
        if dst.exists():
            raise SystemExit(f"refusing existing {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cp", "-rs", str(src.resolve()), str(dst)], check=True)
        assert (dst / N2_DROP).is_dir() and not (dst / N2_DROP).is_symlink()
        shutil.rmtree(dst / N2_DROP)                      # a tree of file links made by the line above
        for slug in N2_ADD:
            snap = D31 / "snapshots" / slug
            subprocess.run(["cp", "-rs", str(snap.resolve()), str(dst / slug)], check=True)
            (dst / slug / "dataset-metadata.json").unlink()        # Kaggle does not mount it
        print(dst, sorted(p.name for p in dst.iterdir()))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--make-n2", action="store_true")
    ap.add_argument("--name")
    ap.add_argument("--base", choices=sorted(BASES), default="n1b")
    ap.add_argument("--runs", nargs="*", default=[])
    ap.add_argument("--extra", nargs="*", default=[], choices=sorted(EXTRA), help="dataset folders beside the runs; must equal the variant's other extra_datasets")
    ap.add_argument("--mini-only", action="store_true", help="only the replay root (a dataset the cells before the guard do not read)")
    a = ap.parse_args()
    if a.make_n2:
        make_n2()
        return
    assert a.name and (a.runs or a.extra), "--name and --runs or --extra are required"
    b = BASES[a.base]
    link(b["mini"], D31 / f"inputs/{a.name}_mini", a.runs, a.extra)
    if not a.mini_only:
        link(b["visible"], D31 / f"inputs/{a.name}_visible", a.runs, a.extra)
        for k in ("altered", "reencoded"):
            link(b["proof"] / k, D31 / f"proof_inputs/{a.name}" / k, a.runs, a.extra)
    print(json.dumps({"name": a.name, "base": a.base, "runs": a.runs, "mini": sorted(p.name for p in (D31 / f"inputs/{a.name}_mini").iterdir())}))


if __name__ == "__main__":
    main()
