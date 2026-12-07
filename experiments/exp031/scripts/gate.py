"""EXP031 gate: packaging checks before a variant is pushed and before it is submitted. It protects the submission slot and the GPU quota (a notebook that crashes,
runs the full pipeline at commit, or mounts a missing dataset); it does not judge the idea - the hidden set does (user order 2026-11-17).

    gate.py push   --name ov70
    gate.py submit --name ov70 --version 1 --commit-out CASMI_Experiment_031/kaggle_out/ov70_v1

push:   notebook = record; declared difference against N1b only, changed cells still under the fast-path switch; no undefined name; kernel metadata; the 48-molecule
        CPU replay of THIS notebook ran clean (receipt ok, the changed stage ran); the fast-path proof (4 scenarios) passed for THIS notebook; the mounted datasets
        exist; quota; submissions today; GPU sessions.
submit: the push receipt; kernel COMPLETE; the commit run took the fast path, verified all 633 assets and returned the fixture; submissions today.
Writes manifests/gate_<stage>_<name>.json (and manifests/presubmit_submit.json for `kaggle_ops.py submit --receipt`). Run with the Kaggle-API python from the repo root.
"""
from __future__ import annotations

import argparse
import base64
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
sys.path.insert(0, str(REPO / "experiments/exp030/scripts"))
import presubmit_f0 as PF  # noqa: E402  (pure helpers: undefined_names, remote_files, sha)

D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
OUT = REPO / "experiments/exp031/manifests"
COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
MAX_PER_DAY = 5
MAX_GPU_SESSIONS = 2
FLAG_LINE = "if not EXP017_FAST_COMMIT:\n"
N2_REPLAY_MAY_SKIP: list = []        # N2 stages that cannot apply on the CPU replay (none: every added stage must apply there)
N2_REPLAY_STATUS = "ok"
CHECKS: list[dict] = []


def check(name: str, ok: bool, detail=None) -> bool:
    CHECKS.append({"check": name, "ok": bool(ok), "detail": detail})
    print(("ok   " if ok else "FAIL ") + name, "" if ok else json.dumps(detail, default=str)[:900], flush=True)
    return bool(ok)


def git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True).stdout.strip()


def src(c: dict) -> str:
    return "".join(c["source"])


def undefined_names(nb_path: Path) -> dict:
    """presubmit_f0.undefined_names with one correction: a cell is parsed as it is, and lines that start with '!' or '%' are dropped only when it does not parse
    (the EXP029 helper drops them always, which breaks cells whose continuation lines start with the % operator: the .505 chain's APRIOR, UNIQ and E180X cells)."""
    import ast
    import builtins

    def tree(x):
        try:
            return ast.parse(x)
        except SyntaxError:
            return ast.parse("\n".join(l for l in x.splitlines() if not l.lstrip().startswith(("!", "%"))))
    srcs = ["".join(c["source"]) for c in json.loads(nb_path.read_text())["cells"] if c["cell_type"] == "code"]
    trees = [tree(x) for x in srcs]
    bound = set(dir(builtins)) | {"display", "get_ipython"}
    for tr in trees:
        for n in ast.walk(tr):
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
    for i, (x, tr) in enumerate(zip(srcs, trees)):
        if not any(k in x for k in ("EXP029", "EXP025", "EXP030", "EXP031")):
            continue
        miss = sorted({n.id for n in ast.walk(tr) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in bound})
        if miss:
            bad[f"code cell {i}"] = miss
    return bad


def added_text(N2, srcs: dict, k: int, rec: dict) -> str | None:
    """The text an added cell of an N2 build must have: the pinned .505 notebook's cell, wrapped, with the record's declared edits for that cell applied (each
    `old` must occur exactly once). None when a declared edit does not apply."""
    t = srcs[k] if k == 21 else N2.A.wrap_cell(srcs[k])
    for e in rec.get("n2_added_edits") or []:
        if e["added_key"] == k:
            if t.count(e["old"]) != 1 or e["old"] == e["new"]:
                return None
            t = t.replace(e["old"], e["new"])
    return t


def vtier_check(rec: dict, cells: list, ins: set, N2) -> tuple:
    """(index of the tier cell or None, ok). A build with the public .509 chain's last cell (vt_port.py): the cell is the builder's text (header with the asset
    pins, the pinned cell verbatim, receipt tail) under the fast-path switch, sits between E180X and N2's stage receipt, the pinned local copies are in place and
    the pipeline's scorer is held to the pinned v80 copy. A build without it: nothing to check."""
    vt = rec.get("vtier")
    if not vt:
        return None, True
    import vt_port as VT
    j = vt["cell_index"]
    own = vt.get("own")          # None: the public library; {'lp': KEY}: our own library and prior (vt_own_pins.json); 'cell': 2 = the .512 notebook's cell
    sp = VT.spec(own); vc = VT.CELLS[VT.cell_of(own)]
    want = VT.cell_text(N2.A.wrap_cell, own)
    nf = (1 if rec.get("fwd") else 0) + (1 if rec.get("doc") else 0)      # the forward re-rank cell (fwd_port.py) and the documentation cell (doc_port.py) sit between the tier and the stage receipt
    ok = (j in ins and j + 1 + nf == max(ins) and src(cells[j]) == want and want.startswith(FLAG_LINE) and hashlib.sha256(want.encode()).hexdigest() == vt["cell_sha256"]
          and "EXP031 N2 (D11)" in src(cells[j + 1 + nf]) and vc["src_sha"] == vt["source_notebook_sha256"] and vc["cell_sha"] == vt["source_cell_sha256"] and vc["source"] == vt["source"] and VT.local_pins_ok(own)
          and all(d in rec["dataset_sources"] for d in sp["datasets"]) and sp["datasets"] == vt["datasets"] and len(sp["pins"]) == vt["pins"]
          and (VT.is_public(own) or not any(x in d for d in rec["dataset_sources"] for x in VT.PUBLIC_TIER_NAMES))   # an own build never mounts the public library, its prior or its parent file
          and sum(src(c).count(VT.SCORER_NEW) for c in cells if c["cell_type"] == "code") == 1)
    if vt.get("agr"):            # the public analog channel + agreement at the end of the tier cell (agr_port.py): the record is the module's, the pinned files are in place
        import agr_port as AG
        _ao = (own or {}).get("agr")                 # the build's options: the public ranker file (FRANK) or our own ranker (the only form an own build may carry)
        ok = (ok and vt["agr"] == sp.get("agr") and AG.slug_of(_ao) in rec["dataset_sources"] and AG.local_pins_ok(Path(rec["replay_input_root"]), _ao)
              and (VT.is_public(own) or (AG.ranker_of(_ao) is not None and AG.SLUG not in rec["dataset_sources"]))
              and (not vt["agr"].get("lib") or (AG.LIB_SLUG in rec["dataset_sources"] and AG.lib_pins_ok(Path(rec["replay_input_root"]))))
              and sum(src(c).count(AG.MARK) for c in cells if c["cell_type"] == "code") == 1)
    return j, ok


def fwd_check(rec: dict, cells: list, ins: set, N2) -> tuple:
    """(index of the forward re-rank cell or None, ok). A build with fwd_port.py's cell: it is the builder's text for the recorded options, under the fast-path
    switch, right after the tier cell and right before N2's stage receipt; the rule's source pins and the runner pins are the module's; the replay root holds
    the pinned runner files. A build without it: nothing to check."""
    fw = rec.get("fwd")
    if not fw:
        return None, True
    import fwd_port as FW
    j = fw["cell_index"]
    dc = rec.get("doc") or {}
    pre, post = int(dc.get("pos") == "before_fwd"), int(dc.get("pos") == "last")      # a documentation cell before or after it
    want = FW.cell_text(N2.A.wrap_cell, fw["options"])
    ok = (bool(rec.get("vtier")) and j == rec["vtier"]["cell_index"] + 1 + pre and j in ins and j + 1 + post == max(ins) and src(cells[j]) == want and want.startswith(FLAG_LINE)
          and hashlib.sha256(want.encode()).hexdigest() == fw["cell_sha256"] and "EXP031 N2 (D11)" in src(cells[j + 1 + post]) and FW.cfg_of(fw["options"]) == fw["cfg"]
          and (FW.SOURCE, FW.SRC_SHA, FW.CELL_SHA) == (fw["rule_source"], fw["rule_notebook_sha256"], fw["rule_cell_sha256"]) and FW.PINS == fw["pins"]
          and FW.local_pins_ok(Path(rec["replay_input_root"])) and sum(src(c).count(FW.MARK) for c in cells if c["cell_type"] == "code") == 1)
    return j, ok


def doc_check(rec: dict, cells: list, ins: set, N2) -> tuple:
    """(index of the documentation re-rank cell or None, ok). A build with doc_port.py's cell: it is the builder's text for the recorded options, under the
    fast-path switch, after the tier cell, before the forward re-rank or last, and before N2's stage receipt; the rule's source pins and the chem.py pin are the
    module's; the replay root holds the pinned files; a forward re-rank before it has the lowered session clock. A build without it: nothing to check."""
    dc = rec.get("doc")
    if not dc:
        return None, True
    import doc_port as DC
    j, fw = dc["cell_index"], rec.get("fwd")
    want = DC.cell_text(N2.A.wrap_cell, dc["options"])
    pre, post = int(bool(fw) and dc["pos"] == "last"), int(bool(fw) and dc["pos"] == "before_fwd")      # the forward re-rank cell before or after it
    ok = (bool(rec.get("vtier")) and dc["pos"] in ("before_fwd", "last") and (bool(fw) or dc["pos"] == "last") and j == rec["vtier"]["cell_index"] + 1 + pre and j in ins
          and j + 1 + post == max(ins) and src(cells[j]) == want and want.startswith(FLAG_LINE) and hashlib.sha256(want.encode()).hexdigest() == dc["cell_sha256"]
          and "EXP031 N2 (D11)" in src(cells[j + 1 + post]) and DC.cfg_of(dc["options"]) == dc["cfg"]
          and (DC.SOURCE, DC.SRC_SHA, DC.CELL_SHA) == (dc["rule_source"], dc["rule_notebook_sha256"], dc["rule_cell_sha256"]) and DC.PINS == dc["pins"]
          and DC.local_pins_ok(Path(rec["replay_input_root"])) and sum(src(c).count(DC.MARK) for c in cells if c["cell_type"] == "code") == 1
          and (not pre or fw["cfg"]["session_s"] <= DC.FWD_SESSION_S_BEFORE_DOC))
    return j, ok


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["push", "submit"])
    ap.add_argument("--name", required=True)
    ap.add_argument("--version", type=int)
    ap.add_argument("--commit-out", type=Path, default=None)
    a = ap.parse_args()
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    pkg = D31 / "package" / a.name
    rec = json.loads((pkg / "package_record.json").read_text())
    nb = Path(rec["notebook"])
    slug = rec["kernel"]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    check("notebook file = package record", PF.sha(nb) == rec["notebook_sha256"])
    cells = json.loads(nb.read_text())["cells"]
    sent = json.loads(nb.read_text())          # the text the Kaggle client sends: json.dumps of the notebook with code outputs emptied
    for c in sent["cells"]:
        if c["cell_type"] == "code":
            c["outputs"] = []
    check("notebook source as the Kaggle client sends it is under 1 MB (Kaggle refused N2 at 1.16 MB on 2026-11-24; 1.02 MB went through)",
          len(json.dumps(sent).encode()) < (1 << 20) - 8192, {"bytes": len(json.dumps(sent).encode())})
    base = json.loads(Path(rec["base_notebook"]).read_text())["cells"]
    ins = set(rec["inserted_cells"])
    rest = [c for i, c in enumerate(cells) if i not in ins]
    differing = [i for i, (x, y) in enumerate(zip(rest, base)) if x != y]
    check("difference against N1b's packaged notebook = the declared cells only", PF.sha(Path(rec["base_notebook"])) == rec["base_notebook_sha256"] and len(rest) == len(base)
          and differing == rec["cells_differing_from_base_after_removing_inserted"], {"differing": differing})
    guard = [i for i, c in enumerate(base) if c["cell_type"] == "code" and "visible-fixture quota-saving guard" in src(c)]
    changed_code = [i for i in differing if rest[i]["cell_type"] == "code"]
    mir = rec.get("mirror")
    n2 = rec.get("n2")
    if n2 and mir:
        # the Mirror on N2 (11-25): before the guard the integrity table is N2's, the pinned-sources cell holds the Mirror-patched pipeline (compressed), the guard has
        # the Mirror smoke and one verification cell sits before it; the added cells are the pinned .505 notebook's, verbatim
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import n2_port as N2
        want_int = N2.A.integrity_cell(N2.A.asset_rows() + N2.snapshot_rows(), N2.A.SNAPSHOT_SLUGS + N2.SNAPSHOTS)
        srcs = N2.source_cells()
        vt_i, vt_ok = vtier_check(rec, cells, ins, N2)
        fw_i, fw_ok = fwd_check(rec, cells, ins, N2)
        dc_i, dc_ok = doc_check(rec, cells, ins, N2)
        ok, detail = len(guard) == 1 and guard[0] in ins and vt_ok and fw_ok and dc_ok, {"guard": guard, "changed_code": changed_code, "inserted": sorted(ins), "vtier_ok": vt_ok, "fwd_ok": fw_ok, "doc_ok": dc_ok}
        if ok:
            g, b, i_int = guard[0], n2["replaced_cells"]["sources"], n2["replaced_cells"]["integrity"]
            ins_l = sorted(i for i in ins if i != g and i != vt_i and i != fw_i and i != dc_i)      # N2's added cells; the verification cell sits at the guard's index in N1b
            added = [(k, j) for k, j in zip(N2.ADDED, ins_l)]
            ok_added = (len(ins_l) == len(N2.ADDED) + 1 and all(cells[j]["cell_type"] == ("markdown" if k == 21 else "code") for k, j in added)
                        and all(src(cells[j]) == added_text(N2, srcs, k, rec) for k, j in added)
                        and src(cells[ins_l[-1]]) == N2.A.wrap_cell(N2.STAGE_RECEIPT % {"source": N2.SOURCE, "sha": N2.SRC_SHA}))
            new_b64, new_cut = N2.frozen_of(src(rest[b]))
            old_b64, old_cut = N2.frozen_of(src(base[b]))
            npin, opin = re.findall(r"FROZEN_SHA256 = '([0-9a-f]{64})'", new_cut), re.findall(r"FROZEN_SHA256 = '([0-9a-f]{64})'", old_cut)
            detail.update({"pipeline_sha256": hashlib.sha256(base64.b64decode(new_b64)).hexdigest(), "pinned": npin, "added_ok": ok_added})
            ok = (sorted(i for i in changed_code if i <= g) == sorted([i_int, b, g]) and src(rest[i_int]) == want_int
                  and bool(N2.SRC_COMPACT.search(src(rest[b]))) and bool(N2.SRC_PLAIN.search(src(base[b])))
                  and npin == [mir["frozen_sha256"]] and detail["pipeline_sha256"] == mir["frozen_sha256"] and opin == [mir["frozen_sha256_base"]]
                  and hashlib.sha256(base64.b64decode(old_b64)).hexdigest() == opin[0] and new_cut.replace(npin[0], opin[0]) == old_cut
                  and hashlib.sha256(src(cells[g]).encode()).hexdigest() == mir["verify_cell_sha256"]
                  and f'EXP027_MIRROR_MANIFEST_SHA256 = "{mir["manifest_sha256"]}"' in src(cells[g])
                  and src(rest[g]).count(mir["smoke_addition"]) == 1 and src(rest[g]).replace(mir["smoke_addition"], "") == src(base[g])
                  and all(src(rest[i]).startswith(FLAG_LINE) for i in changed_code if i > g) and ok_added and N2.SRC_SHA == n2["source_notebook_sha256"]
                  and len(N2.snapshot_rows()) + len(N2.A.asset_rows()) == rec["expected_assets"])
        check("Mirror on N2: before the guard only N2's integrity table (= the builder's), the pinned-sources cell (the Mirror-patched pipeline, compressed: pinned sha "
              "= record = sha of the decoded payload; nothing else in the cell differs), the guard's Mirror smoke and one verification cell differ from N1b; the "
              "added cells are the pinned .505 notebook's, verbatim; every other changed code cell stays under the fast-path switch", ok, detail)
    elif n2:
        # N2 variants (n2_port.py): the integrity table before the guard lists the two new pinned snapshots in place of exp029-extlib; the added cells are the pinned
        # .505 notebook's, verbatim, under the fast-path switch (one markdown cell among them)
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import n2_port as N2
        want_int = N2.A.integrity_cell(N2.A.asset_rows() + N2.snapshot_rows(), N2.A.SNAPSHOT_SLUGS + N2.SNAPSHOTS)
        srcs = N2.source_cells()
        vt_i, vt_ok = vtier_check(rec, cells, ins, N2)
        fw_i, fw_ok = fwd_check(rec, cells, ins, N2)
        dc_i, dc_ok = doc_check(rec, cells, ins, N2)
        ins_l = sorted(i for i in ins if i != vt_i and i != fw_i and i != dc_i)
        added = [(k, j) for k, j in zip(N2.ADDED, ins_l)]
        ok_added = (len(ins_l) == len(N2.ADDED) + 1 and all(cells[j]["cell_type"] == ("markdown" if k == 21 else "code") for k, j in added)
                    and all(src(cells[j]) == added_text(N2, srcs, k, rec) for k, j in added)
                    and src(cells[ins_l[-1]]) == N2.A.wrap_cell(N2.STAGE_RECEIPT % {"source": N2.SOURCE, "sha": N2.SRC_SHA}))
        check("N2 variant: before the guard only the integrity table differs from N1b (= the builder's table for N2's snapshots) and the pinned-sources cell holds "
              "the same frozen pipeline, compressed (decoded here: equal; nothing else in the cell differs); the added cells are the pinned .505 "
              "notebook's, verbatim (a declared edit aside: `n2_added_edits`, shown in the detail), under the fast-path switch; every other changed code cell stays under the switch",
              len(guard) == 1 and [i for i in changed_code if i <= guard[0]] == sorted([n2["replaced_cells"]["integrity"], n2["replaced_cells"]["sources"]])
              and src(rest[n2["replaced_cells"]["integrity"]]) == want_int
              and N2.same_sources(src(rest[n2["replaced_cells"]["sources"]]), src(base[n2["replaced_cells"]["sources"]]))
              and all(src(rest[i]).startswith(FLAG_LINE) for i in changed_code if i > guard[0]) and ok_added and vt_ok and fw_ok and dc_ok and N2.SRC_SHA == n2["source_notebook_sha256"]
              and len(N2.snapshot_rows()) + len(N2.A.asset_rows()) == rec["expected_assets"],
              {"guard": guard, "changed_code": changed_code, "inserted": ins_l, "added_ok": ok_added, "vtier_ok": vt_ok,
               "declared_edits_in_added_cells": [{"added_key": e["added_key"], "old": e["old"][:200], "new": e["new"][:200]} for e in rec.get("n2_added_edits") or []]})
    elif not mir:
        check("guard cell and every cell before it are N1b's (header aside); every changed or inserted code cell stays under the fast-path switch",
              len(guard) == 1 and all(i > guard[0] for i in changed_code) and all(src(rest[i]).startswith(FLAG_LINE) for i in changed_code)
              and all(src(cells[i]).startswith(FLAG_LINE) for i in ins), {"guard": guard, "changed_code": changed_code, "inserted": sorted(ins)})
    else:
        # Mirror variants (variants.mirror_port): the embedded pipeline cell and the guard differ from N1b's in declared ways, and one verification cell sits before the guard
        blob_i = [i for i, c in enumerate(base) if c["cell_type"] == "code" and "FROZEN_B64 = '" in src(c)]

        def blob_of(c):
            t = src(c)
            b = re.search(r"^FROZEN_B64 = '([A-Za-z0-9+/=]+)'$", t, re.M)
            pin = re.findall(r"FROZEN_SHA256 = '([0-9a-f]{64})'", t)
            return (b.group(1) if b else ""), (pin[0] if len(pin) == 1 else None)

        ok, detail = len(guard) == 1 and len(blob_i) == 1, {"guard": guard, "blob": blob_i, "changed_code": changed_code, "inserted": sorted(ins)}
        if ok:
            g, b = guard[0], blob_i[0]
            nb64, npin = blob_of(rest[b])
            ob64, opin = blob_of(base[b])
            detail.update({"pipeline_sha256": hashlib.sha256(base64.b64decode(nb64)).hexdigest() if nb64 else None, "pinned": npin})
            ok = (sorted(i for i in changed_code if i <= g) == sorted([b, g]) and all(src(rest[i]).startswith(FLAG_LINE) for i in changed_code if i > g)
                  and sorted(ins) == [g] and hashlib.sha256(src(cells[g]).encode()).hexdigest() == mir["verify_cell_sha256"]
                  and f'EXP027_MIRROR_MANIFEST_SHA256 = "{mir["manifest_sha256"]}"' in src(cells[g])
                  and npin == mir["frozen_sha256"] == detail["pipeline_sha256"] and opin == mir["frozen_sha256_base"]
                  and src(rest[b]).replace(nb64, ob64).replace(npin, opin) == src(base[b])
                  and src(rest[g]).count(mir["smoke_addition"]) == 1 and src(rest[g]).replace(mir["smoke_addition"], "") == src(base[g])
                  and (mir["lam"] != 2.0 or mir["frozen_sha256"] == mir["exp027_mw2_frozen_sha256"]))
        check("Mirror variant: before the guard only the embedded pipeline (pinned sha = record; at weight 2 = EXP027's pipeline), the guard's Mirror smoke and one "
              "verification cell differ from N1b; every other changed code cell stays under the fast-path switch", ok, detail)
    km = json.loads((pkg / "kaggle/kernel-metadata.json").read_text())
    check("kernel metadata: private, no internet, GPU T4, competition source, id and datasets = record (N1b's ten mounts), N1b's docker image", km["is_private"] is True
          and km["enable_internet"] is False and km["enable_gpu"] is True and km["competition_sources"] == [COMPETITION] and km["id"] == slug
          and km["dataset_sources"] == rec["dataset_sources"] and km.get("machine_shape") == "NvidiaTeslaT4" and km.get("docker_image") == rec["docker_image"])
    undef = undefined_names(nb)
    check("no undefined name in the packaging cells (static, whole notebook)", not undef, undef)

    # the 48-molecule CPU replay of THIS notebook
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sc = rec.get("scorer")
    if sc:
        import replay_sc as RP    # scorer variants: the two neural passes and the notebook's averaging block run for real on the replay
    else:
        import replay_var as RP   # the EXP030 replay with the hash-checked module line left intact
    rp = D31 / "runs" / f"replay48_{a.name}"
    sm = json.loads((rp / "replay_summary.json").read_text()) if (rp / "replay_summary.json").is_file() else {}
    rcpt = json.loads((rp / "exp017_receipt.json").read_text()) if (rp / "exp017_receipt.json").is_file() else {}
    same = (rp / "replay_script.py").is_file() and RP.build_script(nb, Path(rec.get("replay_input_root", D30 / "inputs/n1b_mini")), rp.resolve())[0] == (rp / "replay_script.py").read_text()
    net, ov, rr = rcpt.get("network") or {}, (sm.get("overlay") or {}), rcpt.get("reranker") or {}
    ov_total = (rec.get("overlay_expected") or {}).get("total", 324884)
    stage_ok = net.get("status") == "ran" and (ov.get("counts") or {}).get("total") == ov_total and (ov.get("audit") or {}).get("hits", 0) > 0
    if n2:   # every added stage of the .505 chain ran on the replay and applied (the cells leave the list as it was on any error; a silent no-op must not pass)
        st = (rcpt.get("n2") or {}).get("stages") or {}
        stage_ok = stage_ok and sorted(st) == ["aprior", "e180x", "fr3to25", "npx", "p5tail", "uniq"] and (rcpt.get("n2") or {}).get("not_applied") == N2_REPLAY_MAY_SKIP
        net = {**net, "n2_stages": {k: v.get("status") for k, v in st.items()}}
    if rec.get("vtier"):   # the tier ran on the replay in the scoring-rerun mode and was applied (on a failure the cell keeps the pipeline's list: that must not pass)
        vr = json.loads((rp / "exp031_vt_receipt.json").read_text()) if (rp / "exp031_vt_receipt.json").is_file() else {}
        stage_ok = (stage_ok and vr.get("applied") is True and vr.get("same_ids") is True and vr.get("molecules") == 48 and len(vr.get("assets") or {}) == rec["vtier"]["pins"]
                    and vr.get("cell_sha256") == rec["vtier"]["source_cell_sha256"])
        net = {**net, "vtier": {k: vr.get(k) for k in ("status", "molecules", "lists_changed", "rank1_changed", "seconds")}}
        import vt_port as VT2
        vown = rec["vtier"].get("own")
        if VT2.cell_of(vown) == 2 and (VT2.is_public(vown) or vown.get("ps", VT2.PS_BASE) is not None):
            # the .512 cell's parent-spectrum evidence falls back to the plain tier on an error in the scoring rerun: on the replay it must have run and given evidence,
            # and the third re-rank scorer (the pipeline's v80 bundle) must have been found unless the build names its own scorers
            lg = (rp / "replay.log").read_text(errors="replace") if (rp / "replay.log").is_file() else ""
            m = re.search(r"parent-spectrum evidence non-zero for (\d+)/(\d+) molecules", lg)
            ps = {"failed": "PARENT SPECTRA FAILED" in lg, "nonzero": int(m.group(1)) if m else None, "of": int(m.group(2)) if m else None,
                  "third_scorer_missing": "missing_ours_bundle" in lg}
            stage_ok = stage_ok and not ps["failed"] and (ps["nonzero"] or 0) >= 1 and not ps["third_scorer_missing"]
            net["vtier"]["parent_spectra"] = ps
        st = rec["vtier"].get("site")
        if st:   # our SITE step inside the tier cell (a CPU step: the replay is its real behaviour): it ran on the replay with the recorded configuration, scored
            # molecules and met no error; in the scoring rerun a failure keeps the tier's order, and that must not pass
            sr = json.loads((rp / "exp031_site_receipt.json").read_text()) if (rp / "exp031_site_receipt.json").is_file() else {}
            site_ok = (sr.get("status") == "applied" and sr.get("cfg") == st["cfg"] and sr.get("molecules") == 48 and (sr.get("scored") or 0) >= 1 and sr.get("errors") == 0
                       and sr.get("budget_stop") is False)
            stage_ok = stage_ok and site_ok
            net["vtier"]["site"] = {k: sr.get(k) for k in ("status", "with_mh", "with_parent_spectra", "scored", "promoted", "errors", "budget_stop", "seconds")}
        ag = rec["vtier"].get("agr")
        if ag:   # the public analog channel + agreement (a CPU step: the replay is its real behaviour): it ran with the recorded configuration, the channel reached
            # every molecule the tier changed without an error or a budget stop and found candidates, and the agreement met no error; a failure keeps the list
            ar = json.loads((rp / "exp031_agr_receipt.json").read_text()) if (rp / "exp031_agr_receipt.json").is_file() else {}
            ch, ag2 = ar.get("channel") or {}, ar.get("agreement") or {}
            if ag.get("probe"):   # the probe form: the channel reached every molecule, and the final lists are exactly one new structure for the kept molecules, 'C' elsewhere
                import csv as _csv
                _rd = lambda f: {r["molecule_id"]: [x for x in r["smiles"].split(";") if x] for r in _csv.DictReader(open(rp / f))} if (rp / f).is_file() else {}
                full, got, kept = _rd("submission_before_agr_probe.csv"), _rd("submission.csv"), ar.get("kept") or {}
                agr_ok = (ar.get("status") == "applied" and ar.get("cfg") == ag["cfg"] and ar.get("probe") == ag["probe"] and ar.get("molecules") == 48 and len(full) == 48
                          and list(full) == list(got) and ar.get("channel_molecules") == 48 - ch.get("no_cands", 0) and not ch.get("error") and not ch.get("budget")
                          and (ch.get("logits") or 0) >= 1 and 2 <= len(kept) < 48 and set(kept) <= set(full)
                          and all((len(got[m]) == 1 and got[m] != ["C"] and got[m][0] not in full[m][:25]) if m in kept else got[m] == ["C"] for m in full))
            else:
              agr_ok = (ar.get("status") == "applied" and ar.get("cfg") == ag["cfg"] and ar.get("molecules") == 48 and (ar.get("tier_changed") or 0) >= 1
                      and ar.get("channel_molecules") == (48 if ag["cfg"].get("scope") == "all" else ar.get("tier_changed")) - ch.get("no_cands", 0) and not ch.get("error") and not ch.get("budget")
                      and (ar.get("with_candidates") or 0) >= 1 and (ch.get("logits") or 0) >= 1 and not ag2.get("error") and (rp / "submission_before_agree.csv").is_file())
            if ag["cfg"].get("v") == 2:   # v2: the library came prebuilt (the pinned count of spectra) and the step's memory is in the receipt: this process's
                # high-water mark may grow by at most 4 GB over the step (the hidden run has about 29 GB; the first form's loader took 13 GB and more)
                import agr_port as _AGm
                rb, ra = ar.get("rss_gb_before") or [], ar.get("rss_gb_after") or []
                agr_ok = (agr_ok and len(rb) == 2 and len(ra) == 2 and ra[0] - rb[0] <= 4.0 and ra[1] - rb[1] <= 4.0 and ch.get("library_spectra") == _AGm.LIB_SPECTRA
                          and not ar.get("fingerprint_retry"))      # [high-water mark, resident]; on the replay the fingerprint subprocess needs no second try
            if ag["cfg"].get("loud"):     # the loud form: on the replay the agreement changes no list (the outcome 'unchanged'), so every fourth final list is 'C' and
                # the other lists are untouched by it; a forced-failure test build ('head') keeps every second list
                import csv as _csv2
                fin = [r["smiles"] for r in _csv2.DictReader(open(rp / "submission.csv"))] if (rp / "submission.csv").is_file() else []
                want = "head" if ag["cfg"].get("test_fail") else ("acted" if (ar.get("lists") or {}).get("changed", 0) > 0 else "unchanged")
                keep = {"acted": lambda i: True, "unchanged": lambda i: i % 4 != 0, "head": lambda i: i % 2 == 0}[want]
                loud_ok = (ar.get("loud") == want and "loud_error" not in ar and len(fin) == 48 and all((s != "C") == keep(i) for i, s in enumerate(fin)))
                agr_ok = (loud_ok and ar.get("status", "").startswith("not applied: forced")) if ag["cfg"].get("test_fail") else (agr_ok and loud_ok)
            stage_ok = stage_ok and agr_ok
            net["vtier"]["agr"] = {"status": ar.get("status"), "tier_changed": ar.get("tier_changed"), "channel": ch, "with_candidates": ar.get("with_candidates"), "probe_kept": len(ar.get("kept") or {}) if ag.get("probe") else None,
                                   "agreement": ag2, "lists": ar.get("lists"), "seconds": ar.get("seconds"), "rss_gb": [ar.get("rss_gb_before"), ar.get("rss_gb_after")], "loud": ar.get("loud")}
    if rec.get("fwd"):   # the forward re-rank ran on the replay (the main stage's scores of the 48-molecule rehearsal are in place) and changed lists; on any
        # error the cell keeps the list, and that must not pass. Without a GPU the replay predicts no new candidate: the runner path is the main stage's own.
        fr = json.loads((rp / "exp031_fwd_receipt.json").read_text()) if (rp / "exp031_fwd_receipt.json").is_file() else {}
        fl, fi, fg = fr.get("lists") or {}, fr.get("ice") or {}, fr.get("gl") or {}
        if rec["fwd"]["cfg"].get("deep"):
            # the deep form (a probe of the library step): its lists are the library's own structures, which the main stage never scored, so the CPU replay can only
            # show that the long lists were built and handed to the runners (no reuse, no change). The runner path on such structures is shown by the one-H100 dry
            # run of THIS build's replay (fwd_dry.py -> runs/fwd_dry_<name>/fwd_dry_summary.json): the same configuration, the same lists, every model predicted,
            # and structures from beyond rank 25 reached a list.
            fd = fr.get("deep") or {}
            dp = rp.parent / ("fwd_dry_" + rp.name.split("replay48_", 1)[-1]) / "fwd_dry_summary.json"
            dry = json.loads(dp.read_text()) if dp.is_file() else {}
            dq = dry.get("receipt") or {}
            dry_ok = (dq.get("status") == "applied" and dq.get("cfg") == rec["fwd"]["cfg"] and (dq.get("deep") or {}) == fd
                      and all(((dq.get(k) or {}).get("predicted") or 0) >= 1 for k in ("ice", "gl", "mirror")) and ((dry.get("deep_lifted") or {}).get("lists") or 0) >= 1)
            stage_ok = (stage_ok and fr.get("status") == "applied" and fr.get("molecules") == 48 and fr.get("cfg") == rec["fwd"]["cfg"] and (fd.get("lists") or 0) >= 1
                        and (fd.get("longest") or 0) > 25 and (fi.get("to_predict") or 0) >= 1 and (fg.get("to_predict") or 0) >= 1
                        and (fr.get("mirror") or {}).get("status") == "ok" and ((fr.get("mirror") or {}).get("molecules") or 0) >= 1 and dry_ok)
            net = {**net, "fwd": {"status": fr.get("status"), "deep": fd, "lists": fl, "ice": fi, "gl": fg, "mirror": fr.get("mirror"), "seconds": fr.get("seconds"),
                                  "dry_run": {"file": str(dp), "found": dp.is_file(), "ok": dry_ok, "predicted": {k: (dq.get(k) or {}).get("predicted") for k in ("ice", "gl", "mirror")},
                                              "runner_seconds": {k: (dq.get(k) or {}).get("runner_seconds") for k in ("ice", "gl", "mirror")}, "deep_lifted": dry.get("deep_lifted")}}}
        else:
            stage_ok = (stage_ok and fr.get("status") == "applied" and fr.get("molecules") == 48 and fr.get("cfg") == rec["fwd"]["cfg"] and fl.get("reranked", 0) >= 1
                        and fl.get("changed", 0) >= 1 and fi.get("reused", 0) >= 1 and fg.get("reused", 0) >= 1 and (rp / "submission_before_fwd.csv").is_file()
                        # the Mirror form: the cell found molecules for the Mirror (on the CPU replay no runner starts, so no Mirror score exists there)
                        and (not rec["fwd"]["cfg"].get("mirror_lam") or ((fr.get("mirror") or {}).get("status") == "ok" and (fr.get("mirror") or {}).get("molecules", 0) >= 1)))
            net = {**net, "fwd": {"status": fr.get("status"), "lists": fl, "ice": fi, "gl": fg, "seconds": fr.get("seconds"), **({"mirror": fr.get("mirror")} if rec["fwd"]["cfg"].get("mirror_lam") else {})}}
            pb = rec["fwd"]["cfg"].get("probe")
            if pb:   # the single-rank probe: the replay's final lists are exactly the cut of the lists the forward step left (rank K alone, or ranks K..25 moved up)
                import csv
                rd = lambda f: {r["molecule_id"]: [t for t in r["smiles"].split(";") if t] for r in csv.DictReader(open(rp / f))} if (rp / f).is_file() else {}
                full, got = rd("submission_before_probe.csv"), rd("submission.csv")
                cut = (lambda l: l[pb["k"] - 1:pb["k"]]) if pb["mode"] == "rank" else (lambda l: l[pb["k"] - 1:25])
                pr = json.loads((rp / "exp031_probe_receipt.json").read_text()) if (rp / "exp031_probe_receipt.json").is_file() else {}
                kept = set(pr.get("kept") or []) if pb.get("cond") else set(full)      # a conditional probe: the molecules the cell found to meet its condition
                probe_ok = (len(full) == 48 and list(full) == list(got) and all(got[m] == ((cut(full[m][:25]) if m in kept else []) or ["C"]) for m in full) and pr.get("probe") == pb
                            and (not pb.get("cond") or (2 <= len(kept) < 48 and kept <= set(full)))
                            and pr.get("molecules") == 48 and sum(v != ["C"] for v in got.values()) >= (2 if pb.get("cond") else 24))
                stage_ok = stage_ok and probe_ok
                net["fwd"]["probe"] = {"ok": probe_ok, "receipt": pr}
    if ((rec.get("fwd") or {}).get("cfg") or {}).get("strat"):   # STRAT (strat_port.py, the end of the forward cell; a CPU step: the replay is its real behaviour): it ran
        # with the recorded configuration from the first configured backup, picked a real part of the 48 molecules, and the lists agree with its receipt: every changed
        # list is the backup's list, and (group 'weak') no changed molecule is one whose list the tier had changed (the tier acts outside the weak group only)
        import csv as _csv
        st_c = rec["fwd"]["cfg"]["strat"]
        st_r = json.loads((rp / "exp031_strat_receipt.json").read_text()) if (rp / "exp031_strat_receipt.json").is_file() else {}
        st_l = st_r.get("lists") or {}
        rdl = lambda f: {r["molecule_id"]: r["smiles"] for r in _csv.DictReader(open(rp / f))} if f and (rp / f).is_file() else {}
        fin, bst, snap, bvt = rdl("submission.csv"), rdl("submission_before_strat.csv"), rdl(st_r.get("snapshot")), rdl("submission_before_vt.csv")
        tier_out = rdl("submission_before_agree.csv") or rdl("submission_before_doc.csv") or rdl("submission_before_fwd.csv")
        chg = [m for m in fin if fin[m] != bst.get(m)]
        tier_changed = {m for m in bvt if tier_out.get(m) != bvt[m]}
        weak = st_r.get("weak") or 0
        st_any = (st_r.get("weakany") or {}).get("not_all_positive") or 0      # group 'weakany': the picked molecules that are not all-positive (the replay must hold one)
        strat_ok = (st_r.get("status") == "applied" and st_r.get("cfg") == st_c and st_r.get("molecules") == 48 and st_r.get("snapshot") == st_c["snapshots"][0] and 1 <= weak < 48
                    and st_l.get("picked") == {"weak": weak, "nonweak": 48 - weak}.get(st_c["group"], weak + st_any) and (st_c["group"] != "weakany" or 1 <= st_any < 48 - weak)
                    and not st_l.get("missing") and st_l.get("changed", 0) >= 1
                    and len(fin) == len(bst) == len(snap) == len(bvt) == 48 and len(chg) == st_l.get("changed") and all(fin[m] == snap[m] for m in chg)
                    and (st_c["group"] != "weak" or (len(tier_changed) >= 1 and not (set(chg) & tier_changed) and weak + len(tier_changed) <= 48)))
        stage_ok = stage_ok and strat_ok
        net = {**net, "strat": {"ok": strat_ok, "status": st_r.get("status"), "snapshot": st_r.get("snapshot"), "weak": st_r.get("weak"), "lists": st_l, "tier_changed": len(tier_changed), "weakany": st_r.get("weakany"),
                                "weak_snapshot_differs_from_tier_input": st_r.get("weak_snapshot_differs_from_tier_input")}}
    if rec.get("doc"):   # the documentation re-rank ran on the replay and changed lists (a CPU step: the replay is its real behaviour); an error keeps the list and must not pass
        dr = json.loads((rp / "exp031_doc_receipt.json").read_text()) if (rp / "exp031_doc_receipt.json").is_file() else {}
        dl = dr.get("lists") or {}
        stage_ok = (stage_ok and dr.get("status") == "applied" and dr.get("molecules") == 48 and dr.get("cfg") == rec["doc"]["cfg"] and dl.get("changed", 0) >= 1
                    and (dr.get("matched_structures") or 0) >= 1 and (rp / "submission_before_doc.csv").is_file())
        net = {**net, "doc": {"status": dr.get("status"), "lists": dl, "matched": dr.get("matched_structures"), "structures": dr.get("structures"), "seconds": dr.get("seconds")}}
        if rec["doc"]["cfg"].get("an2"):   # the public analog rank-2 insert at the end of the documentation cell (a CPU step): it ran with the recorded thresholds on the
            # candidates the channel wrote, met no error, and its own audit agrees with the lists; at the public thresholds it may change no replay list (one molecule
            # passes the score floor), a test build with opened thresholds must change some
            a2 = json.loads((rp / "exp031_an2_receipt.json").read_text()) if (rp / "exp031_an2_receipt.json").is_file() else {}
            au, al, ac2 = a2.get("audit") or {}, a2.get("lists") or {}, rec["doc"]["cfg"]["an2"]
            an2_ok = (a2.get("status") == "applied" and a2.get("cfg") == ac2 and a2.get("molecules") == 48 and not au.get("error") and (au.get("eligible") or 0) >= 1
                      and al.get("changed") == au.get("changed") and al.get("changed", 0) == al.get("inserted", 0) + al.get("moved", 0)
                      and (ac2["min_pred"] >= -0.5 or al.get("changed", 0) >= 2))
            stage_ok = stage_ok and an2_ok
            net["doc"]["an2"] = {"status": a2.get("status"), "audit": au, "lists": al}
    if rec.get("no_nist"):   # the NIST-named library rows were dropped on the replay: the count itself and the smaller Source A
        stage_ok = (stage_ok and (ov.get("counts") or {}).get("nist_named_dropped") == rec["overlay_expected"]["nist_named_dropped"] > 0
                    and (ov.get("counts") or {}).get("source_a") == rec["overlay_expected"]["source_a"])
    if rec.get("r1"):
        stage_ok = stage_ok and rr.get("status") == "ran" and rr.get("lists_changed", 0) > 0
    if (rec.get("extra") or {}).get("gnps_wide"):   # OVG: the third reference source loaded in full on the replay
        stage_ok = stage_ok and (ov.get("counts") or {}).get("source_c") == rec["extra"]["gnps_wide"]["rows_kept"] and "source_c_error" not in (ov.get("counts") or {})
    if sc:   # the neural layer ran for real with both models on every row, and its order differs from N1b's own scorer replay (replay48sc_n1b; replay_sc.vs_base)
        ns, vs = sm.get("neural_shift") or {}, sm.get("vs_n1b_scorer_replay") or {}
        stage_ok = (stage_ok and ns.get("rows", 0) > 0 and ns.get("private_ok_rows") == ns.get("rows") == ns.get("public_ok_rows")
                    and vs.get("reference") is True and vs.get("neural_top1_differs_from_n1b", 0) > 0)
        net = {**net, "scorer": sc, "neural_shift": ns, "vs_n1b_scorer_replay": vs}
    check("48-molecule CPU replay of THIS notebook: rc 0, receipt ok, network stage ran, overlay loaded its expected references and hit, (R1) reranker ran and changed "
          "lists, (N2) every added stage applied",
          same and sm.get("rc") == 0 and sm.get("receipt_status") == ("ok" if not (n2 and N2_REPLAY_MAY_SKIP) else N2_REPLAY_STATUS) and stage_ok,
          {"same_script": same, "rc": sm.get("rc"), "receipt": sm.get("receipt_status"), "network": net, "overlay": ov.get("audit"), "counts": ov.get("counts"),
           "reranker": {k: v for k, v in rr.items() if k != "exception"}})

    if rec.get("local_only"):
        check("this build is for local replays only (it mounts a file that is never uploaded)", False)
    if a.stage == "push":
        pf = OUT / f"fastpath_proof_{a.name}.json"
        proof = json.loads(pf.read_text()) if pf.is_file() else {"all_ok": False, "notebook_sha256": None}
        check("fast-path proof (4 scenarios) passed for this notebook", proof["all_ok"] and proof["notebook_sha256"] == rec["notebook_sha256"],
              {k: v.get("ok") for k, v in (proof.get("scenarios") or {}).items()})
        missing = {}
        for ds in rec["dataset_sources"]:
            try:
                if not PF.remote_files(api, ds):
                    missing[ds] = "no files"
            except Exception as e:
                missing[ds] = repr(e)[:160]
        check(f"all {len(rec['dataset_sources'])} mounted datasets exist on Kaggle", not missing, missing)
        from kaggle_ops import seconds as secs
        raw = json.loads(str(api.quota_view()))
        gq = raw.get("gpuQuota", {})
        used, allowed = secs(gq.get("timeUsed", 0)), secs(gq.get("totalTimeAllowed", 0))
        check("GPU quota: used + 20 min < weekly allowance", allowed > 0 and used + 1200 < allowed, {"used_s": used, "allowed_s": allowed})
    sub_today = [s for s in api.competition_submissions(COMPETITION, page_size=100) if str(getattr(s, "date", ""))[:10] == today]
    check(f"submissions today ({len(sub_today)}) < {MAX_PER_DAY}", len(sub_today) < MAX_PER_DAY)
    if a.stage == "push":
        busy = {}
        for k in api.kernels_list(mine=True, sort_by="dateRun", page_size=20) or []:
            try:
                s = str(api.kernels_status(k.ref).status)
            except Exception:
                continue
            if any(x in s for x in ("RUNNING", "QUEUED")):
                busy[k.ref] = s
        check(f"Kaggle GPU sessions running or queued ({len(busy)}) < {MAX_GPU_SESSIONS} and none for this slug", len(busy) < MAX_GPU_SESSIONS and slug not in busy, busy)
    else:
        push = json.loads((OUT / f"gate_push_{a.name}.json").read_text())
        check("push receipt passed for this notebook (< 72 h old)", push["all_ok"] and push["notebook_sha256"] == rec["notebook_sha256"] and time.time() - push["created_epoch"] < 72 * 3600)
        check("version given", a.version is not None, a.version)
        st = api.kernels_status(slug)
        check("kernel latest run COMPLETE", "COMPLETE" in str(st.status), str(st.status))
        cr = json.loads((a.commit_out / "exp017_receipt.json").read_text()) if a.commit_out and (a.commit_out / "exp017_receipt.json").is_file() else {}
        out_csv = a.commit_out / "submission.csv" if a.commit_out else None
        check("commit-run receipt: fast path, status ok, forward smoke ok, all 633 assets verified, submission.csv = the fixture", cr.get("path") == "fast_commit"
              and cr.get("status") == "ok" and (cr.get("forward_smoke") or {}).get("status") == "ok" and (cr.get("assets") or {}).get("files") == rec["expected_assets"]
              and out_csv is not None and out_csv.is_file() and PF.sha(out_csv) == rec["fixture_file_sha256"],
              {k: cr.get(k) for k in ("path", "status", "assets")} | {"smoke": (cr.get("forward_smoke") or {}).get("status"), "csv": str(out_csv)})
        if rec.get("mirror"):
            ms = cr.get("mirror_smoke") or {}
            check("commit-run receipt: Mirror smoke ok on the GPU, both polarities scored", ms.get("status") == "ok" and str(ms.get("device", "")).startswith("cuda")
                  and all(int(((ms.get("by_polarity") or {}).get(k) or {}).get("n_cands_scored", 0)) > 0 for k in ("positive", "negative")), ms)
    receipt = {"stage": a.stage, "all_ok": all(c["ok"] for c in CHECKS), "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "created_epoch": time.time(),
               "package": a.name, "notebook_sha256": rec["notebook_sha256"], "code_commit": rec["code_commit"], "head": git("rev-parse", "--short", "HEAD"), "slug": slug,
               "version": a.version, "checks": CHECKS}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"gate_{a.stage}_{a.name}.json").write_text(json.dumps(receipt, indent=1, default=str) + "\n")
    if a.stage == "submit":
        (OUT / "presubmit_submit.json").write_text(json.dumps(receipt, indent=1, default=str) + "\n")
    print(json.dumps({"stage": a.stage, "name": a.name, "all_ok": receipt["all_ok"], "failed": [c["check"] for c in CHECKS if not c["ok"]]}, indent=1))
    sys.exit(0 if receipt["all_ok"] else 1)


if __name__ == "__main__":
    main()
