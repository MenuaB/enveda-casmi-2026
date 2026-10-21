"""Download a committed kernel's output and verify its fast-commit receipt against the probe fixture. Usage: fetch_receipt.py owner/slug D<n> label"""
import hashlib
import json
import sys
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

slug, probe, label = sys.argv[1:4]
D22 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023")
out = D22 / "kaggle_outputs" / label
out.mkdir(parents=True, exist_ok=True)
api = KaggleApi()
api.authenticate()
api.kernels_output(slug, path=str(out), force=True, quiet=True)
receipt = json.loads((out / "exp017_receipt.json").read_text())
fixture = D22 / "package/probes_final/assets/exp023-probe-assets" / f"probe_{probe}.csv"
want = hashlib.sha256(fixture.read_bytes()).hexdigest()
got = hashlib.sha256((out / "submission.csv").read_bytes()).hexdigest() if (out / "submission.csv").exists() else None
ok = receipt.get("path") == "fast_commit" and receipt.get("status") == "ok" and receipt["fast_path_decision"]["fast"] and receipt["submission_sha256"] == want == got
print(json.dumps({"label": label, "probe": probe, "arm": receipt.get("arm"), "path": receipt.get("path"), "fast": receipt["fast_path_decision"]["fast"], "checks": receipt["fast_path_decision"]["checks"],
                  "submission_sha256": receipt["submission_sha256"], "fixture_sha256": want, "output_sha256": got, "ok": bool(ok)}))
(out / "receipt_check.json").write_text(json.dumps({"ok": bool(ok), "fixture_sha256": want, "output_sha256": got}) + "\n")
sys.exit(0 if ok else 1)
