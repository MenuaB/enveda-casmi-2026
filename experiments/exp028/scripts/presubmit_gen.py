"""EXP028: gate before the P-GEN kernel is pushed and before it is submitted (the first full local run failed after a 12.5 h queue wait on a pinned "size-only" hash that no check had compared with the files).

    presubmit_gen.py push   [--pkg p_gen_v1] [--local-run RUN] [--t4-json FILE]   before `kaggle_ops.py push` of the P-GEN kernel
    presubmit_gen.py submit --slug S --version V [--pkg p_gen_v1]                  before `kaggle_ops.py submit` (needs the push receipt; the kernel version must be COMPLETE)

Writes manifests/presubmit_<stage>.json (all_ok, every check with its detail). `kaggle_ops.py submit` refuses without a passing submit receipt for the same slug and version.
Run with the kaggle-capable python (CASMI_Experiment_001/.uv-analogue/bin/python), from the repo root. Reads no label and no hidden spectrum.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D28 = D / "CASMI_Experiment_028"
LEDGER = D28 / "ledger.jsonl"
OUT = REPO / "experiments/exp028/manifests"
OWNER = "menoobedrosian"
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
MAX_SUBMISSIONS_EXP028 = 3          # PLAN: P-GEN, Arm G, one reserve / P-GATE copy
MAX_PER_DAY = 5                     # across EXP027 + EXP028
ADDED = {"exp020-universe-v1": D / "CASMI_Experiment_020/kaggle/exp020-universe-v1", "exp023-gen-assets": D / "CASMI_Experiment_023/kaggle/exp023-gen-assets",
         "exp028-gen-assets": D28 / "kaggle_assets/exp028-gen-assets-v3"}      # mounts whose pinned rows are compared with real files (A0's own mounts are compared by size with Kaggle)
CODE_PATHS = ["experiments/exp028/stage", "experiments/exp028/gen", "experiments/exp028/prep", "experiments/exp023/stage", "casmi_harness"]
CHECKS: list[dict] = []


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""):
            h.update(b)
    return h.hexdigest()


def check(name: str, ok: bool, detail=None) -> bool:
    CHECKS.append({"check": name, "ok": bool(ok), "detail": detail})
    print(("ok   " if ok else "FAIL ") + name, "" if ok else json.dumps(detail, default=str)[:600], flush=True)
    return bool(ok)


def git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True).stdout.strip()


def ledger_events(kind: str) -> list[dict]:
    rows = [json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip()] if LEDGER.exists() else []
    return [r for r in rows if r.get("event") == kind]


def pinned_rows(nb_path: Path) -> list[tuple]:
    nb = json.loads(nb_path.read_text())
    for cell in nb["cells"]:
        src = "".join(cell["source"])
        m = re.search(r"^_EXP025_ASSETS = (\[.*?\])\s*$", src, re.S | re.M)
        if m:
            return ast.literal_eval(m.group(1))
    raise SystemExit("no _EXP025_ASSETS list in the notebook")


def undefined_names(nb_path: Path) -> dict:
    """names read by the EXP028 cells (the generation cell and the receipt merge) that no cell of the notebook ever binds: a NameError that only the full path reaches"""
    import builtins
    nb = json.loads(nb_path.read_text())
    srcs = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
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
                bound.update((a.asname or a.name).split(".")[0] for a in n.names)
            elif isinstance(n, (ast.Global, ast.Nonlocal)):
                bound.update(n.names)
    bad = {}
    for i, x in enumerate(srcs):
        if "EXP028" not in x:
            continue
        miss = sorted({n.id for n in ast.walk(ast.parse(x)) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in bound})
        if miss:
            bad[f"cell {i}"] = miss
    return bad


def remote_files(api, slug: str) -> dict:
    out, token = {}, None
    while True:
        r = api.dataset_list_files(slug, page_token=token, page_size=200) if token else api.dataset_list_files(slug, page_size=200)
        out.update({f.name: f.total_bytes for f in r.files})
        token = getattr(r, "next_page_token", None) or None
        if not token:
            return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["push", "submit"])
    ap.add_argument("--pkg", default="p_gen_v2")
    ap.add_argument("--local-run", type=Path, default=D28 / "runs/gen48_v2b")
    ap.add_argument("--t4-json", type=Path, default=D28 / "kaggle_out/t4_ee/t4_timing.json")
    ap.add_argument("--slug", default=f"{OWNER}/exp028-p-gen")
    ap.add_argument("--version", type=int)
    a = ap.parse_args()
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    pkg = D28 / "package" / a.pkg
    rec = json.loads((pkg / "package_record.json").read_text())
    nb = Path(rec["notebook"])
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # --- the package is what was built, from committed code ---
    check("notebook file = package record", sha(nb) == rec["notebook_sha256"], {"file": sha(nb), "record": rec["notebook_sha256"]})
    fx = pkg / "fixture_gen/fixture_GEN.csv"
    check("fixture file = package record", sha(fx) == rec["fixture_file_sha256"])
    stage_sha = hashlib.sha256((REPO / "experiments/exp028/stage/gen028_stage.py").read_text().encode()).hexdigest()
    check("embedded stage = repo stage", rec["embedded_sha256"]["stage"] == stage_sha, {"record": rec["embedded_sha256"]["stage"], "repo": stage_sha})
    anc = subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", rec["code_commit"], "HEAD"]).returncode == 0
    dirty = git("status", "--porcelain", "--", *CODE_PATHS)
    moved = git("diff", "--stat", rec["code_commit"], "HEAD", "--", *CODE_PATHS)
    check("code since the build commit unchanged and committed", anc and not dirty and not moved, {"ancestor": anc, "dirty": dirty[:300], "changed_since_build": moved[:300]})
    km = json.loads((pkg / "kaggle/kernel-metadata.json").read_text())
    check("kernel metadata: private, no internet, GPU, competition source", km["is_private"] is True and km["enable_internet"] is False and km["enable_gpu"] is True
          and km["competition_sources"] == [COMPETITION] and km["id"] == rec["kernel"] and km["dataset_sources"] == rec["dataset_sources"])

    check("no undefined name in the EXP028 cells (static, whole notebook)", not undefined_names(nb), undefined_names(nb))
    # --- the notebook's pinned asset rows are the real files, and Kaggle holds the same names and sizes ---
    rows = pinned_rows(nb)
    bad_fmt = [r[:2] for r in rows if not re.fullmatch(r"[0-9a-f]{64}", str(r[3]))]
    check("every pinned row has a sha256 (no size-only)", not bad_fmt, bad_fmt[:5])
    fx_rows = {r[1]: r for r in rows if r[0] == "exp028-fixture-gen"}
    fxm = json.loads((pkg / "fixture_gen/FIXTURE_MANIFEST.json").read_text())
    check("fixture mount pinned (FIXTURE_MANIFEST sha)", sha(pkg / "fixture_gen/FIXTURE_MANIFEST.json") == rec["fixture_manifest_sha256"])
    mism = []
    for mount, root in ADDED.items():
        for _, rel, nbytes, h in [r for r in rows if r[0] == mount]:
            p = root / rel
            if not p.is_file() or p.stat().st_size != nbytes or sha(p) != h:
                mism.append((mount, rel))
    check("pinned rows of the added mounts = real local files (size and sha256)", not mism, mism[:5])
    pinned_by_mount: dict = {}
    for m, rel, nbytes, _ in rows:
        pinned_by_mount.setdefault(m, {})[rel] = nbytes
    remote_bad = {}
    for slug in rec["dataset_sources"]:
        mount = slug.split("/")[1]
        try:
            rf = remote_files(api, slug)
        except Exception as e:
            remote_bad[mount] = repr(e)[:200]
            continue
        rf.pop("dataset-metadata.json", None)
        want = {k: v for k, v in pinned_by_mount.get(mount, {}).items()}
        if mount == "exp028-fixture-gen":      # pinned through FIXTURE_MANIFEST.json (checked above), not through the asset rows
            want = {p.name: p.stat().st_size for p in (pkg / "fixture_gen").iterdir() if p.is_file() and p.name != "dataset-metadata.json"}
        diff = {k: (want.get(k), rf.get(k)) for k in set(want) | set(rf) if want.get(k) != rf.get(k)}
        if diff:
            remote_bad[mount] = dict(list(diff.items())[:4], n=len(diff))
    check("Kaggle file names and sizes = pinned rows, all 10 datasets", not remote_bad, remote_bad)

    if a.stage == "push":
        proof = json.loads((REPO / "experiments/exp028/manifests/fastpath_proof_gen.json").read_text())
        check("fast-path proof (4 scenarios) passed for this notebook", proof["all_ok"] and proof["notebook_sha256"] == rec["notebook_sha256"])
        rd = a.local_run
        subm = rd / "submission.csv"
        ok_run = False
        detail = {"run": str(rd)}
        if subm.is_file():
            import pandas as pd
            s = pd.read_csv(subm, dtype=str, keep_default_na=False)
            n_c = int((s.smiles.str.split(";").str.len() > 25).sum())
            detail.update(rows=len(s), over25=n_c, cols=list(s.columns))
            rep = sorted(rd.rglob("gen_receipt.json"))
            gr = json.loads(rep[0].read_text()) if rep else {}
            detail.update(fatal=gr.get("fatal"), reached=gr.get("reached"), failed_open=gr.get("failed_open"), molecules=gr.get("molecules"))
            ok_run = len(s) > 0 and n_c == 0 and bool(rep) and gr.get("fatal") is None and (gr.get("reached") or 0) > 0 and not gr.get("failed_open")
        check("full local run (48-slice, whole notebook) finished: valid rows, stage ran, nothing failed open", ok_run, detail)
        rss = Path(str(rd) + "_rss.csv")
        peak = None
        if rss.is_file():
            import pandas as pd
            r = pd.read_csv(rss)
            if len(r) and {"pss_anon_gb", "pss_file_gb"} <= set(r.columns):
                peak = float((r.pss_anon_gb + r.pss_file_gb).max())
        check("peak memory of the local run (anon + file PSS, whole process tree) measured and under 29 GB", peak is not None and peak < 29, {"peak_gb": peak, "file": str(rss)})
        t4 = {}
        if a.t4_json.is_file():
            t4 = json.loads(a.t4_json.read_text())
        s4 = t4.get("summary", {})
        check("T4 test (final assets, EE, fp32) ran without errors on both groups", bool(t4) and not s4.get("errors") and s4.get("V_summary", {}).get("molecules", 0) >= 8 and s4.get("P_summary", {}).get("molecules", 0) >= 8,
              {"errors": s4.get("errors"), "V": s4.get("V_summary"), "P": s4.get("P_summary"), "total_s": s4.get("total_s")})
        sub_today = [s for s in api.competition_submissions(COMPETITION, page_size=100) if str(getattr(s, "date", ""))[:10] == today]
        check(f"submissions today ({len(sub_today)}) < {MAX_PER_DAY}", len(sub_today) < MAX_PER_DAY)
        check(f"EXP028 submissions so far ({len(ledger_events('submitted'))}) < {MAX_SUBMISSIONS_EXP028}", len(ledger_events("submitted")) < MAX_SUBMISSIONS_EXP028)
        busy = {}
        for s in ("exp028-t4-ee", "exp028-p-gen"):
            try:
                st = str(api.kernels_status(f"{OWNER}/{s}").status)
                if any(x in st for x in ("RUNNING", "QUEUED")):
                    busy[s] = st
            except Exception:
                pass
        check("no EXP028 kernel queued or running", not busy, busy)
    else:
        push = json.loads((OUT / "presubmit_push.json").read_text())
        check("push receipt passed for this notebook (< 72 h old)", push["all_ok"] and push["notebook_sha256"] == rec["notebook_sha256"] and time.time() - push["created_epoch"] < 72 * 3600)
        check("slug and version given", a.slug == rec["kernel"] and a.version is not None, {"slug": a.slug, "version": a.version})
        st = api.kernels_status(a.slug)
        check("kernel latest run COMPLETE", "COMPLETE" in str(st.status), str(st.status))
        check(f"EXP028 submissions so far ({len(ledger_events('submitted'))}) < {MAX_SUBMISSIONS_EXP028}", len(ledger_events("submitted")) < MAX_SUBMISSIONS_EXP028)
        sub_today = [s for s in api.competition_submissions(COMPETITION, page_size=100) if str(getattr(s, "date", ""))[:10] == today]
        check(f"submissions today ({len(sub_today)}) < {MAX_PER_DAY}", len(sub_today) < MAX_PER_DAY)
    receipt = {"stage": a.stage, "all_ok": all(c["ok"] for c in CHECKS), "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "created_epoch": time.time(), "package": a.pkg,
               "notebook_sha256": rec["notebook_sha256"], "code_commit": rec["code_commit"], "head": git("rev-parse", "--short", "HEAD"), "slug": a.slug, "version": a.version, "checks": CHECKS}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"presubmit_{a.stage}.json").write_text(json.dumps(receipt, indent=1, default=str) + "\n")
    print(json.dumps({"stage": a.stage, "all_ok": receipt["all_ok"], "failed": [c["check"] for c in CHECKS if not c["ok"]]}, indent=1))
    sys.exit(0 if receipt["all_ok"] else 1)


if __name__ == "__main__":
    main()
