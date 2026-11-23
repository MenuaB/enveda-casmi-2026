"""EXP031 scorer: package a finished training run for the notebook.

    pack.py --run l1     ->  CASMI_Experiment_031/scorer/package/l1/
                               SOURCE.json                              the record variants.scorer_model_edits reads (bundle folder, the two hashes, the slug)
                               dataset/dataset-metadata.json            private Kaggle dataset menoobedrosian/exp031-scorer-l1
                               dataset/{final_model.pt, config_used.json, training_result.json, history.json, SOURCE.json}      files at the dataset's root
                             CASMI_Experiment_031/inputs/sc_l1_{mini,visible}, proof_inputs/sc_l1/{altered,reencoded}
                               N1b's local input roots (file links) plus the new dataset, for the replay and the fast-path proof

The notebook's `_swap_to_ours` takes a folder that holds final_model.pt + config_used.json; the EXP031 edit selects the model by its sha256 and checks the config's.
The files sit at the dataset's root: Kaggle stored b1's one-folder upload flat (2026-11-18), so a folder name is nothing to rely on, and the local roots must show the
same layout as the mount.
Upload: experiments/exp031/scripts/kaggle_dataset.py create <package>/dataset (private).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
ROOT = D31 / "scorer"
REPO = Path(__file__).resolve().parents[3]
OWNER = "menoobedrosian"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""):
            h.update(b)
    return h.hexdigest()


def link_root(src: Path, dst: Path, ds_name: str, ds_dir: Path) -> None:
    """A copy of an input root as a tree of file links, plus the new dataset folder."""
    if dst.exists():
        raise SystemExit(f"refusing existing {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-rs", str(src.resolve()), str(dst)], check=True)
    subprocess.run(["cp", "-rs", str(ds_dir.resolve()), str(dst / ds_name)], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    run = ROOT / "runs" / a.run
    done = (run / "DONE").read_text().strip()
    res = json.loads((run / "training_result.json").read_text())
    assert sha(run / "final_model.pt") == done == res["final_model_sha256"], "final_model.pt differs from its DONE record"
    out = ROOT / "package" / a.run
    if out.exists():
        raise SystemExit(f"refusing existing {out}")
    name = f"exp031-scorer-{a.run}"
    b = out / "dataset"
    b.mkdir(parents=True)
    for n in ("final_model.pt", "config_used.json", "training_result.json", "history.json"):
        shutil.copy2(run / n, b / n)
    audit = json.loads((ROOT / "cache/full/data_audit.json").read_text())
    cache = res.get("cache", "full")                 # a wider cache (prep_ext.py): train.parquet's rows + external-only molecules of the libraries we hold
    ext = json.loads((ROOT / "cache" / cache / "data_audit.json").read_text()) if cache != "full" else None
    pieces = (run / "pieces.log").read_text().splitlines() if (run / "pieces.log").is_file() else []
    src = {"experiment": "EXP031 scorer", "run": a.run, "slug": f"{OWNER}/{name}", "layout": "flat",
           "final_model_sha256": sha(b / "final_model.pt"), "config_used_sha256": sha(b / "config_used.json"),
           "config": json.loads((b / "config_used.json").read_text()), "training_result": res,
           "code": {"kit": "sanpier/casmi-spectrum-model-v1 (Saner Turhaner); model.py / features.py / train.py unchanged in experiments/exp031/scorer/kit; "
                           "stated Apache-2.0 on popwenman's public notebook casmi26-scorer-train-v80",
                    "trainer": res.get("trainer", "experiments/exp031/scorer/train_x.py"), "prepare": "experiments/exp031/scorer/prep.py", "pieces": pieces,
                    "packed_at_commit": subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()},
           "data": {"train_parquet_sha256": audit["train_sha256"], "spectra": audit["spectra"], "molecules": audit["molecules"],
                    "equals_public_v80_audit": audit.get("equals_public_v80_audit"),
                    "external_data": "none" if ext is None else {"cache": cache, "external_spectra": ext["external_spectra"],
                                                                 "external_only_molecules": ext["external_only_molecules"], "rule": ext["rule"],
                                                                 "sources": {k: {"accepted": v.get("accepted", 0), "identities": v["identities_with_accepted_spectra"],
                                                                                 "licence": v["licence"]} for k, v in ext["sources"].items()}}},
           "licence_note": ("weights trained by us from random initialisation on the competition's train.parquet only (competition data: CC BY-NC 4.0, non-commercial); "
                            "no NIST data, no public checkpoint") if ext is None else
                           ("weights trained by us from random initialisation on the competition's train.parquet (CC BY-NC 4.0) and external reference spectra: "
                            + ext["licence_flag"] + "; no NIST data (library names containing NIST are left out), no public checkpoint")}
    (b / "SOURCE.json").write_text(json.dumps(src, indent=1) + "\n")
    (out / "SOURCE.json").write_text(json.dumps(src, indent=1) + "\n")
    (out / "dataset/dataset-metadata.json").write_text(json.dumps({"title": name, "id": f"{OWNER}/{name}", "licenses": [{"name": "other"}]}, indent=2) + "\n")
    ds = out / "dataset"
    link_root(D30 / "inputs/n1b_mini", D31 / f"inputs/sc_{a.run}_mini", name, ds)
    link_root(D30 / "inputs/n1b_visible", D31 / f"inputs/sc_{a.run}_visible", name, ds)
    for k in ("altered", "reencoded"):
        link_root(D30 / "proof_inputs/n1b" / k, D31 / f"proof_inputs/sc_{a.run}" / k, name, ds)
    print(json.dumps({k: src[k] for k in ("run", "slug", "layout", "final_model_sha256", "config_used_sha256")}, indent=1))
    print("dataset folder", ds, "bytes", sum(p.stat().st_size for p in ds.rglob("*") if p.is_file()))


if __name__ == "__main__":
    main()
