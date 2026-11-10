"""EXP028 Part C: assemble the PRIVATE Kaggle dataset folder `menoobedrosian/exp028-gen-assets` for P-GEN with the selected generator (DECISIONS 33: encoder EE = E1 + E2, decoder G-B, threshold .3, pool fusion).

    build_gen_assets.py --out DIR [--base DIR]

`--base` is the folder of the first version (vendored wheels, hf_hub, extra_lib, testdata are reused unchanged). The code tarball is rebuilt from the repo so that the stage runs the same sources as the evaluations:
exp028/gen (gen_lib, mist_data, encoder_e2), exp028/prep/subform.py (the version with the first-peak rule, which differs from the first package), exp023/stage (mf_stage = EXP020's Part A scorer, genlib),
plus FRIGID's `src` (mist, dlm) and the harness as before. Weights: MIST-ours (E1), E2, G-B, the corpus NGBoost length model. Files are hard-linked when the filesystem allows, so no extra disk is used;
MANIFEST.json (bytes, sha256 per file) is what the notebook's integrity layer checks. Nothing here reads a label.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D28 = D / "CASMI_Experiment_028"
FRIGID_SRC = D / "external_v2/code/FRIGID/src"
BASE = D28 / "kaggle_assets/exp028-gen-assets"
WEIGHTS = {                                               # published name -> source
    "mist_ours.pt": D28 / "mist/run1/best.pt",
    "e2_best.pt": D28 / "e2/run1/best.pt",
    "dlm_gb1_inference.ckpt": D28 / "assets/dlm_gb1_inference.ckpt",
    "ngb_corpus.joblib": D28 / "token_models/ngb_corpus.joblib",
    "ngb_corpus_features.json": D28 / "token_models/ngb_corpus_features.json",
}
CODE_FILES = {                                            # path inside the tar -> repo file
    "code/exp028/gen/gen_lib.py": REPO / "experiments/exp028/gen/gen_lib.py",
    "code/exp028/gen/mist_data.py": REPO / "experiments/exp028/gen/mist_data.py",
    "code/exp028/gen/encoder_e2.py": REPO / "experiments/exp028/gen/encoder_e2.py",
    "code/exp028/prep/subform.py": REPO / "experiments/exp028/prep/subform.py",
    "code/exp023/stage/mf_stage.py": REPO / "experiments/exp023/stage/mf_stage.py",
    "code/exp023/stage/genlib.py": REPO / "experiments/exp023/stage/genlib.py",
}
REUSED = ("vendor_site.tar.bin", "hf_hub.tar.bin", "extra_lib.tar.bin")


def sha(path: Path, block: int = 1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(block), b""):
            h.update(b)
    return h.hexdigest()


def link_or_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def add_tree(tf: tarfile.TarFile, root: Path, arc: str) -> None:
    """add a directory tree deterministically (sorted, no owner, mtime 0), skipping caches"""
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if "__pycache__" in rel.parts or p.suffix in (".pyc",) or ".egg-info" in str(rel):
            continue
        add_one(tf, p, f"{arc}/{rel.as_posix()}")


def add_one(tf: tarfile.TarFile, p: Path, name: str) -> None:
    ti = tf.gettarinfo(str(p), arcname=name)
    ti.uid = ti.gid = 0
    ti.uname = ti.gname = ""
    ti.mtime = 0
    ti.mode = 0o755 if ti.isdir() else 0o644
    if ti.isfile():
        with open(p, "rb") as f:
            tf.addfile(ti, f)
    else:
        tf.addfile(ti)


def build_code_tar(path: Path, base: Path) -> None:
    with tarfile.open(path, "w") as tf:
        add_tree(tf, FRIGID_SRC, "code/frigid_src")
        add_tree(tf, REPO / "casmi_harness", "code/casmi_harness")
        made = set()
        for arc in sorted(CODE_FILES):
            parts = arc.split("/")[:-1]
            for i in range(1, len(parts) + 1):
                dd = "/".join(parts[:i])
                if dd not in made:
                    made.add(dd)
                    ti = tarfile.TarInfo(dd)
                    ti.type, ti.mode, ti.mtime = tarfile.DIRTYPE, 0o755, 0
                    tf.addfile(ti)
            add_one(tf, CODE_FILES[arc], arc)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--base", type=Path, default=BASE)
    a = ap.parse_args()
    out, base = a.out, a.base
    if out.resolve() == base.resolve():
        raise SystemExit("--out must differ from --base (the first version stays untouched)")
    out.mkdir(parents=True, exist_ok=True)
    for n in REUSED:
        link_or_copy(base / n, out / n)
    if (out / "testdata").exists():
        shutil.rmtree(out / "testdata")
    shutil.copytree(base / "testdata", out / "testdata")
    for name, src in WEIGHTS.items():
        if not src.is_file():
            raise SystemExit(f"missing weight {src}")
        link_or_copy(src, out / "weights" / name)
    build_code_tar(out / "code.tar.bin", base)
    meta = json.loads((base / "dataset-metadata.json").read_text())
    (out / "dataset-metadata.json").write_text(json.dumps(meta) + "\n")
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    files = {}
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name not in ("MANIFEST.json", "dataset-metadata.json"):
            files[p.relative_to(out).as_posix()] = {"bytes": p.stat().st_size, "sha256": sha(p)}
    man = {"dataset": meta["id"], "built_from_commit": commit, "selection": {"encoder": "ee", "decoder": "gB", "fusion": "pool", "threshold": 0.3}, "files": files,
           "sources": {k: str(v) for k, v in WEIGHTS.items()}, "code_files": {k: str(v.relative_to(REPO)) for k, v in CODE_FILES.items()}}
    (out / "MANIFEST.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n")
    total = sum(v["bytes"] for v in files.values())
    print(json.dumps({"out": str(out), "files": len(files), "bytes": total, "GB": round(total / 1e9, 3), "commit": commit}, indent=1))


if __name__ == "__main__":
    main()
