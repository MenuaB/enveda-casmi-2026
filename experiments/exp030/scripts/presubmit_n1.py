"""EXP030: gate before an N arm (N1, N1b) is pushed and before it is submitted (adapted from EXP029 presubmit_f0.py; its pure helpers are imported unchanged).

    presubmit_n1.py push   --pkg n1                                      before `kaggle_ops.py push`
    presubmit_n1.py submit --pkg n1 --slug S --version V --commit-out DIR before `kaggle_ops.py submit` (needs the push receipt; kernel COMPLETE)

What differs from F0's gate (PLAN 2.1): N1 = F0 + the N-1c cell + D10, so the full-path rehearsal of F0 (the EXP029 T4 kernel, receipt ok, 2.68 h) covers every cell but the
two new ones, and the new cell is a CPU post-processing step proven on (a) the 48-molecule CPU replay of THIS notebook (network receipt 'ran', overlay promotions > 0) and
(b) F0's real 400-molecule T4 outputs (preflight_n1c_t4.json: verbatim cell, <= 600 s, refactor parity). Structural checks: the notebook equals F0's packaged notebook
except the two inserted cells, the header, the guard's names and the receipt's network field; the inserted cell is the pinned text with the D10 anchors (and LAM .35 for N1b).
Writes manifests/presubmit_<stage>_<pkg>.json and manifests/presubmit_submit.json for `kaggle_ops.py submit --receipt`. Run with the Kaggle-API python from the repo root.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp029/scripts"))
import presubmit_f0 as PF  # noqa: E402  (pure helpers: undefined_names, pinned_rows, remote_files, sha)

D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029")
D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
LEDGER = D30 / "ledger.jsonl"
OUT = REPO / "experiments/exp030/manifests"
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
MAX_SUBMISSIONS_EXP030 = 6
MAX_PER_DAY = 5
MAX_GPU_SESSIONS = 2
NEW_MOUNTS = {s: D29 / "snapshots" / s for s in ("exp029-extlib", "exp029-massbank", "exp029-scorer-v80")}
CODE_PATHS = ["experiments/exp030/scripts/build_n1.py", "experiments/exp030/scripts/n1c_audited.py", "experiments/exp029/scripts/build_f0.py",
              "experiments/exp025/scripts/build_a0.py", "experiments/exp014/fastpath.py"]
F0_T4_OUT = D29 / "kaggle_out/f0_t4"
F0_T4_PKG = D29 / "package/f0_t4/package_record.json"
CHECKS: list[dict] = []


def check(name: str, ok: bool, detail=None) -> bool:
    CHECKS.append({"check": name, "ok": bool(ok), "detail": detail})
    print(("ok   " if ok else "FAIL ") + name, "" if ok else json.dumps(detail, default=str)[:700], flush=True)
    return bool(ok)


def git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True).stdout.strip()


def submitted_exp030() -> int:
    rows = [json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip()] if LEDGER.exists() else []
    return sum(1 for r in rows if r.get("event") == "submitted")


def structure_checks(rec: dict, nb: Path) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import build_n1 as BN
    cells = json.loads(nb.read_text())["cells"]
    i0, i1 = rec["n1c"]["inserted_at"]
    src = lambda c: "".join(c["source"])
    want = BN.A.wrap_cell(BN.n1c_cell(rec["n1c"]["LAM"]))
    check("inserted cell = the pinned N-1c text + the D10 anchors (+ LAM .35 for N1b), wrapped under the fast-path switch, no exec fallback",
          src(cells[i0]) == want and "exp025_cell" not in src(cells[i0]), {"index": i0})
    check("D10 receipt cell follows it", src(cells[i1]) == BN.A.wrap_cell(BN.D10_CELL), {"index": i1})
    check("position: right after the v8 rank-1 rule cell and right before the extlib overlay cell",
          "_RR8_MODEL_Z = " in src(cells[i0 - 1]) and src(cells[i1 + 1]).startswith("if not EXP017_FAST_COMMIT:\n    EXP029_OVERLAY_COUNTS = {}"))
    f0 = json.loads(Path(rec["f0_notebook"]).read_text())["cells"]
    rest = [c for i, c in enumerate(cells) if i not in (i0, i1)]
    differing = [i for i, (a, b) in enumerate(zip(rest, f0)) if a != b]
    check("every other cell = F0's packaged notebook (EXP029, sha 24998e46) except the header (0), the guard's names (17) and the final receipt (36)",
          PF.sha(Path(rec["f0_notebook"])) == rec["f0_notebook_sha256"] and len(rest) == len(f0) and differing == [0, 17, 36], {"differing": differing})
    lam_lines = [l for l in src(cells[i0]).splitlines() if "def _n1c(" in l]
    check(f"LAM in the cell = {rec['n1c']['LAM']}", len(lam_lines) == 1 and f"LAM={rec['n1c']['LAM']:.2f}" in lam_lines[0], lam_lines)


def replay_check(rec: dict, replay: Path) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import replay_n1_post as RP
    sm = json.loads((replay / "replay_summary.json").read_text()) if (replay / "replay_summary.json").is_file() else {}
    rcpt = json.loads((replay / "exp017_receipt.json").read_text()) if (replay / "exp017_receipt.json").is_file() else {}
    inp = D30 / "inputs" / f"{rec['arm'].lower()}_mini"
    same = (replay / "replay_script.py").is_file() and RP.build_script(Path(rec["notebook"]), inp, replay.resolve())[0] == (replay / "replay_script.py").read_text()
    net = rcpt.get("network") or {}
    ov = (sm.get("overlay") or {}).get("audit") or {}
    check("48-molecule CPU replay of THIS notebook (script regenerated byte-identical): rc 0, receipt ok, network stage ran at the arm's LAM, overlay promotions > 0",
          same and sm.get("rc") == 0 and sm.get("receipt_status") == "ok" and net.get("status") == "ran" and abs(float(net.get("LAM", -1)) - rec["n1c"]["LAM"]) < 1e-12 and ov.get("promoted", 0) > 0,
          {"replay": str(replay), "same_script": same, "rc": sm.get("rc"), "receipt": sm.get("receipt_status"), "network": net, "overlay": ov})


def t4_checks(rec: dict) -> None:
    pf = json.loads((OUT / "preflight_n1c_t4.json").read_text()) if (OUT / "preflight_n1c_t4.json").is_file() else {}
    lam = f"LAM{rec['n1c']['LAM']:.2f}"
    par = (pf.get("parity") or {}).get(lam) or {}
    check("preflight (b): the verbatim cell on F0's 400-molecule T4 outputs at this LAM ran <= 600 s; refactor parity; audited copy = pinned cell",
          pf.get("ok") is True and par.get("identical") is True and par.get("cell_seconds", 1e9) <= 600 and (pf.get("audited_copy") or {}).get("ok") is True,
          {lam: par, "molecules": (pf.get("parity") or {}).get("molecules")})
    r = json.loads((F0_T4_OUT / "exp017_receipt.json").read_text())
    t4 = json.loads(F0_T4_PKG.read_text())
    nb_f0 = json.loads(Path(rec["f0_notebook"]).read_text())["cells"]
    nb_t4 = json.loads(Path(t4["notebook"]).read_text())["cells"]
    same = len(nb_t4) == len(nb_f0) + 1 and nb_t4[0] == nb_f0[0] and nb_t4[2:] == nb_f0[1:]
    el = (r.get("runtime") or {}).get("elapsed_s") or 1e9
    nbr = r.get("neural_bundles") or {}
    check("F0's full-path T4 rehearsal (EXP029 DECISIONS 8; F0 + the rerun variable): receipt ok, full path, v80 z-average, 400 molecules, < 8 h; covers every cell of this notebook but the two new ones",
          same and r.get("status") == "ok" and r.get("path") == "full" and str(nbr.get("mode", "")).startswith("0.5*z") and (r.get("input") or {}).get("molecules") == 400 and el < 8 * 3600,
          {"t4_is_f0_plus_one_cell": same, "status": r.get("status"), "elapsed_s": el})
    check("projected hidden runtime: F0's measured 5.10 h + the network cell (<= 600 s at 400 molecules) < 8 h target", 5.10 * 3600 + par.get("cell_seconds", 1e9) < 8 * 3600,
          {"f0_hidden_h": 5.10, "cell_s": par.get("cell_seconds")})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["push", "submit"])
    ap.add_argument("--pkg", required=True)
    ap.add_argument("--slug", default=None)
    ap.add_argument("--version", type=int)
    ap.add_argument("--commit-out", type=Path, default=None)
    a = ap.parse_args()
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    pkg = D30 / "package" / a.pkg
    rec = json.loads((pkg / "package_record.json").read_text())
    nb = Path(rec["notebook"])
    slug = a.slug or rec["kernel"]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    arm = rec["arm"]

    check("notebook file = package record", PF.sha(nb) == rec["notebook_sha256"], {"file": PF.sha(nb), "record": rec["notebook_sha256"]})
    fx = Path(rec["fixture_dir"]) / f"fixture_{arm}.csv"
    check("fixture file = package record", PF.sha(fx) == rec["fixture_file_sha256"])
    check("fixture manifest = package record", PF.sha(Path(rec["fixture_dir"]) / "FIXTURE_MANIFEST.json") == rec["fixture_manifest_sha256"])
    anc = subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", rec["code_commit"], "HEAD"]).returncode == 0
    dirty = git("status", "--porcelain", "--", *CODE_PATHS)
    moved = git("diff", "--stat", rec["code_commit"], "HEAD", "--", *CODE_PATHS)
    check("build code committed and unchanged since the build commit", anc and not dirty and not moved, {"ancestor": anc, "dirty": dirty[:300], "changed_since_build": moved[:300]})
    km = json.loads((pkg / "kaggle/kernel-metadata.json").read_text())
    check("kernel metadata: private, no internet, GPU T4, competition source, id and datasets = record, F0's docker image", km["is_private"] is True and km["enable_internet"] is False
          and km["enable_gpu"] is True and km["competition_sources"] == [COMPETITION] and km["id"] == rec["kernel"] and km["dataset_sources"] == rec["dataset_sources"]
          and km.get("machine_shape") == "NvidiaTeslaT4" and km.get("docker_image") == rec["docker_image"])
    check("no undefined name in the packaging cells (static, whole notebook)", not PF.undefined_names(nb), PF.undefined_names(nb))
    rows = PF.pinned_rows(nb)
    check("every pinned row has a sha256", all(re.fullmatch(r"[0-9a-f]{64}", str(r[3])) for r in rows))
    check("pinned asset count = package record (= F0's 633)", len(rows) == rec["expected_assets"] == 633 and sum(r[2] for r in rows) == rec["expected_asset_bytes"])
    mism = []
    for mount, root in NEW_MOUNTS.items():
        for _, rel, nbytes, h in [r for r in rows if r[0] == mount]:
            p = root / rel
            if not p.is_file() or p.stat().st_size != nbytes or PF.sha(p) != h:
                mism.append((mount, rel))
    check("pinned rows of the three EXP029 snapshots = real local files (size and sha256)", not mism, mism[:5])
    pinned_by_mount: dict = {}
    for m, rel, nbytes, _ in rows:
        pinned_by_mount.setdefault(m, {})[rel] = nbytes
    remote_bad = {}
    for ds in rec["dataset_sources"]:
        mount = ds.split("/")[1]
        try:
            rf = PF.remote_files(api, ds)
        except Exception as e:
            remote_bad[mount] = repr(e)[:200]
            continue
        rf.pop("dataset-metadata.json", None)
        want = dict(pinned_by_mount.get(mount, {}))
        if mount == rec["fixture_dataset"].split("/")[1]:
            want = {p.name: p.stat().st_size for p in Path(rec["fixture_dir"]).iterdir() if p.is_file() and p.name != "dataset-metadata.json"}
        diff = {k: (want.get(k), rf.get(k)) for k in set(want) | set(rf) if want.get(k) != rf.get(k)}
        if diff:
            remote_bad[mount] = dict(list(diff.items())[:4], n=len(diff))
    check(f"Kaggle file names and sizes = pinned rows, all {len(rec['dataset_sources'])} mounted datasets exist", not remote_bad, remote_bad)
    structure_checks(rec, nb)
    replay_check(rec, D30 / "runs" / f"replay48_{a.pkg}")
    t4_checks(rec)

    if a.stage == "push":
        proof = json.loads((OUT / f"fastpath_proof_{a.pkg}.json").read_text()) if (OUT / f"fastpath_proof_{a.pkg}.json").is_file() else {"all_ok": False, "notebook_sha256": None}
        check("fast-path proof (4 scenarios) passed for this notebook", proof["all_ok"] and proof["notebook_sha256"] == rec["notebook_sha256"],
              {k: v.get("ok") for k, v in proof.get("scenarios", {}).items()})
        raw = json.loads(str(api.quota_view()))
        gq = raw.get("gpuQuota", {})
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from kaggle_ops import seconds as secs
        used, allowed = secs(gq.get("timeUsed", 0)), secs(gq.get("totalTimeAllowed", 0))
        check("GPU quota: used + 1 h < weekly allowance", allowed > 0 and used + 3600 < allowed, {"used_s": used, "allowed_s": allowed, "refresh": raw.get("quotaRefreshTime")})
    sub_today = [s for s in api.competition_submissions(COMPETITION, page_size=100) if str(getattr(s, "date", ""))[:10] == today]
    check(f"submissions today ({len(sub_today)}) < {MAX_PER_DAY}", len(sub_today) < MAX_PER_DAY)
    n30 = submitted_exp030()
    check(f"EXP030 submissions so far ({n30}) < {MAX_SUBMISSIONS_EXP030}", n30 < MAX_SUBMISSIONS_EXP030)
    busy = {}
    for k in api.kernels_list(mine=True, sort_by="dateRun", page_size=20) or []:
        try:
            s = str(api.kernels_status(k.ref).status)
        except Exception:
            continue
        if any(x in s for x in ("RUNNING", "QUEUED")):
            busy[k.ref] = s
    if a.stage == "push":
        check(f"Kaggle GPU sessions running or queued ({len(busy)}) < {MAX_GPU_SESSIONS} and none for this slug", len(busy) < MAX_GPU_SESSIONS and slug not in busy, busy)
    else:
        push = json.loads((OUT / f"presubmit_push_{a.pkg}.json").read_text())
        check("push receipt passed for this notebook (< 72 h old)", push["all_ok"] and push["notebook_sha256"] == rec["notebook_sha256"] and time.time() - push["created_epoch"] < 72 * 3600)
        check("slug and version given", a.slug == rec["kernel"] and a.version is not None, {"slug": a.slug, "version": a.version})
        st = api.kernels_status(slug)
        check("kernel latest run COMPLETE", "COMPLETE" in str(st.status), str(st.status))
        cr = json.loads((a.commit_out / "exp017_receipt.json").read_text()) if a.commit_out and (a.commit_out / "exp017_receipt.json").is_file() else {}
        out_csv = a.commit_out / "submission.csv" if a.commit_out else None
        check("commit-run receipt: fast path, status ok, forward smoke ok, all assets verified, submission.csv = the fixture", cr.get("path") == "fast_commit" and cr.get("status") == "ok"
              and (cr.get("forward_smoke") or {}).get("status") == "ok" and (cr.get("assets") or {}).get("files") == rec["expected_assets"]
              and out_csv is not None and out_csv.is_file() and PF.sha(out_csv) == rec["fixture_file_sha256"],
              {k: cr.get(k) for k in ("path", "status", "assets")} | {"smoke": (cr.get("forward_smoke") or {}).get("status"), "csv": str(out_csv)})
    receipt = {"stage": a.stage, "all_ok": all(c["ok"] for c in CHECKS), "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "created_epoch": time.time(),
               "package": a.pkg, "notebook_sha256": rec["notebook_sha256"], "code_commit": rec["code_commit"], "head": git("rev-parse", "--short", "HEAD"), "slug": slug,
               "version": a.version, "checks": CHECKS}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"presubmit_{a.stage}_{a.pkg}.json").write_text(json.dumps(receipt, indent=1, default=str) + "\n")
    if a.stage == "submit":
        (OUT / "presubmit_submit.json").write_text(json.dumps(receipt, indent=1, default=str) + "\n")
    print(json.dumps({"stage": a.stage, "all_ok": receipt["all_ok"], "failed": [c["check"] for c in CHECKS if not c["ok"]]}, indent=1))
    sys.exit(0 if receipt["all_ok"] else 1)


if __name__ == "__main__":
    main()
