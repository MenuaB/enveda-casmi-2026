"""EXP023: verify that a Kaggle dataset's stored files match the local MANIFEST (names and byte sizes) after upload. Kaggle can rewrite files (it decompresses *.gz uploads), which would make the notebook's
manifest check fail and every probe fall back to placeholders.
    verify_kaggle_dataset.py SLUG LOCAL_DIR
"""
import json
import sys
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

slug, local = sys.argv[1], Path(sys.argv[2])
manifest = json.loads((local / "MANIFEST.json").read_text())["files"] if (local / "MANIFEST.json").exists() else json.loads((local / "FIXTURE_MANIFEST.json").read_text())["files"]
api = KaggleApi()
api.authenticate()
remote = {f.name: f.total_bytes for f in api.dataset_list_files(slug).files}
bad = {k: (v["bytes"], remote.get(k)) for k, v in manifest.items() if remote.get(k) != v["bytes"]}
extra = sorted(set(remote) - set(manifest) - {"MANIFEST.json", "FIXTURE_MANIFEST.json", "dataset-metadata.json"})
print(json.dumps({"slug": slug, "files": len(manifest), "mismatch": bad, "unexpected_remote_files": extra}))
sys.exit(1 if bad or extra else 0)
