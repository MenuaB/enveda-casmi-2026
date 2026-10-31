"""EXP026: package the NC assets as a private Kaggle dataset folder (tier.npy + MANIFEST.json + ATTRIBUTION.md + dataset-metadata.json).

    python make_nc_assets_dataset.py     -> $D26/assets_pkg/exp026-nc-assets/
"""
import hashlib
import json
import shutil
from pathlib import Path

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026")
SRC = D / "assets/tier.npy"
OUT = D / "assets_pkg/exp026-nc-assets"
OUT.mkdir(parents=True, exist_ok=True)
shutil.copyfile(SRC, OUT / "tier.npy")
h = hashlib.sha256((OUT / "tier.npy").read_bytes()).hexdigest()
stats = json.loads((D / "assets/tier_stats.json").read_text())
assert stats["sha256"] == h
(OUT / "MANIFEST.json").write_text(json.dumps({"dataset": "exp026-nc-assets", "files": {"tier.npy": {"bytes": (OUT / "tier.npy").stat().st_size, "sha256": h}}, "tier_stats": stats,
                                               "layout": "tier.npy: uint8 per row of exp020-universe-v1 (= CASMI_Experiment_020/universe_idx rows); bit0 ChEBI / LIPID MAPS, bit1 PubChemLite"}, indent=2) + "\n")
(OUT / "ATTRIBUTION.md").write_text("# EXP026 NC assets\n\ntier.npy flags rows of the EXP020 universe that match (official InChIKey14, recomputed from SMILES) a structure of the EXP024 snapshots "
                                    "exp024-chebi-lmsd-v1 (ChEBI, EMBL-EBI, and LIPID MAPS LMSD, CC BY 4.0) and exp024-pubchemlite-cc0-v1 (PubChemLite, CC0). Only flags are shipped, no structures.\n")
(OUT / "dataset-metadata.json").write_text(json.dumps({"title": "EXP026 NC assets", "id": "menoobedrosian/exp026-nc-assets", "licenses": [{"name": "CC-BY-4.0"}],
                                                      "description": "Private EXP026 catalogue-tier flags aligned to the exp020-universe-v1 rows (ChEBI / LIPID MAPS CC BY 4.0; PubChemLite CC0). See ATTRIBUTION.md."}, indent=2) + "\n")
print("ok", h)
