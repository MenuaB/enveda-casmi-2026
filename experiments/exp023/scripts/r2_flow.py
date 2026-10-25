"""EXP023 round 2: finish the committed-kernel -> receipt check -> submission chain for the remaining kernels without manual steps.
State per kernel: pushed -> COMPLETE -> receipt ok -> submitted. ITAIL is pushed when a GPU session is free. Logs to stdout."""
import json, subprocess, sys, time
from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi

REPO = Path(__file__).resolve().parents[3]
D23 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023")
PY = sys.executable
K = {  # name: (slug, probe, label, message)
    "editg2": ("exp023-editg2-edit-group-decoration", "EDITG2", "editg2_v1", "EXP023 EDITG2 V2 top-25 keeping only decoration-edit candidates (glycosyl, acyl, prenyl, sulfate, dehydration, lactone), other slots dummies under 157 Da: attributes V2's credit to edit type"),
    "v2b": ("exp023-v2b-rev-np-v11", "V2B", "v2b_v1", "EXP023 V2B REV-NP with edit set v1.1 (demethylation, deglycosylation, epoxidation, glucuronidation, caffeoyl/feruloyl): novel generated candidates only, never R's lists"),
    "itail": ("exp023-itail-i-tail", "ITAIL", "itail_v1", "EXP023 I-TAIL: R's slots 1-15 unchanged, V2's novel candidates in slots 16-25"),
}
api = KaggleApi(); api.authenticate()
state = {"editg2": "pushed", "v2b": "pushed", "itail": "todo"}


def status(slug):
    return json.loads(str(api.kernels_status("menoobedrosian/" + slug))).get("status")


def run(*a):
    return subprocess.run([PY, *a], capture_output=True, text=True, timeout=1500)


def log(*a):
    print(time.strftime("%H:%M:%S UTC", time.gmtime()), *a, flush=True)


while any(v != "submitted" for v in state.values()):
    running = sum(1 for k, v in state.items() if v == "pushed" and status(K[k][0]) in ("RUNNING", "QUEUED"))
    if state["itail"] == "todo" and running < 2:
        r = run(str(REPO / "experiments/exp023/scripts/kaggle_ops.py"), "push", str(D23 / "package/probes_r2/kaggle/itail"), "--label", "r2-itail-v1")
        log("push itail:", "ok" if '"error": null' in r.stdout else r.stdout[-300:])
        if '"error": null' in r.stdout:
            state["itail"] = "pushed"
    for k, v in list(state.items()):
        if v != "pushed":
            continue
        slug, probe, label, msg = K[k]
        st = status(slug)
        if st in ("ERROR", "CANCEL_ACKNOWLEDGED"):
            log(k, "commit", st, "-> re-push")
            r = run(str(REPO / "experiments/exp023/scripts/kaggle_ops.py"), "push", str(D23 / f"package/probes_r2/kaggle/{k}"), "--label", f"r2-{k}-retry")
            continue
        if st == "COMPLETE":
            out = D23 / "kaggle_outputs" / label
            run("-c", f"import shutil; shutil.rmtree({str(out)!r}, ignore_errors=True)")
            r = run(str(REPO / "experiments/exp023/scripts/receipt_only.py"), f"menoobedrosian/{slug}", probe, label)
            line = [l for l in r.stdout.splitlines() if l.startswith("{")]
            ok = bool(line) and json.loads(line[-1]).get("ok")
            log(k, "receipt ok" if ok else "RECEIPT FAILED " + r.stdout[-300:])
            if ok:
                r = run(str(REPO / "experiments/exp023/scripts/kaggle_ops.py"), "submit", f"menoobedrosian/{slug}", "1", "--message", msg, "--label", f"probe-{probe}")
                log(k, "submitted" if '"event": "submitted"' in r.stdout else "SUBMIT FAILED " + r.stdout[-300:])
                state[k] = "submitted" if '"event": "submitted"' in r.stdout else "failed"
    time.sleep(30)
log("round-2 flow done", state)
