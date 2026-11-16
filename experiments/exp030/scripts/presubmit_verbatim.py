"""EXP029 Part D: gate before a verbatim copy is pushed and before it is submitted (a measurement, never a candidate; PLAN §4).

    presubmit_verbatim.py push   --slug exp029-c1
    presubmit_verbatim.py submit --slug exp029-c1 --version V

push: the copy is byte-identical to the pulled source; the source passed the static leak audit (0 visible ids, 0 InChIKey / SMILES literals); every attached dataset and kernel
source exists and is readable from our account; kernel metadata private / no internet / GPU T4; quota, running Kaggle GPU sessions (< 2), submissions today (< 5), EXP029
submissions (< 5). submit: the push receipt passed (< 72 h), the kernel's latest run is COMPLETE, and the same submission counts.
Writes manifests/presubmit_<stage>_<slug>.json and, for submit, manifests/presubmit_submit.json (read by kaggle_ops.py submit --receipt).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
OUT = REPO / "experiments/exp030/manifests"
OWNER = "menoobedrosian"
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
HARNESS_PY = "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python"
VISIBLE_TEST = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition/test.parquet")
CHECKS: list[dict] = []


def check(name: str, ok: bool, detail=None) -> bool:
    CHECKS.append({"check": name, "ok": bool(ok), "detail": detail})
    print(("ok   " if ok else "FAIL ") + name, "" if ok else json.dumps(detail, default=str)[:700], flush=True)
    return bool(ok)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["push", "submit"])
    ap.add_argument("--slug", required=True)
    ap.add_argument("--version", type=int)
    a = ap.parse_args()
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    root = D29 / "verbatim" / a.slug
    rec = json.loads((root / "verbatim_record.json").read_text())
    km = json.loads((root / "kaggle/kernel-metadata.json").read_text())
    nb = root / "kaggle" / km["code_file"]
    src = root / "source" / km["code_file"]
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    check("copy byte-identical to the pulled source and to the record", sha(nb) == sha(src) == rec["copy_sha256"] == rec["source_notebook_sha256"])
    check("kernel metadata: our id, private, no internet, GPU T4, competition source", km["id"] == f"{OWNER}/{a.slug}" and km["is_private"] is True and km["enable_internet"] is False
          and km["enable_gpu"] is True and km.get("machine_shape") == "NvidiaTeslaT4" and km["competition_sources"] == [COMPETITION])
    # the Kaggle venv has no pyarrow: the static audit runs in the harness venv (RDKit / pyarrow), isolated, on the pulled file as data
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import audit_sources as AS, pyarrow.parquet as pq; "
            "t = pq.read_table(sys.argv[2], columns=['molecule_id', 'spectrum_id']).to_pandas(); "
            "from pathlib import Path; print(json.dumps(AS.audit(Path(sys.argv[3]), set(t.molecule_id.astype(str)), set(t.spectrum_id.astype(str))), default=str))")
    res = subprocess.run([HARNESS_PY, "-I", "-c", code, str(REPO / "experiments/exp024/scripts"), str(VISIBLE_TEST), str(src)], capture_output=True, text=True)
    if res.returncode:
        raise SystemExit(f"static audit failed: {res.stderr[-2000:]}")
    au = json.loads(res.stdout.strip().splitlines()[-1])
    leak = {k: (v["visible_mol_ids"], v["visible_spec_ids"], v["inchikey_literals"]) for k, v in au["leak_text"].items()}
    check("static leak audit of the source: 0 visible ids, 0 InChIKey literals, 0 SMILES literals, no big literal collections",
          all(x == (0, 0, 0) for x in leak.values()) and au["smiles_like_string_literals"] == 0 and not au["big_literal_collections"], {"leak": leak, "smiles": au["smiles_like_string_literals"]})
    missing = {}
    for ds in km.get("dataset_sources", []):
        try:
            api.dataset_list_files(ds, page_size=5)
        except Exception as e:
            missing[ds] = repr(e)[:160]
    for ks in km.get("kernel_sources", []):
        try:
            api.kernels_status(ks)
        except Exception as e:
            missing[ks] = repr(e)[:160]
    check("every attached dataset / kernel source exists and is readable from our account", not missing, missing)
    check("no blank (private) source dropped from the source's metadata", rec.get("blank_private_sources_dropped", 0) == 0, rec.get("blank_private_sources_dropped"))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    sub_today = [s for s in api.competition_submissions(COMPETITION, page_size=100) if str(getattr(s, "date", ""))[:10] == today]
    ledger = D29 / "ledger.jsonl"
    n29 = sum(1 for x in ledger.read_text().splitlines() if x.strip() and json.loads(x).get("event") == "submitted") if ledger.exists() else 0
    check(f"submissions today ({len(sub_today)}) < 5", len(sub_today) < 5)
    check(f"EXP030 submissions so far ({n29}) < 6 (PLAN §5)", n29 < 6)
    if a.stage == "push":
        busy = {}
        for k in api.kernels_list(mine=True, sort_by="dateRun", page_size=20) or []:
            try:
                s = str(api.kernels_status(k.ref).status)
            except Exception:
                continue
            if any(x in s for x in ("RUNNING", "QUEUED")):
                busy[k.ref] = s
        check(f"Kaggle GPU sessions running or queued ({len(busy)}) < 2", len(busy) < 2, busy)
        raw = json.loads(str(api.quota_view()))
        gq = raw.get("gpuQuota", {})
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from kaggle_ops import seconds as sec       # Kaggle durations: '21600s', '270.85.0s'
        used, allowed = sec(gq.get("timeUsed", 0)), sec(gq.get("totalTimeAllowed", 0))
        check("GPU quota: used + 1 h < weekly allowance", allowed > 0 and used + 3600 < allowed, {"used_s": used, "allowed_s": allowed})
    else:
        push = json.loads((OUT / f"presubmit_push_{a.slug}.json").read_text())
        check("push receipt passed (< 72 h)", push["all_ok"] and time.time() - push["created_epoch"] < 72 * 3600)
        st = api.kernels_status(f"{OWNER}/{a.slug}")
        check("kernel latest run COMPLETE", "COMPLETE" in str(st.status), str(st.status))
        check("version given", a.version is not None)
    receipt = {"stage": a.stage, "all_ok": all(c["ok"] for c in CHECKS), "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "created_epoch": time.time(),
               "slug": f"{OWNER}/{a.slug}", "version": a.version, "source": rec["source"], "source_notebook_sha256": rec["source_notebook_sha256"], "checks": CHECKS}
    (OUT / f"presubmit_{a.stage}_{a.slug}.json").write_text(json.dumps(receipt, indent=1, default=str) + "\n")
    if a.stage == "submit":
        (OUT / "presubmit_submit.json").write_text(json.dumps(receipt, indent=1, default=str) + "\n")
    print(json.dumps({"stage": a.stage, "all_ok": receipt["all_ok"], "failed": [c["check"] for c in CHECKS if not c["ok"]]}, indent=1))
    sys.exit(0 if receipt["all_ok"] else 1)


if __name__ == "__main__":
    main()
