"""EXP031 N2V: the public .509 chain's last cell (its "virtual natural-product tier") on our N2 packaging. User order of 2026-11-28: two submissions with our chain
on the public tier, while our own version of the library is built.

Source (untrusted, read as data, hash-pinned): ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products, pulled 2026-11-27. Against the pinned .505 notebook
(kozykappa/casmi26-lb-0-505, n2_port.py) its code cells differ in four places: cell 3 (a readers' figure removed), cell 7 (three lines that keep the pipeline's scorer
when the tier's two scorers are mounted), cell 15 (drops the NIST-named overlay rows; our builds do the same, NO_NIST_EDITS) and one added last cell, the tier.
Ported here: the last cell, verbatim, under the fast-path switch, between E180X and the stage receipt (the public order: after every other stage); and the cell-7
fix in our own form (SCORER_EDIT: the pipeline's scorer must be the one pinned v80 copy, fail closed).

The cell finds its inputs by name under /kaggle/input: the pipeline's own assets (v3 code and models, the candidate pool, the fold-0 FPNet) and four public datasets
mounted by slug (DATASETS). The header pins those datasets' files by size and sha256 and fails closed. Licence of casmi26-vt0 and casmi26-vtlp: CC-BY-NC-SA-4.0
(non-commercial: flagged in the ledger); they ship without build code. The tier's own rule stands: in the scoring rerun any failure keeps the pipeline's list.
The tail writes exp031_vt_receipt.json (applied or not, lists changed).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
SRC = D31 / "untrusted/pub509_vnp/casmi26-lb-0-509-47-7m-virtual-natural-products.ipynb"
SRC_SHA = "5f2557c2ddd8a134f272ae06f52bc32b9751dfbc4510ebf708950e9cd9814f0e"
CELL_SHA = "1746d97ed1f5768926a813f3b41acd022648486822c26879bb31e37fac2d51ae"
SOURCE = "ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products"
DATASETS = ["ishankarnick/casmi26-vt0", "ishankarnick/casmi26-vtlp", "ishankarnick/casmi-scorer-x1full", "bgunshui/casmi26-scorer-v2-model"]
LOCAL = D31 / "untrusted/vt_public"          # the four datasets as downloaded on 2026-11-28 (data only; the replay roots link them)
# file below /kaggle/input/**/ -> (bytes, sha256), from the download of 2026-11-28 (experiments/exp031/manifests/vt_public_pins.json)
PINS = {
    'casmi-scorer-x1full/config_used.json': (825, '587afcb75c8cda2ca27ed28e404508936c840308cb422761a5ad19e515e523c2'),
    'casmi-scorer-x1full/final_model.pt': (11872818, '67dcec2aafe2020abf4e2d1f8ac489ca5b22c3266cd691a89cb2976f63cd8a15'),
    'casmi26-scorer-v2-model/config_used.json': (836, '5ed9578966792110846b3bf7c11a34d8247fa8e57d168b37124d208924fd9524'),
    'casmi26-scorer-v2-model/final_model.pt': (11872818, 'c08d2101154d057890de088be63834eb622468892a3b842512fdc5a65e02ff46'),
    'casmi26-vt0/vt_mass.npy': (381619264, 'f0ab996ef48e857b67e76653bb661eb70d6e68d337fc2158a38e1367af5fced0'),
    'casmi26-vt0/vt_npar.npy': (95404912, '81c064a6eef24f1d5ddcdcd29c46624c1f21f7e4a4906a6cecb34077438502fa'),
    'casmi26-vt0/vt_off.npy': (381619272, '3cc5ce99218f54ab0e56fce2d53df86af632db594bead0f480f0d5b63a07a395'),
    'casmi26-vt0/vt_pc.npy': (47702520, 'a80ffdcdc8272567c16488351c821b9096a9ab6098f3fe5f8c183a1b8c3e6397'),
    'casmi26-vt0/vt_smiles.npy': (3248720130, '987e60aeb4f49c25c4cdba303765a1cf591922b375aec72fae2712381d29ab1a'),
    'casmi26-vt0/vt_tf_names.json': (636, '8fc2d1f723321e2e7770a3bf7bb93d3fb0573af0f364c170bf5cc046c4b8c386'),
    'casmi26-vt0/vt_tfmask.npy': (381619264, 'ac993eab7b4d53121837327d3570142fbcbfbe90cdace27ad6b6238f81fb54f0'),
    'casmi26-vtlp/vt_lp_e1.npy': (95404912, '3f25f53c76536fcfb8a1d04477c64b134d83bf0f758155f8e4ba9c9ac3ef26a4'),
}
MARK = "# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) ====="

HEAD = """# EXP031 N2V: the last cell of the public .509 notebook (%(source)s, notebook sha256 %(nb)s, cell sha256 %(cell)s), verbatim below this header%(edit)s.
%(library)s
import os, glob as _vt_gl, hashlib as _vt_hl
_vt_t0 = time.time()
EXP031_VT = {'status': 'not run', 'source': %(source)r, 'source_notebook_sha256': %(nb)r, 'cell_sha256': %(cell)r, %(extra)s'assets': {}}
_VT_PINS = %(pins)r
for _vt_rel, (_vt_n, _vt_s) in sorted(_VT_PINS.items()):
    _vt_p = sorted(_vt_gl.glob('/kaggle/input/**/' + _vt_rel, recursive=True), key=len)
    assert _vt_p, 'EXP031 N2V: asset missing: ' + _vt_rel
    assert os.path.getsize(_vt_p[0]) == _vt_n, 'EXP031 N2V: asset size differs: ' + _vt_rel
    _vt_h = _vt_hl.sha256()
    with open(_vt_p[0], 'rb') as _vt_f:
        for _vt_b in iter(lambda: _vt_f.read(1 << 24), b''):
            _vt_h.update(_vt_b)
    assert _vt_h.hexdigest() == _vt_s, 'EXP031 N2V: asset hash differs: ' + _vt_rel
    EXP031_VT['assets'][_vt_rel] = _vt_p[0]
print('EXP031 N2V: %%d pinned assets verified in %%.0f s' %% (len(_VT_PINS), time.time() - _vt_t0), flush=True)
"""

TAIL = """
# EXP031 N2V: receipt of the tier. The cell above keeps the pipeline's list on any failure in the scoring rerun; this records which of the two happened.
_vt_before = ROOT / 'submission_before_vt.csv'
EXP031_VT['applied'] = _vt_before.is_file()
if EXP031_VT['applied']:
    _vt_o = dict(pd.read_csv(_vt_before, dtype=str, keep_default_na=False).values)
    _vt_c = dict(pd.read_csv(ROOT / 'submission.csv', dtype=str, keep_default_na=False).values)
    EXP031_VT.update({'molecules': len(_vt_c), 'same_ids': list(_vt_o) == list(_vt_c), 'lists_changed': sum(_vt_o[m] != _vt_c.get(m) for m in _vt_o),
                      'rank1_changed': sum(_vt_o[m].split(';')[0] != str(_vt_c.get(m, '')).split(';')[0] for m in _vt_o)})
EXP031_VT['status'] = 'applied' if EXP031_VT['applied'] else 'not applied: the pipeline list is kept'
EXP031_VT['seconds'] = round(time.time() - _vt_t0, 1)
json.dump(EXP031_VT, open(ROOT / 'exp031_vt_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP031 VT receipt', json.dumps(EXP031_VT, default=str)[:2000], flush=True)
"""

# The .509 notebook's cell-7 fix, in our form: with the tier's scorers mounted, the pipeline's `_swap_to_ours` would take whichever final_model.pt it finds first.
SCORER_MARK = "def _swap_to_ours(base_bundle):"
SCORER_OLD = "        _src = _hits[0].parent\n"
SCORER_NEW = ("        _hits = [h for h in _hits if 'exp029-scorer-v80' in str(h)]   # EXP031 N2V: the tier's scorers are mounted too; the pipeline keeps its pinned v80 copy\n"
              "        assert len(_hits) == 1, f'EXP031 N2V: expected the one pinned v80 scorer, found {_hits}'\n" + SCORER_OLD)
SCORER_EDIT = (SCORER_MARK, SCORER_OLD, SCORER_NEW)


def tier_text() -> str:
    """The public notebook's last code cell (the tier), hash-checked."""
    raw = SRC.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SRC_SHA:
        raise RuntimeError("pinned .509 notebook hash changed")
    code = ["".join(c["source"]) if not isinstance(c["source"], str) else c["source"] for c in json.loads(raw)["cells"] if c["cell_type"] == "code"]
    t = code[-1]
    if not t.startswith(MARK) or hashlib.sha256(t.encode()).hexdigest() != CELL_SHA:
        raise RuntimeError("the tier cell is not the pinned one")
    return t


LIB_PUBLIC = ("# Its extra inputs are four public datasets mounted by name; this header pins their files by size and sha256 and fails closed. The tier's two datasets\n"
              "# (casmi26-vt0, casmi26-vtlp) are CC-BY-NC-SA-4.0 and ship without build code.")
LIB_OWN = ("# The tier's LIBRARY here is our own build (build_vt_own.py: the one-step derivatives of the pipeline's candidate pool by the pipeline's transform table;\n"
           "# 47,702,392 rows, the same row set as the public casmi26-vt0, receipt manifests/vt_own_v1.json), mounted as %s. Prior: %s.\n"
           "# The two re-rank scorers are the public cell's. This header pins every file by size and sha256 and fails closed.")

# ---- our own library (and priors) in place of casmi26-vt0 / casmi26-vtlp --------------------------------------------------------------------------------------
OWN_FILE = Path(__file__).resolve().parents[1] / "manifests/vt_own_pins.json"   # tier files and priors of our own build: slug, file, bytes, sha256, local copy
CFG_OLD = "'W_LP': 0.25, 'LP': 'vt_lp_e1.npy'}"                                  # the one place of the public cell an own build changes (which prior file)


NEURAL_OLD = "'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', 0.125], ['casmi-scorer-x1full/**/final_model.pt', 0.375]]"   # the cell's two re-rank scorers
SCORER_PKG = D31 / "scorer/package"                                             # our own scorers (kit_refit.py): <run>/SOURCE.json + <run>/dataset/
LIB_OWN_SC_OLD = "The two re-rank scorers are the public cell's."
RULE_OLD = "VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"   # the cell's merge rule
RULE_BASE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}


def own_pins() -> dict:
    return json.loads(OWN_FILE.read_text())


def spec(own=None) -> dict:
    """own = None: the public cell on the public datasets (N2V). own = {'lp': KEY}: the same cell on OUR library; KEY names a prior of vt_own_pins.json
    (a per-row file in OUR row order) or is None (no prior: W_LP 0); optional 'w': the prior's weight (default the cell's 0.25); optional
    'neural': [[RUN, weight], ...] = our own scorers (scorer/package/RUN) in place of the cell's two public re-rank scorers.
    Optional 'rule': {key: value} = changes to the cell's merge rule VT_RULE (its own keys only; e.g. {'kmax': 1}, or the cell's probe mode
    {'mode': 'vnew'}: the list becomes the tier's own structures and every molecule outside the stratum counts as 'C').
    -> datasets, pins, local files, the cell's config edit(s)."""
    if own is None:
        return {"datasets": list(DATASETS), "pins": dict(PINS), "local": {rel: LOCAL / rel for rel in PINS}, "edit": None, "library": "public casmi26-vt0", "prior": "public vt_lp_e1",
                "local_only": False}
    o = own_pins(); t = o["tier"]; lp = own.get("lp")
    neural = own.get("neural"); edit2 = None; scorers = None
    if neural is None:
        pins = {rel: tuple(v) for rel, v in PINS.items() if "scorer" in rel}
        local = {rel: LOCAL / rel for rel in pins}; sc_datasets = [d for d in DATASETS if "scorer" in d]
    else:                                          # our own scorers: same kit architecture and file layout as the public two (final_model.pt + config_used.json)
        pins, local, sc_datasets, pats = {}, {}, [], []
        for run, wt in neural:
            src = json.loads((SCORER_PKG / run / "SOURCE.json").read_text()); name = src["slug"].split("/")[1]
            for f, key in (("final_model.pt", "final_model_sha256"), ("config_used.json", "config_used_sha256")):
                q = SCORER_PKG / run / "dataset" / f; pins[name + "/" + f] = (q.stat().st_size, src[key]); local[name + "/" + f] = q
            sc_datasets.append(src["slug"]); pats.append([name + "/**/final_model.pt", float(wt)])
        edit2 = (NEURAL_OLD, "'NEURAL': %r" % pats); scorers = "ours: " + ", ".join("%s at %r" % (r, float(w_)) for r, w_ in neural)
    for f, (n, h) in t["files"].items():
        rel = t["slug"].split("/")[1] + "/" + f; pins[rel] = (n, h); local[rel] = D31 / t["local"] / f
    datasets = [t["slug"]]; local_only = False
    if lp is None:
        edit = (CFG_OLD, "'W_LP': 0}"); prior = "none (W_LP 0)"
    else:
        q = o["priors"][lp]; rel = q["slug"].split("/")[1] + "/" + q["file"]
        assert q["rows"] == t["rows"] and q["row_order"] == t["name"], "a prior must be a per-row file in OUR row order"
        pins[rel] = (q["bytes"], q["sha256"]); local[rel] = D31 / q["local"]; datasets.append(q["slug"]); local_only = bool(q.get("local_only"))
        w = float(own.get("w", 0.25))             # the prior's weight in the reader's score; the public cell's is 0.25 (set for the public prior's scale)
        edit = (CFG_OLD, "'W_LP': %r, 'LP': %r}" % (w, q["file"])); prior = q["note"] + ("" if w == 0.25 else " at weight %r (the public cell's weight is 0.25)" % w)
    edit3 = rule = None
    if own.get("rule"):
        assert RULE_OLD == "VT_RULE = %r" % RULE_BASE and set(own["rule"]) <= set(RULE_BASE) | {"lo", "hi"} and own["rule"] != {}
        rule = dict(sorted(own["rule"].items()))   # the cell text must not depend on the order the change was written in (the package record stores it sorted)
        r = dict(RULE_BASE); r.update(rule); assert r != RULE_BASE
        edit3 = (RULE_OLD, "VT_RULE = %r" % r)
    return {"datasets": datasets + sc_datasets, "pins": pins, "local": local, "edit": edit, "edit2": edit2, "edit3": edit3, "rule": rule, "scorers": scorers, "library": "own " + t["name"], "prior": prior,
            "local_only": local_only, "tier_slug": t["slug"]}


def cell_text(wrap, own=None) -> str:
    """The cell as it enters our notebook: header (asset pins), the tier cell (verbatim; an own build changes the prior entry of its config line), tail (receipt);
    `wrap` is build_a0.wrap_cell (the fast-path switch)."""
    sp = spec(own); body = tier_text()
    if sp["edit"]:
        assert body.count(sp["edit"][0]) == 1 and "casmi26-vt0" not in "".join(sp["pins"]) and "vtlp" not in "".join(sp["pins"])
        body = body.replace(*sp["edit"])
    e2 = sp.get("edit2")
    if e2:                                         # our own scorers in the cell's NEURAL list; no public scorer file may stay pinned
        assert body.count(e2[0]) == 1 and not any(k.startswith(("casmi-scorer", "casmi26-scorer")) for k in sp["pins"]) and LIB_OWN.count(LIB_OWN_SC_OLD) == 1
        body = body.replace(*e2)
    e3 = sp.get("edit3")
    if e3:                                         # a changed merge rule (one line of the cell)
        assert body.count(e3[0]) == 1
        body = body.replace(*e3)
    lib = LIB_PUBLIC if own is None else LIB_OWN % (sp["tier_slug"], sp["prior"])
    head = HEAD % {"source": SOURCE, "nb": SRC_SHA, "cell": CELL_SHA, "pins": dict(sorted(sp["pins"].items())),
                   "extra": "" if own is None else "'library': %r, 'prior': %r, " % (sp["library"], sp["prior"]) + ("'scorers': %r, " % sp["scorers"] if e2 else "") + ("'rule_change': %r, " % (sp["rule"],) if e3 else ""),
                   "edit": "" if not sp["edit"] else " except its config line's prior entry (%s -> %s)" % sp["edit"] + (" and scorer list (%s -> %s)" % e2 if e2 else "") + (" and merge rule (%s -> %s)" % e3 if e3 else ""),
                   "library": lib if not e2 else lib.replace(LIB_OWN_SC_OLD, "The re-rank scorers are our own too (kit_refit.py; %s)." % sp["scorers"])}
    return wrap(head + body.rstrip("\n") + "\n" + TAIL)


def local_pins_ok(own=None) -> bool:
    """The local copies the replay roots link are the pinned files (by size; the hashes are in vt_public_pins.json / vt_own_pins.json and checked by the cell)."""
    sp = spec(own)
    for rel, (n, _s) in sp["pins"].items():
        p = sp["local"][rel]
        if not p.is_file() or p.stat().st_size != n:
            return False
    return json.loads((Path(__file__).resolve().parents[1] / "manifests/vt_public_pins.json").read_text()).items() >= {k: list(v) for k, v in PINS.items()}.items()
