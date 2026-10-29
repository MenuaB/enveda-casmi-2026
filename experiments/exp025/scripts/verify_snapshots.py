"""EXP025: verify that each private Kaggle snapshot stores exactly the files (names and byte sizes) of assets_manifest.json (Kaggle can rewrite files on upload, e.g. decompress *.gz).
    verify_snapshots.py [slug ...]"""
import json
import sys
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_a0 as B  # noqa: E402

manifest = json.loads((REPO / "experiments/exp025/manifests/assets_manifest.json").read_text())
api = KaggleApi()
api.authenticate()
ok = True
for slug in sys.argv[1:] or B.SNAPSHOT_SLUGS:
    want = {B.snapshot_path(slug, r["path"]): r["bytes"] for r in manifest[B.DS_DIR[slug]]}
    have, token = {}, None
    while True:
        resp = api.dataset_list_files(f"{B.OWNER}/{slug}", page_token=token, page_size=200)
        for f in resp.files:
            have[f.name] = f.total_bytes
        token = getattr(resp, "next_page_token", None)
        if not token:
            break
    bad = {k: (v, have.get(k)) for k, v in want.items() if have.get(k) != v}
    extra = sorted(set(have) - set(want))
    print(json.dumps({"slug": slug, "files": len(want), "remote": len(have), "mismatch": dict(list(bad.items())[:5]), "n_mismatch": len(bad), "extra": extra[:5]}))
    ok = ok and not bad and not extra
sys.exit(0 if ok else 1)
