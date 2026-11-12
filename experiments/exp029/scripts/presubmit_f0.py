"""EXP029: gate before an F-arm kernel is pushed and before it is submitted (adapted from EXP028's presubmit_gen.py, DECISIONS 36 there).

    presubmit_f0.py push   --pkg f0 [--local-run RUN] [--proof manifests/fastpath_proof_f0.json]     before `kaggle_ops.py push`
    presubmit_f0.py submit --pkg f0 --slug S --version V [--commit-out DIR]                            before `kaggle_ops.py submit` (needs the push receipt; kernel COMPLETE)

Writes manifests/presubmit_<stage>_<pkg>.json (all_ok and every check) and manifests/presubmit_submit.json for the guarded `kaggle_ops.py submit --receipt`.
Run with the Kaggle-API python, from the repo root. Reads no label and no hidden spectrum.
"""
from __future__ import annotations

import argparse
import ast
import builtins
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029")
LEDGER = D29 / "ledger.jsonl"
OUT = REPO / "experiments/exp029/manifests"
OWNER = "menoobedrosian"
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
MAX_SUBMISSIONS_EXP029 = 5
MAX_PER_DAY = 5
MAX_GPU_SESSIONS = 2
NEW_MOUNTS = {s: D29 / "snapshots" / s for s in ("exp029-extlib", "exp029-massbank", "exp029-scorer-v80")}
# The files that produce the notebook (DECISIONS 8: the whole scripts/ directory also held audit scripts edited after the build, a false fail).
CODE_PATHS = ["experiments/exp029/scripts/build_f0.py", "experiments/exp025/scripts/build_a0.py", "experiments/exp014/fastpath.py"]
# DECISIONS 8: the source's own overlay audit on the visible input (its commit run, pulled 2026-11-12) and the 48-molecule replay of this notebook.
SOURCE_OVERLAY_AUDIT = D29 / "sources/alexchilton__casmi26-lb-0-487-peaks-to-structures-scorer/kernel_output/apex_extlib_audit.json"
REPLAY_INPUT = D29 / "inputs/f0_mini"
sys.path.insert(0, str(Path(__file__).resolve().parent))
CHECKS: list[dict] = []


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""):
            h.update(b)
    return h.hexdigest()


def check(name: str, ok: bool, detail=None) -> bool:
    CHECKS.append({"check": name, "ok": bool(ok), "detail": detail})
    print(("ok   " if ok else "FAIL ") + name, "" if ok else json.dumps(detail, default=str)[:700], flush=True)
    return bool(ok)


def git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True).stdout.strip()


def ledger_events(kind: str) -> list[dict]:
    rows = [json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip()] if LEDGER.exists() else []
    return [r for r in rows if r.get("event") == kind]


def pinned_rows(nb_path: Path) -> list[tuple]:
    for cell in json.loads(nb_path.read_text())["cells"]:
        src = "".join(cell["source"])
        m = re.search(r"^_EXP025_ASSETS = (\[.*?\])\s*$", src, re.S | re.M)
        if m:
            return ast.literal_eval(m.group(1))
    raise SystemExit("no _EXP025_ASSETS list in the notebook")


def undefined_names(nb_path: Path) -> dict:
    """names read by the EXP029 / EXP025 packaging cells that no cell of the notebook binds (a NameError only the full path would reach)"""
    srcs = ["".join(c["source"]) for c in json.loads(nb_path.read_text())["cells"] if c["cell_type"] == "code"]
    srcs = ["\n".join(l for l in x.splitlines() if not l.lstrip().startswith(("!", "%"))) for x in srcs]
    bound = set(dir(builtins)) | {"display", "get_ipython"}
    for x in srcs:
        for n in ast.walk(ast.parse(x)):
            if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
                bound.add(n.id)
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                bound.add(n.name)
            elif isinstance(n, ast.arg):
                bound.add(n.arg)
            elif isinstance(n, ast.ExceptHandler) and n.name:
                bound.add(n.name)
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                bound.update((al.asname or al.name).split(".")[0] for al in n.names)
            elif isinstance(n, (ast.Global, ast.Nonlocal)):
                bound.update(n.names)
    bad = {}
    for i, x in enumerate(srcs):
        if "EXP029" not in x and "EXP025" not in x:
            continue
        miss = sorted({n.id for n in ast.walk(ast.parse(x)) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in bound})
        if miss:
            bad[f"code cell {i}"] = miss
    return bad


def remote_files(api, slug: str) -> dict:
    out, token = {}, None
    while True:
        r = api.dataset_list_files(slug, page_token=token, page_size=200) if token else api.dataset_list_files(slug, page_size=200)
        out.update({f.name: f.total_bytes for f in r.files})
        token = getattr(r, "next_page_token", None) or None
        if not token:
            return out


def full_rehearsal(rec: dict, local_run: Path, t4_out: Path | None, replay: Path) -> None:
    """DECISIONS 6: the full-path rehearsal of THIS notebook is either the local H100 run on the 48-slice (run_state.json + PSS sampler) or the Kaggle T4 rehearsal kernel
    exp029-f0-t4 (F0 + one first cell setting the rerun variable) on the visible 400 molecules (its downloaded exp017_receipt.json). Checked at the submit gate."""
    detail: dict = {}
    r, kind = {}, None
    st = json.loads((local_run / "run_state.json").read_text()) if (local_run / "run_state.json").is_file() else {}
    if st.get("status") == "complete" and st.get("notebook_sha256") == rec["notebook_sha256"]:
        r, kind = st.get("receipt") or {}, "local_h100"
    elif t4_out and (t4_out / "exp017_receipt.json").is_file():
        r, kind = json.loads((t4_out / "exp017_receipt.json").read_text()), "kaggle_t4"
        t4rec = json.loads((D29 / "package/f0_t4/package_record.json").read_text())
        nb_f0 = json.loads(Path(rec["notebook"]).read_text())["cells"]
        nb_t4 = json.loads(Path(t4rec["notebook"]).read_text())["cells"]
        same = len(nb_t4) == len(nb_f0) + 1 and nb_t4[0] == nb_f0[0] and nb_t4[2:] == nb_f0[1:] and "KAGGLE_IS_COMPETITION_RERUN" in "".join(nb_t4[1]["source"])
        detail["t4_notebook_is_f0_plus_one_cell"] = same
        if not same:
            kind = None
    ov = (r.get("overlay") or {})
    nbr = r.get("neural_bundles") or {}
    detail.update(kind=kind, receipt=r.get("status"), path=r.get("path"), overlay_audit=ov.get("audit"), overlay_counts={k: v for k, v in (ov.get("counts") or {}).items() if "file" not in k and "meta" not in k},
                  neural_mode=nbr.get("mode"), ours_sha=nbr.get("ours_final_model_sha256"), elapsed_s=(r.get("runtime") or {}).get("elapsed_s"), molecules=(r.get("input") or {}).get("molecules"))
    ok = (kind is not None and r.get("status") == "ok" and r.get("path") == "full"
          and nbr.get("ours_final_model_sha256") == rec["v80_sha256"] and str(nbr.get("mode", "")).startswith("0.5*z"))
    if kind == "local_h100":
        ok = ok and (ov.get("audit") or {}).get("promoted", 0) > 0
    check("full-path rehearsal of THIS notebook: receipt ok, v80 z-average in use" + (", overlay promotions > 0" if kind == "local_h100" else ""), ok, detail)
    if kind == "kaggle_t4":
        # DECISIONS 8: the visible 400 molecules have no library match at all (the source's own unprotected run: 0 hits), so "promotions > 0" cannot be read on the T4.
        # It is read instead on the 48-molecule CPU replay of THIS notebook (bench slice, real libraries), and the T4 overlay must equal the source's reading on the same input.
        exp = rec.get("overlay_expected") or {"source_a": 200724, "total": 324884}
        cnt = ov.get("counts") or {}
        check("T4 overlay loaded the pinned libraries at the expected counts, no per-molecule error",
              cnt.get("source_a") == exp["source_a"] and cnt.get("total") == exp["total"] and "exp029-extlib" in str(cnt.get("source_a_meta")) and "exp029-massbank" in str(cnt.get("source_b_file"))
              and not cnt.get("molecule_errors") and (ov.get("audit") or {}).get("molecules") == 400, cnt)
        src = json.loads(SOURCE_OVERLAY_AUDIT.read_text()) if SOURCE_OVERLAY_AUDIT.is_file() else {}
        mine = ov.get("audit") or {}
        check("T4 overlay reading = the source's own reading on the same visible input (hits, promotions, molecules)",
              bool(src) and all(src.get(k) == mine.get(k) for k in ("molecules", "hits", "promoted")), {"source": src, "ours": mine})
        sm = json.loads((replay / "replay_summary.json").read_text()) if (replay / "replay_summary.json").is_file() else {}
        import replay_f0_post as RP
        same_nb = (replay / "replay_script.py").is_file() and RP.build_script(Path(rec["notebook"]), REPLAY_INPUT, replay.resolve())[0] == (replay / "replay_script.py").read_text()
        rov = sm.get("overlay") or {}
        check("48-molecule CPU replay of THIS notebook (script regenerated byte-identical): rc 0, receipt ok, overlay promotions > 0",
              same_nb and sm.get("rc") == 0 and sm.get("receipt_status") == "ok" and (rov.get("audit") or {}).get("promoted", 0) > 0,
              {"replay": str(replay), "script_from_this_notebook": same_nb, "rc": sm.get("rc"), "receipt": sm.get("receipt_status"), "overlay_audit": rov.get("audit")})
    if kind == "local_h100":
        rss = Path(str(local_run) + "_rss.csv")
        peak = None
        if rss.is_file():
            import pandas as pd
            tt = pd.read_csv(rss)
            if len(tt) and {"pss_anon_gb", "pss_file_gb"} <= set(tt.columns):
                peak = float((tt.pss_anon_gb + tt.pss_file_gb).max())
        check("peak memory of the local run (anon + file PSS, process tree) under 29 GB", peak is not None and peak < 29, {"peak_gb": peak})
    elif kind == "kaggle_t4":
        el = detail.get("elapsed_s") or 1e9
        check("T4 rehearsal completed on Kaggle's ~29 GB T4 and within the 8 h target on the visible 400 molecules", el < 8 * 3600, {"elapsed_s": el, "hours": round(el / 3600, 2)})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["push", "submit"])
    ap.add_argument("--pkg", default="f0")
    ap.add_argument("--local-run", type=Path, default=D29 / "runs/f0_mini")
    ap.add_argument("--proof", type=Path, default=None)
    ap.add_argument("--slug", default=None)
    ap.add_argument("--version", type=int)
    ap.add_argument("--commit-out", type=Path, default=None, help="downloaded output of the kernel's commit run (exp017_receipt.json)")
    ap.add_argument("--t4-out", type=Path, default=None, help="downloaded output of the T4 rehearsal kernel exp029-f0-t4 (DECISIONS 6)")
    ap.add_argument("--replay", type=Path, default=D29 / "runs/replay48_cpu_c", help="48-molecule CPU replay of this notebook (DECISIONS 8)")
    a = ap.parse_args()
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    pkg = D29 / "package" / a.pkg
    rec = json.loads((pkg / "package_record.json").read_text())
    nb = Path(rec["notebook"])
    slug = a.slug or rec["kernel"]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    arm = rec["arm"]

    check("notebook file = package record", sha(nb) == rec["notebook_sha256"], {"file": sha(nb), "record": rec["notebook_sha256"]})
    fx = Path(rec["fixture_dir"]) / f"fixture_{arm}.csv"
    check("fixture file = package record", sha(fx) == rec["fixture_file_sha256"])
    check("fixture manifest = package record", sha(Path(rec["fixture_dir"]) / "FIXTURE_MANIFEST.json") == rec["fixture_manifest_sha256"])
    anc = subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", rec["code_commit"], "HEAD"]).returncode == 0
    dirty = git("status", "--porcelain", "--", *CODE_PATHS)
    moved = git("diff", "--stat", rec["code_commit"], "HEAD", "--", *CODE_PATHS)
    check("build code committed and unchanged since the build commit", anc and not dirty and not moved, {"ancestor": anc, "dirty": dirty[:300], "changed_since_build": moved[:300]})
    km = json.loads((pkg / "kaggle/kernel-metadata.json").read_text())
    check("kernel metadata: private, no internet, GPU T4, competition source, id and datasets = record", km["is_private"] is True and km["enable_internet"] is False and km["enable_gpu"] is True
          and km["competition_sources"] == [COMPETITION] and km["id"] == rec["kernel"] and km["dataset_sources"] == rec["dataset_sources"] and km.get("machine_shape") == "NvidiaTeslaT4")
    check("no undefined name in the packaging cells (static, whole notebook)", not undefined_names(nb), undefined_names(nb))
    rows = pinned_rows(nb)
    check("every pinned row has a sha256", all(re.fullmatch(r"[0-9a-f]{64}", str(r[3])) for r in rows), [r[:2] for r in rows if not re.fullmatch(r"[0-9a-f]{64}", str(r[3]))][:5])
    check("pinned asset count = package record", len(rows) == rec["expected_assets"] and sum(r[2] for r in rows) == rec["expected_asset_bytes"])
    mism = []
    for mount, root in NEW_MOUNTS.items():
        for _, rel, nbytes, h in [r for r in rows if r[0] == mount]:
            p = root / rel
            if not p.is_file() or p.stat().st_size != nbytes or sha(p) != h:
                mism.append((mount, rel))
    check("pinned rows of the three new snapshots = real local files (size and sha256)", not mism, mism[:5])
    pinned_by_mount: dict = {}
    for m, rel, nbytes, _ in rows:
        pinned_by_mount.setdefault(m, {})[rel] = nbytes
    remote_bad = {}
    for ds in rec["dataset_sources"]:
        mount = ds.split("/")[1]
        try:
            rf = remote_files(api, ds)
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
    check(f"Kaggle file names and sizes = pinned rows, all {len(rec['dataset_sources'])} mounted datasets", not remote_bad, remote_bad)

    if a.stage == "push":
        want_sha = rec["notebook_sha256"]
        if rec.get("rehearsal_t4"):           # DECISIONS 6: the rehearsal kernel is F0 + one first cell; F0's proof applies to every other cell
            f0 = json.loads((D29 / "package/f0/package_record.json").read_text())
            c0 = json.loads(Path(f0["notebook"]).read_text())["cells"]
            c1 = json.loads(nb.read_text())["cells"]
            check("T4 rehearsal notebook = F0 + one first cell (the rerun variable)", len(c1) == len(c0) + 1 and c1[0] == c0[0] and c1[2:] == c0[1:]
                  and "KAGGLE_IS_COMPETITION_RERUN" in "".join(c1[1]["source"]))
            want_sha = f0["notebook_sha256"]
        proof = json.loads((a.proof or OUT / "fastpath_proof_f0.json").read_text())
        check("fast-path proof (4 scenarios) passed for this notebook (F0's for the T4 rehearsal)", proof["all_ok"] and proof["notebook_sha256"] == want_sha,
              {k: v.get("ok") for k, v in proof.get("scenarios", {}).items()})
        raw = json.loads(str(api.quota_view())) if hasattr(api, "quota_view") else {}
        gq = raw.get("gpuQuota", {})
        def secs(v):
            t = str(v).strip().rstrip("s")
            t = t[:-2] if t.endswith(".0") and t.count(".") > 1 else t
            return float(t or 0)
        used, allowed = secs(gq.get("timeUsed", 0)), secs(gq.get("totalTimeAllowed", 0))
        check("GPU quota: used + 1 h < weekly allowance", allowed > 0 and used + 3600 < allowed, {"used_s": used, "allowed_s": allowed, "refresh": raw.get("quotaRefreshTime")})
    sub_today = [s for s in api.competition_submissions(COMPETITION, page_size=100) if str(getattr(s, "date", ""))[:10] == today]
    check(f"submissions today ({len(sub_today)}) < {MAX_PER_DAY}", len(sub_today) < MAX_PER_DAY)
    check(f"EXP029 submissions so far ({len(ledger_events('submitted'))}) < {MAX_SUBMISSIONS_EXP029}", len(ledger_events("submitted")) < MAX_SUBMISSIONS_EXP029)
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
        full_rehearsal(rec, a.local_run, a.t4_out, a.replay)
        cr = json.loads((a.commit_out / "exp017_receipt.json").read_text()) if a.commit_out and (a.commit_out / "exp017_receipt.json").is_file() else {}
        check("commit-run receipt: fast path, status ok, forward smoke ok, all assets verified", cr.get("path") == "fast_commit" and cr.get("status") == "ok"
              and (cr.get("forward_smoke") or {}).get("status") == "ok" and (cr.get("assets") or {}).get("files") == rec["expected_assets"],
              {k: cr.get(k) for k in ("path", "status", "assets")} | {"smoke": (cr.get("forward_smoke") or {}).get("status")})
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
