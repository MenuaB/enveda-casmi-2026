"""EXP023: the generation-assets dataset (private Kaggle dataset `exp023-gen-assets`).

  keys_sorted.npy   sorted official-key universe (94.47M x S14): the novelty filter's universe
  np_model/         RDKit Contrib NP_Score (BSD): npscorer.py + publicnp.model.bin (the gzip pickle publicnp.model.gz under a neutral name: Kaggle decompresses *.gz uploads)
  edit_prior.json   edit priors from COCONUT / NP-database pairs (scripts/edit_prior.py)
  formula_model.json  EXP020's frozen formula score weights (CV tables stripped)
  MANIFEST.json     bytes + sha256 (sha256 of files over 256 MB is size-checked only at run time)
    package_assets.py OUT
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D23 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023")


def digest(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "np_model").mkdir(exist_ok=True)
    shutil.copyfile(D23 / "assets/np_model/npscorer.py", out / "np_model/npscorer.py")
    # Kaggle silently decompresses *.gz uploads (the stored size changes): ship the gzip pickle under a neutral name
    shutil.copyfile(D23 / "assets/np_model/publicnp.model.gz", out / "np_model/publicnp.model.bin")
    stale = out / "np_model/publicnp.model.gz"
    if stale.exists():
        stale.unlink()
    shutil.copyfile(REPO / "experiments/exp023/manifests/edit_prior.json", out / "edit_prior.json")
    fm = json.loads((REPO / "experiments/exp020/manifests/formula_score_T.json").read_text()) | {"cv": None}
    (out / "formula_model.json").write_text(json.dumps(fm, sort_keys=True))
    if not (out / "keys_sorted.npy").exists() or (out / "keys_sorted.npy").stat().st_size != (D23 / "assets/keys_sorted.npy").stat().st_size:
        shutil.copyfile(D23 / "assets/keys_sorted.npy", out / "keys_sorted.npy")
    files = {}
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name not in ("MANIFEST.json", "dataset-metadata.json"):
            files[str(p.relative_to(out))] = {"bytes": p.stat().st_size, "sha256": digest(p) if p.stat().st_size < (1 << 28) else "size-only"}
    (out / "MANIFEST.json").write_text(json.dumps({"name": "exp023-gen-assets", "built": "2026-10-21", "files": files}, indent=1, sort_keys=True))
    (out / "dataset-metadata.json").write_text(json.dumps({
        "title": "EXP023 gen assets", "id": "menoobedrosian/exp023-gen-assets", "subtitle": "Private EXP023 generation assets (keys, NP prior, edit priors)", "licenses": [{"name": "other"}],
        "description": "Private EXP023 assets: sorted official-key universe, RDKit Contrib NP_Score model (BSD), COCONUT edit priors, frozen formula score weights."}, indent=2) + "\n")
    print(json.dumps({"manifest_sha256": digest(out / "MANIFEST.json"), "files": {k: v["bytes"] for k, v in files.items()}}, indent=1))


if __name__ == "__main__":
    main()
