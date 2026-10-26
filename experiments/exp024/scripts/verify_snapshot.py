"""EXP024: compare a Kaggle dataset's stored files (names, bytes) with a local folder. Kaggle may rewrite files (it decompresses *.gz uploads).
    verify_snapshot.py SLUG LOCAL_DIR
"""
import json
import sys
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

slug, local = sys.argv[1], Path(sys.argv[2])
api = KaggleApi()
api.authenticate()
remote = {f.name: f.total_bytes for f in api.dataset_list_files(slug).files}
want = {p.name: p.stat().st_size for p in local.iterdir() if p.is_file() and p.name != "dataset-metadata.json"}
bad = {k: (v, remote.get(k)) for k, v in want.items() if remote.get(k) != v}
extra = sorted(set(remote) - set(want) - {"dataset-metadata.json"})
print(json.dumps({"slug": slug, "files": len(want), "mismatch": bad, "unexpected_remote_files": extra}))
sys.exit(1 if bad or extra else 0)
