"""EXP030: push gate of the NIT measurement kernel `exp030-nit` (private, never submitted; PLAN 3.1).

    presubmit_nit.py

Checks: the notebook = F0's packaged notebook (sha 24998e46) + the NIT first cell + the cleanup cell, with '/kaggle/input' replaced by the mirror path in F0's cells and nothing
else; the NIT first cell pins the dataset files' sha256; the NIT dataset holds no structure column; kernel metadata private / no internet / T4 / F0's docker image / F0's ten
datasets + exp030-nit-inputs; every mounted dataset exists on Kaggle with the expected file sizes; the CPU preflight of THIS notebook reached the frozen pipeline's engine 2 on
the NIT spectra (canonical test = the 400 NIT ids, E004 runtime path = the mirror); quota (used + 3 h < allowance and EXP030's Kaggle budget <= 20,000 s before Nov 21);
Kaggle GPU sessions < 2. Writes manifests/presubmit_push_nit.json.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp029/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import presubmit_f0 as PF  # noqa: E402
import build_nit_kernel as BK  # noqa: E402

D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
OUT = REPO / "experiments/exp030/manifests"
CHECKS: list[dict] = []


def check(name, ok, detail=None):
    CHECKS.append({"check": name, "ok": bool(ok), "detail": detail})
    print(("ok   " if ok else "FAIL ") + name, "" if ok else json.dumps(detail, default=str)[:600], flush=True)


def main() -> None:
    from kaggle.api.kaggle_api_extended import KaggleApi
    from kaggle_ops import seconds as secs
    api = KaggleApi()
    api.authenticate()
    pkg = D30 / "package/nit"
    rec = json.loads((pkg / "package_record.json").read_text())
    nb = Path(rec["notebook"])
    check("notebook file = package record", PF.sha(nb) == rec["notebook_sha256"])
    cells = json.loads(nb.read_text())["cells"]
    f0 = json.loads(Path(rec["f0_notebook"]).read_text())["cells"]
    src = lambda c: "".join(c["source"])
    man = rec["nit_manifest"]
    want_first = BK.first_cell(man["files"]["nit_test.parquet"]["sha256"], man["files"]["nit_sample_submission.csv"]["sha256"], man["molecules"], man["spectra"])
    same = (len(cells) == len(f0) + 2 and src(cells[1]) == want_first and src(cells[-1]) == BK.LAST_CELL
            and all((src(a) == (src(b).replace("/kaggle/input", BK.MIRROR) if b["cell_type"] == "code" else src(b))) and a["cell_type"] == b["cell_type"] for a, b in zip([cells[0]] + cells[2:-1], f0)))
    check("notebook = F0 (24998e46) + NIT first cell + cleanup cell, '/kaggle/input' -> mirror in F0's cells, nothing else", same and PF.sha(Path(rec["f0_notebook"])) == rec["f0_notebook_sha256"])
    ds = Path(rec["dataset_dir"])
    HPY = "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python"     # the Kaggle venv has no pandas / pyarrow
    def ids_cols(p):
        out = subprocess.run([HPY, "-I", "-c", "import sys, json, pandas as pd; t = pd.read_parquet(sys.argv[1]); print(json.dumps([sorted(t.columns), sorted(set(t.molecule_id.astype(str)))]))", str(p)],
                             capture_output=True, text=True, check=True).stdout
        c, i = json.loads(out.strip().splitlines()[-1])
        return set(c), set(i)
    cols, nit_ids = ids_cols(ds / "nit_test.parquet")
    check("NIT dataset: spectra and anonymous ids only (no structure / label column)", not (cols & {"smiles", "truth_key", "truth_smiles", "inchikey", "formula"}), sorted(cols))
    km = json.loads((pkg / "kaggle/kernel-metadata.json").read_text())
    f0m = json.loads(Path(rec["f0_notebook"]).parent.joinpath("kernel-metadata.json").read_text())
    check("kernel metadata: private, no internet, GPU T4, F0's docker image, F0's ten datasets + exp030-nit-inputs", km["is_private"] is True and km["enable_internet"] is False
          and km["enable_gpu"] is True and km.get("machine_shape") == "NvidiaTeslaT4" and km.get("docker_image") == f0m.get("docker_image")
          and km["dataset_sources"] == f0m["dataset_sources"] + [rec["dataset"]] and km["id"] == rec["kernel"])
    bad = {}
    for d in km["dataset_sources"]:
        try:
            rf = PF.remote_files(api, d)
        except Exception as e:
            bad[d] = repr(e)[:200]
            continue
        if d == rec["dataset"]:
            want = {k: v["bytes"] for k, v in man["files"].items()}
            got = {k: rf.get(k) for k in want}
            if want != got:
                bad[d] = {"want": want, "got": got}
        elif not rf:
            bad[d] = "no files"
    check("every mounted dataset exists on Kaggle (NIT dataset: names and sizes = the package)", not bad, bad)
    P = D30 / "proof/nit_preflight"
    st = json.loads((P / "run_state.json").read_text()) if (P / "run_state.json").is_file() else {}
    can = ids_cols(P / "canonical_comp/test.parquet")[1] if (P / "canonical_comp/test.parquet").is_file() else set()
    log = (P / "submission_pipeline.log").read_text(errors="replace") if (P / "submission_pipeline.log").is_file() else ""
    check("CPU preflight of THIS notebook: mirror ready, full path, frozen pipeline reached engine 2 on exactly the NIT ids, E004 runtime path = mirror",
          st.get("notebook_sha256") == rec["notebook_sha256"] and st.get("stopped_by_harness") == "eng/eng_runner.py exists" and can == nit_ids
          and "exp030_nit_input/competitions/enveda-CASMI26-molecule-id-mass-spectra" in log, {"state": {k: st.get(k) for k in ("status", "stopped_by_harness", "wall_s")}, "canon_ids": len(can)})
    raw = json.loads(str(api.quota_view()))
    gq = raw["gpuQuota"]
    used, allowed = secs(gq["timeUsed"]), secs(gq["totalTimeAllowed"])
    check("GPU quota: used + 3 h < weekly allowance; EXP030 Kaggle budget: used + ~9,700 s <= 20,000 s before Nov 21", used + 3 * 3600 < allowed and used + 9700 <= 20000,
          {"used_s": used, "allowed_s": allowed, "refresh": raw.get("quotaRefreshTime")})
    busy = {}
    for k in api.kernels_list(mine=True, sort_by="dateRun", page_size=20) or []:
        try:
            s = str(api.kernels_status(k.ref).status)
        except Exception:
            continue
        if any(x in s for x in ("RUNNING", "QUEUED")):
            busy[k.ref] = s
    check(f"Kaggle GPU sessions running or queued ({len(busy)}) < 2 and none for exp030-nit", len(busy) < 2 and rec["kernel"] not in busy, busy)
    r = {"stage": "push", "all_ok": all(c["ok"] for c in CHECKS), "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "created_epoch": time.time(),
         "notebook_sha256": rec["notebook_sha256"], "head": subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
         "checks": CHECKS}
    (OUT / "presubmit_push_nit.json").write_text(json.dumps(r, indent=1, default=str) + "\n")
    print(json.dumps({"all_ok": r["all_ok"], "failed": [c["check"] for c in CHECKS if not c["ok"]]}, indent=1))
    sys.exit(0 if r["all_ok"] else 1)


if __name__ == "__main__":
    main()
