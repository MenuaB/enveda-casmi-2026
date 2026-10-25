"""Fetch only exp017_receipt.json of a committed kernel (the full output download includes a large ice_site folder) and check it against the probe fixture.
Usage: receipt_only.py owner/slug D<n> label"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

slug, probe, label = sys.argv[1:4]
D22 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023")
out = D22 / "kaggle_outputs" / label
out.mkdir(parents=True, exist_ok=True)
receipt_path = out / "exp017_receipt.json"
if not receipt_path.exists():
    code = "from kaggle.api.kaggle_api_extended import KaggleApi; a=KaggleApi(); a.authenticate(); a.kernels_output(%r, path=%r, force=True, quiet=True)" % (slug, str(out))
    proc = subprocess.Popen([sys.executable, "-c", code])
    started = time.time()
    while not receipt_path.exists() and proc.poll() is None and time.time() - started < 900:
        time.sleep(2)
    time.sleep(3)
    proc.kill()
receipt = json.loads(receipt_path.read_text())
fixture = next(p for p in (D22 / f"package/{pk}/assets/exp023-probe-assets/probe_{probe}.csv" for pk in ("probes_r2", "probes_final")) if p.exists())
want = hashlib.sha256(fixture.read_bytes()).hexdigest()
ok = (receipt.get("path") == "fast_commit" and receipt.get("status") == "ok" and receipt["fast_path_decision"]["fast"]
      and receipt["submission_sha256"] == want and receipt.get("arm") == f"R-{probe}")
row = {"label": label, "probe": probe, "slug": slug, "arm": receipt.get("arm"), "path": receipt.get("path"), "fast": receipt["fast_path_decision"]["fast"],
       "checks": receipt["fast_path_decision"]["checks"], "submission_sha256": receipt["submission_sha256"], "fixture_sha256": want, "ok": bool(ok)}
print(json.dumps(row))
(D22 / "kaggle_outputs" / f"{label}_receipt_check.json").write_text(json.dumps(row, indent=2) + "\n")
sys.exit(0 if ok else 1)
