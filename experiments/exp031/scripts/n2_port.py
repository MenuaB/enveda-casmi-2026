"""EXP031 N2: the public .505 chain on N1b's packaging (the refresh chore of CI-049; user rule of 2026-11-17: a public find at +.008 or more is ported once).

Source (untrusted, read as data, hash-pinned): kozykappa/casmi26-lb-0-505, pulled 2026-11-23, sha256 9c011a3a... (the copy V505 pushes unchanged). Its 23 code cells are
the .488 notebook's 17 (N1b's lineage: checked here, cells 0-13 and 16 byte for byte) with two cells replaced and six added:

  cell 14  network stage: N-1c lambda .35 with the library / mass / two-step switches and the rank-1 lock ("D-L1")      replaces N1b's N-1c cell
  cell 15  external-library overlay, wider version, on taeyangg4/casmi26-extlib-gnps-full                                replaces N1b's overlay cell
  cell 17  P5 tail (an Engine 1 rerun with transformable parents first; new generated candidates on ranks 3-25)          added after the layer audit, in the source's order
  cell 18  FR 3-25 (FRNet fragment re-ranker, ranks 1-2 locked; weights from taeyangg4/casmi26-fr3to25-clean)
  cell 19  APRIOR (adduct-pattern prior, LightGBM trained in the run)
  cell 20  UNIQ
  cell 22  NPX (learned natural-product likeness, LightGBM trained in the run)
  cell 23  E180X

Every cell text enters N2 verbatim (constants unchanged). The cells find their inputs by file name under /kaggle/input, so the pinned private snapshots serve them.
Packaging on top of N1b's D1-D10:
  D1'  the integrity table lists exp031-extlib-gnps-full and exp031-fr3to25 (private pinned copies, snapshot_n2.py) and no longer exp029-extlib: with both overlay
       libraries mounted the cells' shortest-path lookups (ext_meta.parquet, ext_mass.parquet) would take the old one
  D9'  the overlay receipt of EXP029 on the new cell (same three anchors), with the new library's expected rows; fails closed as before
  D10' the network receipt reads the new cell's own audit (status 'ran' = its 'applied')
  D11  one receipt for the six added stages (exp031_n2_receipt.json; the final receipt carries it and reports 'degraded' when a stage did not apply). The cells'
       own rule stands: on any error or time-out a stage leaves the list as it was. Nothing fails closed here.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
for _p in ("experiments/exp025/scripts", "experiments/exp030/scripts", "experiments/exp029/scripts"):
    if str(REPO / _p) not in sys.path:
        sys.path.append(str(REPO / _p))      # appended: exp029 and exp030 share some script names, and the importer's own order must stand
import build_a0 as A      # noqa: E402
import build_f0 as B      # noqa: E402
import build_n1 as N1     # noqa: E402

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
SRC = D31 / "verbatim/exp031-v505/source/casmi26-lb-0-505.ipynb"
SRC_SHA = "9c011a3a971cb2da5c978404a14ccf9e6159effa4e17e8280e3767ec0327c10e"
SOURCE = "kozykappa/casmi26-lb-0-505"
SNAPSHOTS = ["exp031-extlib-gnps-full", "exp029-massbank", "exp029-scorer-v80", "exp031-fr3to25"]
SNAP_DIR = {"exp031-extlib-gnps-full": D31 / "snapshots/exp031-extlib-gnps-full", "exp029-massbank": B.D29 / "snapshots/exp029-massbank",
            "exp029-scorer-v80": B.D29 / "snapshots/exp029-scorer-v80", "exp031-fr3to25": D31 / "snapshots/exp031-fr3to25"}
DROP_DATASETS = [f"{A.OWNER}/exp029-extlib"]
ADD_DATASETS = [f"{A.OWNER}/exp031-extlib-gnps-full", f"{A.OWNER}/exp031-fr3to25"]
# Source A: every row of the library has 3 or more positive peaks (198,581; no ext_mass.parquet in this library, so no mass filter). Source B: MassBank as in F0.
EXPECTED_OVERLAY = {"source_a": 198581, "total": 198581 + (324884 - 200724)}
ADDED = (17, 18, 19, 20, 21, 22, 23)        # 21 is the source's markdown cell before NPX
NET_MARK = "def _n1c(work='/kaggle/working', inp='/kaggle/input', LAM=0.35, TAU=0.6):"

NET_TAIL = """
# EXP031 N2 (D10'): the network receipt reads the cell's own audit. The cell's rule stands: on any error, time-out or memory guard the list is left as it was.
EXP030_N1C.update({k: v for k, v in _nnet_audit.items() if k not in ('status', 'exception')})
EXP030_N1C.update({'status': 'ran' if _nnet_audit.get('status') == 'applied' else 'not applied: ' + str(_nnet_audit.get('status')), 'exception': str(_nnet_audit.get('exception', ''))[-600:]})
"""

STAGE_RECEIPT = """# EXP031 N2 (D11): receipt for the six stages the .505 chain adds after the overlay. Each stage keeps its own rule (on any error or time-out the list is
# left as it was); this cell records what each one did, beside the other stage receipts. Nothing here changes submission.csv.
EXP031_N2 = {'source': %(source)r, 'source_notebook_sha256': %(sha)r, 'stages': {}}
for _n2_name, _n2_var, _n2_file in (('p5tail', '_p5_audit', 'p5tail_audit.json'), ('fr3to25', '_f3_audit', 'fr3to25_audit.json'), ('aprior', '_ap_audit', 'aprior_audit.json'),
                                    ('uniq', '_uniq_audit', 'uniq_audit.json'), ('npx', '_npx_audit', 'npx_audit.json'), ('e180x', '_ex_audit', 'e180x_audit.json')):
    _n2_a = globals().get(_n2_var)
    _n2_status = str(_n2_a.get('status')) if isinstance(_n2_a, dict) else 'no audit (skipped by its session guard, or not reached)'
    EXP031_N2['stages'][_n2_name] = {'status': _n2_status, 'applied': _n2_status.startswith('applied'), 'audit_file': (ROOT / _n2_file).is_file(),
                                     'exception': str(_n2_a.get('exception', ''))[-400:] if isinstance(_n2_a, dict) else '',
                                     'seconds': (_n2_a.get('total_s', _n2_a.get('elapsed_s')) if isinstance(_n2_a, dict) else None),
                                     'counts': (_n2_a.get('counts') if isinstance(_n2_a, dict) else None)}
EXP031_N2['not_applied'] = sorted(k for k, v in EXP031_N2['stages'].items() if not v['applied'])
EXP031_N2['submission_sha256'] = _sha256(ROOT / 'submission.csv')
json.dump(EXP031_N2, open(ROOT / 'exp031_n2_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP031 N2 receipt', json.dumps(EXP031_N2, default=str)[:6000], flush=True)
"""

REC_OVERLAY_OLD = "        'overlay': EXP029_OVERLAY_RECEIPT,\n"
REC_OVERLAY_NEW = REC_OVERLAY_OLD + "        'n2': EXP031_N2,   # EXP031 N2 (D11)\n"
REC_STATUS_OLD = "    json.dump(_receipt, open(ROOT / 'exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)\n"
REC_STATUS_NEW = ("    if EXP031_N2['not_applied']:   # EXP031 N2 (D11): a stage that left the list as it was is reported, not fatal (the source's rule)\n"
                  "        _receipt['status'] = ('' if _receipt['status'] == 'ok' else _receipt['status'] + ' | ') + 'degraded: N2 stages not applied: ' + ','.join(EXP031_N2['not_applied'])\n"
                  + REC_STATUS_OLD)


def sha_text(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def source_cells() -> list:
    """The pinned .505 notebook's cell texts; its lineage against N1b's source is checked (cells 0-13 and 16 equal the .488 notebook's code cells)."""
    if A.digest(SRC) != SRC_SHA:
        raise RuntimeError("pinned .505 notebook hash changed")
    cells = json.loads(SRC.read_text())["cells"]
    kinds = [c["cell_type"] for c in cells]
    assert len(cells) == 24 and kinds.count("markdown") == 1 and kinds[21] == "markdown", kinds
    src = [A.src(c) for c in cells]
    assert A.digest(N1.SRC_488) == N1.SRC_488_SHA
    c488 = [A.src(c) for c in json.loads(N1.SRC_488.read_text())["cells"] if c["cell_type"] == "code"]
    same = [i for i in range(17) if src[i] == c488[i]]
    assert len(c488) == 17 and same == list(range(14)) + [16], f"the .505 notebook is not the .488 notebook plus its declared cells: {same}"
    return src


def snapshot_rows() -> list:
    rows = []
    for slug in SNAPSHOTS:
        root = SNAP_DIR[slug]
        man = json.loads((root / "MANIFEST.json").read_text())
        for rel, v in sorted(man["files"].items()):
            rows.append((slug, rel, int(v["bytes"]), v["sha256"]))
        rows.append((slug, "MANIFEST.json", (root / "MANIFEST.json").stat().st_size, A.digest(root / "MANIFEST.json")))
    return rows


def find(cells: list, marker: str) -> int:
    hit = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and marker in A.src(c)]
    if len(hit) != 1:
        raise RuntimeError(f"marker matches {len(hit)} cells: {marker[:70]!r}")
    return hit[0]


def wrap(text: str, what: str) -> str:
    w = A.wrap_cell(text)
    assert w.startswith(f"if not {A.FLAG}:\n"), what
    return w


# Kaggle refuses a notebook whose source is 1 MB or more ("The kernel source must be less than 1 megabytes in size", 2026-11-24 00:01 UTC: N2 is 1.16 MB, N1b 1.00 MB).
# N1b's pinned-sources cell holds the frozen pipeline notebook as plain base64 (544 KB for 408 KB of JSON). N2 stores the same bytes compressed (zlib, base85: 137 KB) and
# rebuilds the same FROZEN_B64 string at run time; materialise_sources() still checks the decoded file against FROZEN_SHA256, so a wrong payload fails closed.
SRC_PLAIN = re.compile(r"^FROZEN_B64 = '([A-Za-z0-9+/=]+)'$", re.M)
SRC_HEAD = "import base64 as _x31_b64, zlib as _x31_zlib   # EXP031 N2: the frozen pipeline notebook, compressed (the notebook source must stay under Kaggle's 1 MB limit)\n"
SRC_COMPACT = re.compile(r"^" + re.escape(SRC_HEAD) + r"FROZEN_B64 = _x31_b64\.b64encode\(_x31_zlib\.decompress\(_x31_b64\.b85decode\('([0-9A-Za-z!#$%&()*+\-;<=>?@^_`{|}~]+)'\)\)\)\.decode\(\)$", re.M)
KAGGLE_SOURCE_LIMIT = 1 << 20


def frozen_of(text: str) -> tuple:
    """(the FROZEN_B64 string a pinned-sources cell defines, the cell text with that definition cut out), for the plain and for the compact form."""
    plain, compact = SRC_PLAIN.findall(text), SRC_COMPACT.findall(text)
    assert len(plain) + len(compact) == 1, "exactly one FROZEN_B64 definition"
    if plain:
        return plain[0], SRC_PLAIN.sub("<FROZEN>", text)
    return base64.b64encode(zlib.decompress(base64.b85decode(compact[0]))).decode(), SRC_COMPACT.sub("<FROZEN>", text)


def same_sources(new: str, base: str) -> bool:
    """The compact cell defines the same FROZEN_B64 as the base's plain cell, and nothing else in the cell differs."""
    return bool(SRC_COMPACT.search(new)) and bool(SRC_PLAIN.search(base)) and frozen_of(new) == frozen_of(base)


def compact_sources(cells: list) -> int:
    """The pinned-sources cell, in place, with the frozen pipeline notebook compressed. Returns its index."""
    i = find(cells, "FROZEN_B64 = '")
    text = A.src(cells[i])
    b64 = SRC_PLAIN.findall(text)
    assert len(b64) == 1 and base64.b64encode(base64.b64decode(b64[0], validate=True)).decode() == b64[0]
    z = base64.b85encode(zlib.compress(base64.b64decode(b64[0]), 9)).decode()
    new = SRC_PLAIN.sub(lambda m: SRC_HEAD + "FROZEN_B64 = _x31_b64.b64encode(_x31_zlib.decompress(_x31_b64.b85decode('" + z + "'))).decode()", text)
    assert same_sources(new, text) and len(new) < len(text) - 300_000
    scope: dict = {}
    exec(SRC_COMPACT.search(new).group(0), scope)          # the two lines exactly as the notebook runs them
    assert scope["FROZEN_B64"] == b64[0]
    cells[i] = A.code_cell(new)
    return i


def kaggle_source_bytes(nb: dict) -> int:
    """The size of the text the Kaggle client sends for a notebook (json.dumps of the notebook with code outputs emptied)."""
    c = json.loads(json.dumps(nb))
    for cell in c["cells"]:
        if cell["cell_type"] == "code":
            cell["outputs"] = []
    return len(json.dumps(c).encode())


def port(cells: list) -> dict:
    """N1b's cells -> N2's, in place. Returns the record (inserted cell indices, replaced cells, hashes)."""
    src = source_cells()
    # --- D1': integrity table -------------------------------------------------------------------------------------------------------------
    i_int = find(cells, "_EXP025_MOUNTS = ")
    assert A.src(cells[i_int]) == A.integrity_cell(A.asset_rows() + B.new_snapshot_rows(), A.SNAPSHOT_SLUGS + B.NEW_SNAPSHOTS), "N1b's integrity cell is not the builder's"
    rows = A.asset_rows() + snapshot_rows()
    cells[i_int] = A.code_cell(A.integrity_cell(rows, A.SNAPSHOT_SLUGS + SNAPSHOTS))
    # --- network stage (source cell 14) + D10' ---------------------------------------------------------------------------------------------
    i_net = find(cells, NET_MARK)
    assert src[14].startswith("_NNET_NOTEBOOK = True\n") and "_nnet_audit = run(" in src[14]
    head = ("EXP030_N1C = {'status': 'not run', 'source': " + repr(SOURCE) + ", 'cell_sha256': " + repr(sha_text(src[14])) + ", 'stage': 'n035net D-L1'}   "
            "# EXP031 N2 (D10'): filled from the cell's own audit below\n")
    cells[i_net] = A.code_cell(wrap(head + src[14].rstrip("\n") + "\n" + NET_TAIL, "network"))
    i_d10 = find(cells, "EXP030 D10: network-stage receipt")
    t = A.src(cells[i_d10])
    assert t.count("submission_pre_n1c.csv") == 2
    cells[i_d10] = A.code_cell(t.replace("submission_pre_n1c.csv", "submission_pre_n035net.csv"))
    # --- overlay (source cell 15) + D9' ------------------------------------------------------------------------------------------------------
    i_ov = find(cells, "EXP029_OVERLAY_COUNTS = {}   # EXP029 D9")
    c15 = src[15]
    assert c15.startswith("# ===== 0.500 APEX OVERLAY") and i_net < i_ov
    c15 = A.replace_once(A.replace_once(A.replace_once(c15, B.OV_A_OLD, B.OV_A_NEW, "overlay source A"), B.OV_B_OLD, B.OV_B_NEW, "overlay source B"), B.OV_E_OLD, B.OV_E_NEW, "overlay errors")
    cells[i_ov] = A.code_cell(wrap(B.OV_HEAD + c15, "overlay"))
    i_chk = find(cells, "EXP029 D9: extlib overlay receipt")
    assert A.src(cells[i_chk]) == A.wrap_cell(B.overlay_check_cell(B.expected_overlay_rows())), "N1b's overlay check is not the builder's"
    chk = A.replace_once(B.overlay_check_cell(EXPECTED_OVERLAY), "'exp029-extlib' not in str(", "'exp031-extlib-gnps-full' not in str(", "overlay check library")
    cells[i_chk] = A.code_cell(wrap(chk, "overlay check"))
    # --- the six added stages, in the source's order, after the layer audit; then D11 ---------------------------------------------------------
    i_aud = find(cells, "What each layer did in this run")
    assert i_aud > i_chk and src[16].startswith("# What each layer did in this run")
    new, fallback = [], []
    for k in ADDED:
        if k == 21:
            new.append(A.md_cell(src[k]))
            continue
        w = wrap(src[k], f"source cell {k}")
        if "exp025_cell" in w.split("\n", 2)[1]:
            fallback.append(k)
        new.append(A.code_cell(w))
    new.append(A.code_cell(wrap(STAGE_RECEIPT % {"source": SOURCE, "sha": SRC_SHA}, "stage receipt")))
    cells[i_aud + 1:i_aud + 1] = new
    inserted = list(range(i_aud + 1, i_aud + 1 + len(new)))
    # --- final receipt ------------------------------------------------------------------------------------------------------------------------
    i_rec = find(cells, "validate the final output, write the machine-readable")
    t = A.replace_once(A.replace_once(A.src(cells[i_rec]), REC_OVERLAY_OLD, REC_OVERLAY_NEW, "receipt n2"), REC_STATUS_OLD, REC_STATUS_NEW, "receipt n2 status")
    cells[i_rec] = A.code_cell(t)
    assert i_rec > inserted[-1]
    left = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "exp029-extlib" in A.src(c)]
    assert not left, f"exp029-extlib is still named in cells {left}"
    for i in [i_net, i_ov] + [j for j in inserted if cells[j]["cell_type"] == "code"]:
        assert A.src(cells[i]).startswith(f"if not {A.FLAG}:\n")
    return {"source": SOURCE, "source_notebook_sha256": SRC_SHA, "snapshots": SNAPSHOTS, "expected_assets": len(rows), "expected_asset_bytes": sum(r[2] for r in rows),
            "overlay_expected": EXPECTED_OVERLAY, "inserted_cells": inserted, "replaced_cells": {"integrity": i_int, "network": i_net, "network_receipt": i_d10, "overlay": i_ov,
                                                                                                "overlay_check": i_chk, "final_receipt": i_rec},
            "source_cell_sha256": {str(k): sha_text(src[k]) for k in (14, 15) + ADDED}, "exec_fallback_source_cells": fallback,
            "network_exec_fallback": "exp025_cell" in A.src(cells[i_net]).split("\n", 2)[1], "overlay_exec_fallback": "exp025_cell" in A.src(cells[i_ov]).split("\n", 2)[1]}
