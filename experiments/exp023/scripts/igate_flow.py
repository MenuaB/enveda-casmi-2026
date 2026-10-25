"""EXP023 Part D: submit I-GATE once (a) its mini rehearsal receipt is ok, (b) its fast-path proof passes, (c) its kernel commit is COMPLETE with a verified receipt, and (d) the next UTC day has opened (today's 5 submissions are used)."""
import datetime, json, subprocess, sys, time
from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi

REPO = Path(__file__).resolve().parents[3]
D23 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023")
PY = sys.executable
api = KaggleApi(); api.authenticate()
OPEN_AT = datetime.datetime(2026, 10, 26, 0, 1, tzinfo=datetime.timezone.utc)


def log(*a):
    print(time.strftime("%H:%M:%S UTC", time.gmtime()), *a, flush=True)


def run(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, timeout=1800, **k)


while True:
    reh = D23 / "runs/r3_reh_igate/exp023_probe_receipt.json"
    reh_ok = reh.exists() and json.loads(reh.read_text()).get("status") == "ok" and json.loads(reh.read_text()).get("mode") == "igate"
    proof = run("bash", str(REPO / "experiments/exp023/scripts/run_proofs.sh"), "validate", str(D23 / "package/probes_r3"), "IGATE")
    proof_ok = "IGATE all_ok True" in proof.stdout
    st = json.loads(str(api.kernels_status("menoobedrosian/exp023-igate-i-gate"))).get("status")
    log("rehearsal", reh_ok, "| proof", proof_ok, "| kernel", st)
    if reh_ok and proof_ok and st == "COMPLETE":
        break
    if st in ("ERROR", "CANCEL_ACKNOWLEDGED"):
        log("kernel commit failed: re-push"); run(PY, str(REPO / "experiments/exp023/scripts/kaggle_ops.py"), "push", str(D23 / "package/probes_r3/kaggle/igate"), "--label", "r3-igate-retry")
    time.sleep(120)
run("rm", "-rf", str(D23 / "kaggle_outputs/igate_v1"))
r = run(PY, str(REPO / "experiments/exp023/scripts/receipt_only.py"), "menoobedrosian/exp023-igate-i-gate", "IGATE", "igate_v1")
line = [l for l in r.stdout.splitlines() if l.startswith("{")]
if not (line and json.loads(line[-1]).get("ok")):
    log("RECEIPT FAILED", r.stdout[-400:]); sys.exit(1)
log("receipt ok; waiting for the UTC day to open at", OPEN_AT)
while datetime.datetime.now(datetime.timezone.utc) < OPEN_AT:
    time.sleep(30)
msg = "EXP023 I-GATE: R's lists; I-TAIL (V2 candidates in slots 16-25) everywhere; on ~7 detector-selected molecules (q .92, where R earns ~0 per DISP2) V2's best candidate in slot 1 when forward fit data exist, next three in slots 3-5"
r = run(PY, str(REPO / "experiments/exp023/scripts/kaggle_ops.py"), "submit", "menoobedrosian/exp023-igate-i-gate", "1", "--message", msg, "--label", "probe-IGATE")
log("submitted" if '"event": "submitted"' in r.stdout else "SUBMIT FAILED " + r.stdout[-400:])
