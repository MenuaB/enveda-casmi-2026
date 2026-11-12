"""EXP029 Part D: a verbatim copy of a public notebook on our account (PLAN §4: Copy & Edit verbatim, inputs as attached, the author's commit mode, GPU T4, internet off).

    make_verbatim.py REF --slug exp029-c1 [--out DIR]

Pulls the notebook's latest version (the only one the API serves) into CASMI_Experiment_029/verbatim/<slug>/source/ (untrusted data, hashed), copies the .ipynb byte for byte into
<slug>/kaggle/ and writes kernel-metadata.json for menoobedrosian/<slug> with the source's own dataset / kernel / model / competition sources, its docker image ("original"
pinning), GPU on, internet off, T4, private. Nothing is changed in the notebook and nothing is executed here. A verbatim copy is a measurement, never a candidate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029")
OWNER = "menoobedrosian"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ref")
    ap.add_argument("--slug", required=True)
    a = ap.parse_args()
    root = D29 / "verbatim" / a.slug
    src_dir, kdir = root / "source", root / "kaggle"
    src_dir.mkdir(parents=True, exist_ok=True)
    kdir.mkdir(parents=True, exist_ok=True)
    api = KaggleApi()
    api.authenticate()
    api.kernels_pull(a.ref, path=str(src_dir), metadata=True)
    meta = json.loads((src_dir / "kernel-metadata.json").read_text())
    nb_src = src_dir / meta["code_file"]
    nb_dst = kdir / meta["code_file"]
    nb_dst.write_bytes(nb_src.read_bytes())
    # the title must slugify to the id, else Kaggle creates the kernel under the title's slug (exp029-f0-t4 became exp029-f0-t4-rehearsal)
    km = {"id": f"{OWNER}/{a.slug}", "title": " ".join(a.slug.split("-")).upper(), "code_file": meta["code_file"], "language": meta.get("language", "python"),
          "kernel_type": meta.get("kernel_type", "notebook"), "is_private": True, "enable_gpu": True, "enable_tpu": False, "enable_internet": False,
          "keywords": meta.get("keywords", []), "dataset_sources": [d for d in meta.get("dataset_sources", []) if d], "kernel_sources": meta.get("kernel_sources", []),
          "competition_sources": meta.get("competition_sources", []), "model_sources": meta.get("model_sources", []), "machine_shape": "NvidiaTeslaT4"}
    if meta.get("docker_image"):
        km.update(docker_image=meta["docker_image"], docker_image_pinning_type="original")
    (kdir / "kernel-metadata.json").write_text(json.dumps(km, indent=2) + "\n")
    blank = [d for d in meta.get("dataset_sources", []) if not d]
    rec = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": a.ref, "kernel": km["id"], "source_notebook_sha256": sha(nb_src), "copy_sha256": sha(nb_dst),
           "byte_identical": sha(nb_src) == sha(nb_dst), "source_metadata": meta, "kernel_metadata": km, "blank_private_sources_dropped": len(blank)}
    (root / "verbatim_record.json").write_text(json.dumps(rec, indent=1, default=str) + "\n")
    print(json.dumps({k: rec[k] for k in ("source", "kernel", "source_notebook_sha256", "byte_identical", "blank_private_sources_dropped")}, indent=1))


if __name__ == "__main__":
    main()
