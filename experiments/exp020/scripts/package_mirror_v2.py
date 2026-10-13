"""EXP020 D: build the private Kaggle dataset folder for the Mirror runner v2 (exp020-mirror-v2 = exp017-mirror-v1 + the parallel-featurisation runner).

    package_mirror_v2.py DIR     copies the v1 package, replaces gl_runner.py by experiments/exp020/mirror_v2/gl_runner.py, rewrites MANIFEST.json (hashes, name, parity notes), dataset-metadata.json
"""
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
V1 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/mirror_pkg/exp017-mirror-v1")
out = Path(sys.argv[1])
if out.exists():
    shutil.rmtree(out)
shutil.copytree(V1, out)
shutil.copyfile(REPO / "experiments/exp020/mirror_v2/gl_runner.py", out / "gl_runner.py")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


m = json.loads((out / "MANIFEST.json").read_text())
m.update(name="exp020-mirror-v2", kaggle_id="menoobedrosian/exp020-mirror-v2", built=time.strftime("%Y-%m-%dT%H:%M:%S"),
         derived_from="exp017-mirror-v1 (same checkpoint, same ms_pred subset, same shims, same gl_fuse.py); only gl_runner.py differs (RUNNER_VERSION exp020-mirror-v2: featurisation in a worker pool and cached per canonical SMILES, "
                      "chunk pipelining, --workers / --amp / --cache-size options; scoring semantics unchanged, fp32 default)")
for rel in list(m["files"]):
    p = out / rel
    m["files"][rel] = {"bytes": p.stat().st_size, "sha256": sha(p)}
(out / "MANIFEST.json").write_text(json.dumps(m, indent=1, sort_keys=True) + "\n")
(out / "dataset-metadata.json").write_text(json.dumps({
    "id": "menoobedrosian/exp020-mirror-v2", "title": "CASMI EXP020 Mirror scorer v2",
    "subtitle": "Private Mirror isomer re-scorer v2 (parallel featurisation), drop-in for exp017-mirror-v1",
    "description": "Private competition dependency: exp017-mirror-v1 with a faster gl_runner.py (worker-pool featurisation). Private use only; see LICENSE-NOTICE.txt.",
    "isPrivate": True, "licenses": [{"name": "other"}]}, indent=2) + "\n")
print("built", out, "manifest sha256", sha(out / "MANIFEST.json"))
