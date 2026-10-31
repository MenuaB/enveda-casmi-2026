"""EXP026: manifests/assets_manifest.json = every asset an EXP026 arm mounts, with sha256 (per file, from the pinned manifests), licence and eligibility status.

A0's snapshots keep EXP025's per-file hashes (experiments/exp025/manifests/assets_manifest.json); the EXP026 additions are hashed here.

    python make_assets_manifest.py
"""
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
a25 = json.loads((REPO / "experiments/exp025/manifests/assets_manifest.json").read_text())


def agg(files):
    return dict(files=len(files), bytes=sum(int(f["bytes"]) for f in files), sha256_of_listing=hashlib.sha256(json.dumps(sorted((f["path"], f["sha256"]) for f in files)).encode()).hexdigest())


LICENCE = {
    "dmitriigluzdov__casmi26-attributed-v4g-reproduction-assets": ("CC-BY-NC-SA-4.0 (repackages prvsiyan / ahmedberatozer / dmitriigluzdov data; training code of the v3 / v4b weights unpublished)", "NOT eligible per the host's Oct 27 statement unless the training code is supplied; A0 depends on it; measurement-only for EXP026 stages"),
    "dmitriigluzdov__casmi26-fold-safe-fpnet": ("other (non-commercial data allowed per the host, Oct 17); fold-safe FPNet needs its training code", "check the source notebook; A0 dependency"),
    "dmitriigluzdov__casmi26-natural-product-knowledge-table": ("other (open non-commercial data allowed, Oct 17)", "A0 dependency"),
    "dmitriigluzdov__casmi26-natural-product-panel-benchmark": ("other (open non-commercial data allowed, Oct 17)", "A0 dependency"),
    "dmitriigluzdov__casmi26-pubchem-popularity-prior": ("other (PubChem-derived counts; open non-commercial data allowed, Oct 17)", "A0 dependency"),
    "sanpier__casmi-spectrum-model-v1": ("Apache-2.0 (trained on train.parquet per the author; training script needed in a winner's package)", "A0 dependency"),
    "sanpier__catalogue-experiment-saner": ("see source", "A0 dependency"),
}
out = {"experiment": "EXP026", "a0_snapshots": {}, "exp026_additions": {}}
for k, files in a25.items():
    lic, status = LICENCE.get(k, ("see source", "A0 dependency"))
    out["a0_snapshots"][k] = dict(agg(files), licence=lic, status=status, per_file_manifest="experiments/exp025/manifests/assets_manifest.json")
for name, root, lic, status in (
    ("exp020-universe-v1", D / "CASMI_Experiment_020/kaggle/exp020-universe-v1", "ours; built from PubChem (public domain), COCONUT 2026 / LOTUS / NPAtlas (CC0 / CC BY), the pipeline pool and the train library", "compliant"),
    ("exp020-mirror-v2", D / "CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2", "ours: MSG GLACIER weights (MIT, MassSpecGym-trained) fine-tuned on train.parquet with our own code (EXP016 / EXP020)", "compliant if the training code ships with the package"),
):
    man = json.loads((root / "MANIFEST.json").read_text())["files"]
    files = [dict(path=p, bytes=v["bytes"], sha256=v["sha256"]) for p, v in sorted(man.items()) if p != "dataset-metadata.json"]
    out["exp026_additions"][name] = dict(agg(files), licence=lic, status=status, manifest_sha256=hashlib.sha256((root / "MANIFEST.json").read_bytes()).hexdigest())
tm = json.loads((D / "CASMI_Experiment_026/assets_pkg/exp026-nc-assets/MANIFEST.json").read_text())
out["exp026_additions"]["exp026-nc-assets"] = dict(agg([dict(path=p, bytes=v["bytes"], sha256=v["sha256"]) for p, v in tm["files"].items()]), licence="flags derived from ChEBI / LIPID MAPS (CC BY 4.0) and PubChemLite (CC0)",
                                                  status="compliant", manifest_sha256=hashlib.sha256((D / "CASMI_Experiment_026/assets_pkg/exp026-nc-assets/MANIFEST.json").read_bytes()).hexdigest())
out["exp026_additions"]["formula_score_T.json"] = dict(sha256=hashlib.sha256((REPO / "experiments/exp020/manifests/formula_score_T.json").read_bytes()).hexdigest(), licence="ours (EXP020)", status="compliant")
out["exp026_additions"]["stage code"] = {p: hashlib.sha256((REPO / "experiments/exp026/stage" / p).read_bytes()).hexdigest() for p in ("nc_stage.py", "nc_rows.py", "netlib.py", "transformations.json")}
out["fpnet_logits_note"] = "the v3 FPNet logits (fpnet-full1, inside the v4g bundle) are used only by the FPM scorer and by the NC stage's formula votes via A0's own lists; FPM is measurement-only (EXP026_IDEAS section 4)"
(REPO / "experiments/exp026/manifests/assets_manifest.json").write_text(json.dumps(out, indent=1))
print("ok", {k: len(v) for k, v in out.items() if isinstance(v, dict)})
