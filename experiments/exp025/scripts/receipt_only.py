"""EXP025: fetch only exp017_receipt.json of a committed kernel (the full output download holds a large ice_site folder) and check it against the arm's fixture.
Usage: receipt_only.py owner/slug ARM label FIXTURE_CSV    (ARM in A0 NOHP ...; the receipt must be a fast commit whose submission is the fixture, with an ok forward smoke)"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

slug, arm, label = sys.argv[1:4]
D24 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025")
out = D24 / "kaggle_outputs" / label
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
fixture = Path(sys.argv[4])
want = hashlib.sha256(fixture.read_bytes()).hexdigest()
mirror_arm = False
smoke = receipt.get("forward_smoke") or {}
ok = (receipt.get("path") == "fast_commit" and receipt.get("status") == "ok" and receipt["fast_path_decision"]["fast"]
      and receipt["submission_sha256"] == want and receipt.get("arm") == arm and smoke.get("status") == "ok"
      and (not mirror_arm or (receipt.get("mirror_smoke") or {}).get("status") == "ok"))
row = {"label": label, "arm": receipt.get("arm"), "slug": slug, "path": receipt.get("path"), "fast": receipt["fast_path_decision"]["fast"], "checks": receipt["fast_path_decision"]["checks"],
       "submission_sha256": receipt["submission_sha256"], "fixture_sha256": want, "forward_smoke": smoke.get("status"), "python": smoke.get("python"),
       "mirror_smoke": (receipt.get("mirror_smoke") or {}).get("status"), "assets": receipt.get("assets"), "ok": bool(ok)}
print(json.dumps(row))
(out / "receipt_check.json").write_text(json.dumps(row) + "\n")
sys.exit(0 if ok else 1)
