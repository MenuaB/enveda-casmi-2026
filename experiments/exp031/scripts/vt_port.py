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

Cell 2 (user order of 2026-11-30: use further public finds on the full stack, and keep our own version of each part): the same author's next notebook,
ishankarnick/casmi26-lb-0-512-parent-spectrum-evidence (pulled 2026-11-30). Its last cell is the same tier with three changes: VT_RULE kmax 10 -> 1, a third
re-rank scorer (the pipeline's own v80 bundle, OURS_BUNDLE, at 0.15) and "parent-spectrum evidence" (cfg PS: every tier row has a parent pool structure, file
vt_pid.npy of the new dataset casmi26-vtpid; the query's consensus spectrum against the parent's train spectra by modified cosine, added to the tier's score with
weight 1.0 for the ORDER of the tier's candidates only). The diff of the embedded vt_core.py / vt_runner.py against cell 1 was read as text (untrusted/pub512_ps):
it reads the pool tables, the competition's train.parquet and test.parquet; no network, no file outside the mounted inputs. An own build of cell 2 mounts OUR
parent file (vt_own_pid.py: the same file name in our row order) and never the public one.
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

HEAD = """# EXP031 N2V: the last cell of the public %(tag)s notebook (%(source)s, notebook sha256 %(nb)s, cell sha256 %(cell)s), verbatim below this header%(edit)s.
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


def tier_text(cell: int = 1) -> str:
    """The public notebook's last code cell (the tier), hash-checked. cell 1: the .509 notebook's; cell 2: the .512 notebook's (CELLS)."""
    c = CELLS[cell]
    raw = c["src"].read_bytes()
    if hashlib.sha256(raw).hexdigest() != c["src_sha"]:
        raise RuntimeError("pinned %s notebook hash changed" % c["tag"])
    code = ["".join(c_["source"]) if not isinstance(c_["source"], str) else c_["source"] for c_ in json.loads(raw)["cells"] if c_["cell_type"] == "code"]
    t = code[-1]
    if not t.startswith(MARK) or hashlib.sha256(t.encode()).hexdigest() != c["cell_sha"]:
        raise RuntimeError("the tier cell is not the pinned one")
    return t


LIB_PUBLIC = ("# Its extra inputs are four public datasets mounted by name; this header pins their files by size and sha256 and fails closed. The tier's two datasets\n"
              "# (casmi26-vt0, casmi26-vtlp) are CC-BY-NC-SA-4.0 and ship without build code.")
LIB_OWN = ("# The tier's LIBRARY here is our own build (build_vt_own.py: the one-step derivatives of the pipeline's candidate pool by the pipeline's transform table;\n"
           "# 47,702,392 rows, the same row set as the public casmi26-vt0, receipt manifests/vt_own_v1.json), mounted as %s. Prior: %s.\n"
           "# The two re-rank scorers are the public cell's. This header pins every file by size and sha256 and fails closed.")

# ---- our own library (and priors) in place of casmi26-vt0 / casmi26-vtlp --------------------------------------------------------------------------------------
OWN_FILE = Path(__file__).resolve().parents[1] / "manifests/vt_own_pins.json"   # tier files and priors of our own build: slug, file, bytes, sha256, local copy
BLEND_FILE = Path(__file__).resolve().parents[1] / "manifests/vt_blend_pins.json"   # FRANK only: the public prior blended with ours (vt_blend_prior.py), per-row files in the PUBLIC row order
CFG_OLD = "'W_LP': 0.25, 'LP': 'vt_lp_e1.npy'}"                                  # the one place of the public cell an own build changes (which prior file)


NEURAL_OLD = "'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', 0.125], ['casmi-scorer-x1full/**/final_model.pt', 0.375]]"   # the cell's two re-rank scorers
SCORER_PKG = D31 / "scorer/package"                                             # our own scorers (kit_refit.py): <run>/SOURCE.json + <run>/dataset/
LIB_OWN_SC_OLD = "The two re-rank scorers are the public cell's."
RULE_OLD = "VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"   # the cell's merge rule
RULE_BASE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}


# ---- cell 2: the .512 notebook's tier cell (kmax 1, a third re-rank scorer = the pipeline's own v80 bundle, parent-spectrum evidence) -------------------------
SRC2 = D31 / "untrusted/pub_1130/ishankarnick__casmi26-lb-0-512-parent-spectrum-evidence/casmi26-lb-0-512-parent-spectrum-evidence.ipynb"
SRC2_SHA = "3d2bac049f8087705f44f307518954173e4e9498fdd81a59b73518878f6eed2b"
CELL2_SHA = "f9adc25c470147c56e5c1e6a362e57f63f84762c91e8c6e24fb00672ba0314e2"
SOURCE2 = "ishankarnick/casmi26-lb-0-512-parent-spectrum-evidence"
PID_DATASET = "ishankarnick/casmi26-vtpid"
PID_REL = "casmi26-vtpid/vt_pid.npy"
PID_PIN = (190809696, 'a97aacf97afb7abbc170459d1f754a889da806ea253376d769951e027bb20c78')   # the public parent file as downloaded on 2026-11-30 (vt_public_pins.json)
PS_BASE = {'w': 1.0, 'minm': 4, 'gate': False}
NEURAL2_OLD = ("'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', 0.125], ['casmi-scorer-x1full/**/final_model.pt', 0.375], "
               "[os.path.join(str(globals().get('OURS_BUNDLE', '/missing_ours_bundle')), 'final_model.pt'), 0.15]]")
CFG2_OLD = "'W_LP': 0.25, 'LP': 'vt_lp_e1.npy', 'PS': %r}" % (PS_BASE,)
RULE2_BASE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 1, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}
LIB2_PUBLIC = ("# Its extra inputs are five public datasets mounted by name; this header pins their files by size and sha256 and fails closed. The tier's three datasets\n"
               "# (casmi26-vt0, casmi26-vtlp, casmi26-vtpid) are non-commercial (CC-BY-NC-SA-4.0) and ship without build code. The third re-rank scorer is the\n"
               "# pipeline's own pinned v80 copy (OURS_BUNDLE).")
LIB2_OWN = ("# The tier's LIBRARY here is our own build (build_vt_own.py: the one-step derivatives of the pipeline's candidate pool by the pipeline's transform table;\n"
            "# 47,702,392 rows, the same row set as the public casmi26-vt0, receipt manifests/vt_own_v1.json), mounted as %s. Prior: %s.\n"
            "# Parent of every row (the cell's parent-spectrum evidence): %s.\n"
            "# The re-rank scorers are the public cell's (two public files and the pipeline's own pinned v80 copy). This header pins every file by size and sha256 and fails closed.")
LIB2_OWN_SC_OLD = "The re-rank scorers are the public cell's (two public files and the pipeline's own pinned v80 copy)."
CELLS = {
    1: {"src": SRC, "src_sha": SRC_SHA, "cell_sha": CELL_SHA, "source": SOURCE, "tag": ".509", "datasets": DATASETS, "pins": PINS, "cfg_old": CFG_OLD,
        "neural_old": NEURAL_OLD, "rule_base": RULE_BASE, "lib_public": LIB_PUBLIC, "lib_own": LIB_OWN, "sc_old": LIB_OWN_SC_OLD},
    2: {"src": SRC2, "src_sha": SRC2_SHA, "cell_sha": CELL2_SHA, "source": SOURCE2, "tag": ".512", "datasets": DATASETS + [PID_DATASET],
        "pins": None if PID_PIN is None else {**PINS, PID_REL: PID_PIN}, "cfg_old": CFG2_OLD, "neural_old": NEURAL2_OLD, "rule_base": RULE2_BASE,
        "lib_public": LIB2_PUBLIC, "lib_own": LIB2_OWN, "sc_old": LIB2_OWN_SC_OLD},
}
LICENCE2_FLAG = "casmi26-vt0, casmi26-vtlp and casmi26-vtpid: CC-BY-NC-SA-4.0 (non-commercial; the card of vtpid read on 2026-11-30)"
PUBLIC_TIER_NAMES = ("casmi26-vt0", "casmi26-vtlp", "casmi26-vtpid")   # an own build mounts none of these


# ---- SITE (12-03, our own; not in any public cell): the tier's record of a molecule is re-ordered by the MEASURED spectra of its candidates' parents -----
# before the cell merges it with the pipeline's list (site_tier.py; the transfer rule is site_transfer.py). Both modules go into the cell as text (base64, sha256
# checked in the cell), are written beside the cell's own modules and imported from there. Needs the parent file (cell 2). The block sits after the cell has
# worked out its stratum and before its merge loop, and touches only the molecules the merge will touch. A failure keeps the tier's order in the scoring rerun
# and is loud in a probe build (rule mode 'vnew' / 'vonly'), where a silent no-op would read as the plain probe.
SITE_ANCHOR = "    _probe = VT_RULE.get('mode') in ('vonly', 'vnew') or bool(VT_RULE.get('probe'))   # probe: molecules outside the stratum / not scored count as 'C'\n"
SITE_MODULES = ("site_transfer.py", "site_tier.py")
SITE_OPTIONS = ("min_score", "min_gap", "pos", "top_parents", "tower_n", "budget_s")
SITE_BLOCK = """    # ---- EXP031 SITE (our own addition, not in the public cell): the record's candidates of a molecule with a positive [M+H]+ spectrum are compared with the
    # measured training spectra of their parent structures, transferred onto each candidate (a peak moves only when its fragment holds the changed position);
    # a confident best candidate is promoted inside the record, before the merge below. Modules: site_transfer.py and site_tier.py of our repository.
    _site_cfg = %(cfg)r
    _site_files = %(files)r
    try:
        import importlib.util as _site_iu
        _site_mod = {}
        for _site_n, (_site_sha, _site_b) in _site_files.items():
            _site_t = base64.b64decode(_site_b)
            assert _vt_hl.sha256(_site_t).hexdigest() == _site_sha, 'EXP031 SITE: module hash differs: ' + _site_n
            open(os.path.join(vdir, _site_n), 'wb').write(_site_t)
            _site_s = _site_iu.spec_from_file_location(_site_n[:-3], os.path.join(vdir, _site_n))
            _site_mod[_site_n] = _site_iu.module_from_spec(_site_s); _site_s.loader.exec_module(_site_mod[_site_n])
        _site_left = (8.75 * 3600 - (time.time() - float(globals()['NB_T0'])) - 3600) if globals().get('NB_T0') else _site_cfg['budget_s']
        assert _site_left > 300, 'session clock: SITE skipped'
        _site_rec = _site_mod['exp031_site_tier.py'].apply(R, test, vt, _vt_find('vt_pid.npy'), os.path.join(pool, 'pool_meta.parquet'), os.path.join(comp, 'train.parquet'),
                                                          _site_mod['exp031_site_transfer.py'], dict(_site_cfg, budget_s=min(_site_cfg['budget_s'], _site_left)),
                                                          rule=VT_RULE, tower={str(m): [x for x in str(s).split(';') if x] for m, s in zip(sub.molecule_id, sub.smiles)}, only=strat,
                                                          log=lambda *a: print('[vt]', *a, flush=True))
        _site_rec['status'] = 'applied'
    except Exception as _site_e:
        _site_rec = {'status': 'not applied: the tier order is kept (' + repr(_site_e)[:300] + ')'}
        if not is_rerun or VT_RULE.get('mode') in ('vonly', 'vnew'):
            raise
    _site_rec['cfg'] = _site_cfg
    json.dump(_site_rec, open(os.path.join(work, 'exp031_site_receipt.json'), 'w'), indent=1, default=str)
    print('[vt] EXP031 SITE', json.dumps({k: v for k, v in _site_rec.items() if k != 'details'}, default=str)[:1500], flush=True)
"""

# Probe form 'alone' (12-03; rule mode 'vnew' with 'hi': 1): only the molecules with a promoted row count, every other molecule reads 'C'. With the step's
# thresholds at zero the score is the share of public molecules whose answer is the row our SITE step puts first: the number of right promotions there are to win.
SITE_ALONE = """    # EXP031 SITE, probe form 'alone': only the molecules with a promoted row count; every other molecule reads 'C' in the probe below.
    assert VT_RULE.get('mode') == 'vnew' and _site_rec.get('status') == 'applied', 'EXP031 SITE alone: a probe form'
    strat = set(str(_site_x['molecule']) for _site_x in _site_rec.get('details', []) if _site_x.get('promoted'))
    print('[vt] EXP031 SITE alone:', len(strat), 'molecules count', flush=True)
"""


def site_cfg(opts) -> dict:
    """The SITE step's configuration: site_tier.CFG_BASE with the build's options (SITE_OPTIONS only), in the base's key order."""
    import ast          # the base is read from the module's text: the push gate runs under an interpreter without numpy, which the module imports
    base = None
    for node in ast.parse((Path(__file__).resolve().parent / "site_tier.py").read_text()).body:
        if isinstance(node, ast.Assign) and any(getattr(x, "id", None) == "CFG_BASE" for x in node.targets):
            base = ast.literal_eval(node.value)
    assert isinstance(base, dict), "CFG_BASE not found in site_tier.py"
    opts = dict(opts or {})
    assert set(opts) <= set(SITE_OPTIONS), f"unknown SITE options: {sorted(set(opts) - set(SITE_OPTIONS))}"
    cfg = {k: opts.get(k, v) for k, v in base.items()}
    assert cfg["pos"] in (0, 1, "rank2") and 0.0 <= cfg["min_gap"] <= 1.0 and 0.0 <= cfg["min_score"] <= 1.0 and 1 <= cfg["top_parents"] <= 30 and 0 <= cfg["tower_n"] <= 25 and 60 <= cfg["budget_s"] <= 2400
    return cfg


def site_edit(opts):
    """((anchor, our block + anchor), {'cfg': ..., 'modules': {file: sha256}}) for a build with the SITE step. Option 'alone': True (probe builds) adds the
    lines that make every molecule without a promoted row read 'C'; it is no part of the step's own configuration."""
    import base64
    opts = dict(opts or {}); alone = opts.pop("alone", False)
    assert alone in (False, True)
    here = Path(__file__).resolve().parent
    files, shas = {}, {}
    for n in SITE_MODULES:
        raw = (here / n).read_bytes()
        shas[n] = hashlib.sha256(raw).hexdigest()
        files["exp031_" + n] = (shas[n], base64.b64encode(raw).decode())
    cfg = site_cfg(opts)
    return (SITE_ANCHOR, SITE_BLOCK % {"cfg": cfg, "files": files} + (SITE_ALONE if alone else "") + SITE_ANCHOR), {"cfg": cfg, "modules": shas, **({"alone": True} if alone else {})}


def cell_of(own) -> int:
    """Which public cell a build carries: 1 = the .509 notebook's (the default), 2 = the .512 notebook's (own['cell'] = 2)."""
    return int((own or {}).get("cell", 1))


def is_public(own) -> bool:
    """True: the public library, prior (and parent file) are mounted (own is None, or {'cell': 2, 'public': True}). False: OUR library."""
    return own is None or bool(own.get("public"))


def own_pins() -> dict:
    return json.loads(OWN_FILE.read_text())


def _rule_edit(own, c):
    """own['rule'] -> (sorted rule change, (old line, new line)) or (None, None)"""
    if not (own or {}).get("rule"):
        return None, None
    base = c["rule_base"]; old = "VT_RULE = %r" % base
    assert set(own["rule"]) <= set(base) | {"lo", "hi"} and own["rule"] != {}
    rule = dict(sorted(own["rule"].items()))       # the cell text must not depend on the order the change was written in (the package record stores it sorted)
    r = dict(base); r.update(rule); assert r != base
    return rule, (old, "VT_RULE = %r" % r)



NENS_RUNS = ("k52a", "x52a")                       # our own twins of the cell's two public scorers, in the cell's order (kit_refit.py: the same kit, our seeds, our training runs)


def nens_spec(c, kind):
    """Scorer ensemble (day 27, cell 2): each of the cell's two public scorers keeps half of its weight and our own twin gets the other half (v2-model 0.125 ->
    0.0625 + k52a 0.0625; x1full 0.375 -> 0.1875 + x52a 0.1875); the pipeline's v80 copy stays at 0.15. The runner z-scores every scorer over the molecule's
    candidates before the weighted sum (vt_core.neural_rerank), so the total weight of the neural part is unchanged. -> pins, local files, datasets, the edit."""
    assert kind == "half" and c["neural_old"] == NEURAL2_OLD, "the scorer ensemble is defined for the .512 cell (cell 2), form 'half'"
    pins, local, datasets, names = {}, {}, [], []
    for run in NENS_RUNS:
        src = json.loads((SCORER_PKG / run / "SOURCE.json").read_text()); name = src["slug"].split("/")[1]
        for f, key in (("final_model.pt", "final_model_sha256"), ("config_used.json", "config_used_sha256")):
            q = SCORER_PKG / run / "dataset" / f; pins[name + "/" + f] = (q.stat().st_size, src[key]); local[name + "/" + f] = q
        datasets.append(src["slug"]); names.append(name)
    new = ("'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', 0.0625], ['%s/**/final_model.pt', 0.0625], ['casmi-scorer-x1full/**/final_model.pt', 0.1875], ['%s/**/final_model.pt', 0.1875], "
           "[os.path.join(str(globals().get('OURS_BUNDLE', '/missing_ours_bundle')), 'final_model.pt'), 0.15]]" % tuple(names))
    text = "ensemble: the cell's two public scorers at half weight (0.0625, 0.1875) and our own twins %s, %s at the other halves; the pipeline's v80 copy at 0.15 as in the cell" % NENS_RUNS
    return {"pins": pins, "local": local, "datasets": datasets, "edit": (NEURAL2_OLD, new), "text": text}


def spec(own=None) -> dict:
    """own = None: the public .509 cell on the public datasets (N2V). own = {'cell': 2, 'public': True}: the public .512 cell on the public datasets.
    own = {'lp': KEY}: the cell on OUR library; KEY names a prior of vt_own_pins.json (a per-row file in OUR row order) or is None (no prior: W_LP 0);
    optional 'w': the prior's weight (default the cell's 0.25); optional 'k' (probe builds, rule mode 'vnew'): the number of candidates the step keeps per molecule in its record (the cell's: 50);
    optional 'neural': [[RUN, weight], ...] = our own scorers (scorer/package/RUN) in place of
    the cell's public re-rank scorers. Optional 'rule' (public or own): {key: value} = changes to the cell's merge rule VT_RULE (its own keys only; e.g.
    {'kmax': 1}, or the cell's probe mode {'mode': 'vnew'}: the list becomes the tier's own structures and every molecule outside the stratum counts as 'C').
    With 'cell': 2 on OUR library: 'pid': KEY names OUR parent file (vt_own_pins.json, 'pids'); optional 'ps': the evidence's config (default the cell's
    {'w': 1.0, 'minm': 4, 'gate': False}) or None (evidence off, no parent file).
    With 'cell': 2 on the public library: optional 'ps' = a changed evidence config (the cell's keys; 'gate': True = the evidence stays in the tier's score at
    the merge with the pipeline's answers, where the cell as published uses it for the tier's own order only).
    -> datasets, pins, local files, the cell's config edit(s)."""
    cell = cell_of(own); c = CELLS[cell]
    rule, edit3 = _rule_edit(own, c)
    if is_public(own):
        assert c["pins"] is not None, "the public parent file of cell 2 is not pinned yet (PID_PIN)"
        assert not (set(own or {}) - {"cell", "public", "rule", "ps", "site", "agr", "lpb", "nens"}), "a public build changes nothing but the merge rule, the evidence's config, our SITE step, the public agreement step, the prior file (a blend) and the scorer list (an ensemble with ours)"
        sp = {"datasets": list(c["datasets"]), "pins": dict(c["pins"]), "local": {rel: LOCAL / rel for rel in c["pins"]}, "edit": None, "library": "public casmi26-vt0",
              "prior": "public vt_lp_e1", "local_only": False}
        if edit3:
            sp.update({"edit3": edit3, "rule": rule})
        if (own or {}).get("lpb") is not None:     # FRANK: the public prior blended with ours (vt_blend_prior.py); the public prior file stays mounted and pinned (it is one of the blend's inputs)
            q = json.loads(BLEND_FILE.read_text())["blends"][own["lpb"]]; rel = q["slug"].split("/")[1] + "/" + q["file"]
            assert cell == 2 and q["rows"] == 47702392 and q["row_order"].startswith("public casmi26-vt0") and q["file"] not in ("vt_lp_e1.npy", "vt_lp_g1.npy") and "\n" not in q["note"]
            sp["pins"][rel] = (q["bytes"], q["sha256"]); sp["local"][rel] = D31 / q["local"]; sp["datasets"] = sp["datasets"] + [q["slug"]]
            sp.update({"edit6": ("'LP': 'vt_lp_e1.npy'", "'LP': %r" % q["file"]), "prior": q["note"], "lpb": own["lpb"], "lpb_slug": q["slug"]})
        if (own or {}).get("nens") is not None:    # the cell's public scorers at half weight each + our own twins at the other halves (nens_spec)
            assert cell == 2
            ne = nens_spec(c, own["nens"]); sp["pins"].update(ne["pins"]); sp["local"].update(ne["local"]); sp["datasets"] = sp["datasets"] + ne["datasets"]
            sp.update({"edit7": ne["edit"], "scorers": ne["text"]})
        if "ps" in (own or {}):                    # cell 2: the evidence's config (its own keys; e.g. 'gate': True = the evidence also counts in the merge)
            assert cell == 2 and set(own["ps"]) == set(PS_BASE) and dict(own["ps"]) != PS_BASE, "the evidence's config keeps the cell's keys and differs from the cell's"
            ps = {k: own["ps"][k] for k in PS_BASE}      # the cell's key order (the package record stores the config sorted)
            sp.update({"edit4": ("'PS': %r}" % (PS_BASE,), "'PS': %r}" % (ps,)), "ps": ps})
        if (own or {}).get("site") is not None:    # our SITE step on the public library: its parent file is the cell's own (casmi26-vtpid)
            assert cell == 2, "the SITE step needs the parent file (cell 2)"
            e5, st = site_edit(own["site"]); sp.update({"edit5": e5, "site": st})
            assert not st.get("alone"), "the alone probe form is built on our own library"
        if (own or {}).get("agr") is not None:     # the public analog channel + its agreement with the tier (agr_port.py), appended to the tier cell; FRANK only
            import agr_port as AG
            assert cell == 2 and not edit3, "the agreement step follows the .512 cell with its own merge rule"
            sp["datasets"] = sp["datasets"] + [AG.slug_of(own["agr"])]
            sp["agr"] = {"cfg": AG.cfg_of(own["agr"]), "source": AG.SOURCE, "origin": AG.ORIGIN, "source_notebook_sha256": AG.SRC_SHA, "cells": {k: list(v) for k, v in AG.CELLS.items()},
                         "dataset": AG.slug_of(own["agr"]), "files": {k: list(v) for k, v in AG.files_of(own["agr"]).items()}, **({"probe": AG.probe_of(own["agr"])} if AG.probe_of(own["agr"]) else {}),
                         **({"ranker": AG.ranker_of(own["agr"])} if AG.ranker_of(own["agr"]) else {}), **AG.record_extra(own["agr"])}
            if sp["agr"].get("lib"):                # v2: the channel's library, prebuilt (a pinned private dataset)
                sp["datasets"] = sp["datasets"] + [AG.LIB_SLUG]
            assert not (sp["agr"].get("probe") and sp.get("site")), "a probe of the analog channel carries no other added step"
        return sp
    agr_sp = None
    if own.get("agr") is not None:                 # OWN track: the analog channel + agreement only with OUR ranker (agr_port option ranker); the public ranker file is FRANK only
        import agr_port as AG
        assert AG.ranker_of(own["agr"]) and AG.probe_of(own["agr"]) is None, "on an own build the agreement step runs with our own ranker (the public ranker file is for the FRANK track)"
        assert cell_of(own) == 2 and own.get("site") is None, "the agreement step follows the .512 cell"
        agr_sp = {"cfg": AG.cfg_of(own["agr"]), "source": AG.SOURCE, "origin": AG.ORIGIN, "source_notebook_sha256": AG.SRC_SHA, "cells": {k: list(v) for k, v in AG.CELLS.items()},
                  "dataset": AG.slug_of(own["agr"]), "files": {k: list(v) for k, v in AG.files_of(own["agr"]).items()}, "ranker": AG.ranker_of(own["agr"]), **AG.record_extra(own["agr"])}
        assert agr_sp.get("lib"), "an own build uses the prebuilt library (AGR v2)"
    o = own_pins(); t = o["tier"]; lp = own.get("lp")
    neural = own.get("neural"); edit2 = None; scorers = None; edit7 = None
    if neural is None:
        pins = {rel: tuple(v) for rel, v in PINS.items() if "scorer" in rel}
        local = {rel: LOCAL / rel for rel in pins}; sc_datasets = [d for d in DATASETS if "scorer" in d]
        if own.get("nens") is not None:            # the public scorers stay at half weight and our own twins get the other halves (nens_spec)
            assert cell == 2
            ne = nens_spec(c, own["nens"]); pins.update(ne["pins"]); local.update(ne["local"]); sc_datasets = sc_datasets + ne["datasets"]; edit7, scorers = ne["edit"], ne["text"]
    else:                                          # our own scorers: same kit architecture and file layout as the public two (final_model.pt + config_used.json)
        assert own.get("nens") is None, "the ensemble keeps the public scorers; 'neural' replaces them"
        pins, local, sc_datasets, pats = {}, {}, [], []
        for run, wt in neural:
            src = json.loads((SCORER_PKG / run / "SOURCE.json").read_text()); name = src["slug"].split("/")[1]
            for f, key in (("final_model.pt", "final_model_sha256"), ("config_used.json", "config_used_sha256")):
                q = SCORER_PKG / run / "dataset" / f; pins[name + "/" + f] = (q.stat().st_size, src[key]); local[name + "/" + f] = q
            sc_datasets.append(src["slug"]); pats.append([name + "/**/final_model.pt", float(wt)])
        edit2 = (c["neural_old"], "'NEURAL': %r" % pats); scorers = "ours: " + ", ".join("%s at %r" % (r, float(w_)) for r, w_ in neural)
    for f, (n, h) in t["files"].items():
        rel = t["slug"].split("/")[1] + "/" + f; pins[rel] = (n, h); local[rel] = D31 / t["local"] / f
    datasets = [t["slug"]]; local_only = False
    tail, parent = "}", None                       # cell 2: the evidence's config follows the prior entry on the same line
    if cell == 2:
        ps = own.get("ps", PS_BASE)
        if ps is not None:
            q = o["pids"][own["pid"]]; rel = q["slug"].split("/")[1] + "/" + q["file"]
            assert q["rows"] == t["rows"] and q["row_order"] == t["name"] and q["file"] == "vt_pid.npy", "the parent file must be a per-row vt_pid.npy in OUR row order"
            assert set(ps) == set(PS_BASE), "the evidence's config keeps the cell's keys"
            ps = {k: ps[k] for k in PS_BASE}      # the cell's key order: the text must not depend on the order the config was written in (the package record stores it sorted)
            pins[rel] = (q["bytes"], q["sha256"]); local[rel] = D31 / q["local"]; datasets.append(q["slug"])
            tail = ", 'PS': %r}" % (dict(ps),); parent = q["note"] + ", mounted as " + q["slug"] + ("" if dict(ps) == PS_BASE else "; evidence config %r (the cell's: %r)" % (dict(ps), PS_BASE))
        else:
            parent = "none (the evidence is off)"
    else:
        assert "pid" not in own and "ps" not in own, "the .509 cell has no parent-spectrum evidence"
    k = own.get("k")                               # probe builds only: how many candidates the step keeps per molecule in its record (the cell's own: 50)
    if k is not None:
        assert isinstance(k, int) and 50 < k <= 400 and ((own.get("rule") or {}).get("mode") == "vnew" or own.get("site") is not None), "a deeper record is for a probe build (rule mode 'vnew') or a build with the SITE step"
        tail = ", 'K': %d" % k + tail
    if lp is None:
        edit = (c["cfg_old"], "'W_LP': 0" + tail); prior = "none (W_LP 0)"
    else:
        q = o["priors"][lp]; rel = q["slug"].split("/")[1] + "/" + q["file"]
        assert q["rows"] == t["rows"] and q["row_order"] == t["name"], "a prior must be a per-row file in OUR row order"
        pins[rel] = (q["bytes"], q["sha256"]); local[rel] = D31 / q["local"]; datasets.append(q["slug"]); local_only = bool(q.get("local_only"))
        w = float(own.get("w", 0.25))             # the prior's weight in the reader's score; the public cell's is 0.25 (set for the public prior's scale)
        edit = (c["cfg_old"], "'W_LP': %r, 'LP': %r" % (w, q["file"]) + tail); prior = q["note"] + ("" if w == 0.25 else " at weight %r (the public cell's weight is 0.25)" % w)
    e5 = st = None
    if own.get("site") is not None:                # our SITE step: needs OUR parent file, which cell 2 mounts with its evidence
        assert cell == 2 and own.get("ps", PS_BASE) is not None, "the SITE step needs the parent file (cell 2 with its evidence on)"
        e5, st = site_edit(own["site"])
        assert not st.get("alone") or ((own.get("rule") or {}).get("mode") == "vnew" and own["rule"].get("hi") == 1), "the alone form is a probe: rule mode 'vnew' with 'hi': 1"
    return {"datasets": datasets + sc_datasets + ([agr_sp["dataset"], AG.LIB_SLUG] if agr_sp else []), "pins": pins, "local": local, "edit": edit, "edit2": edit2, "edit3": edit3, "rule": rule, "scorers": scorers,
            "library": "own " + t["name"], "prior": prior,
            "local_only": local_only, "tier_slug": t["slug"], **({"parent": parent} if cell == 2 else {}), **({"edit5": e5, "site": st} if e5 else {}), **({"agr": agr_sp} if agr_sp else {}), **({"edit7": edit7} if edit7 else {})}


def cell_text(wrap, own=None) -> str:
    """The cell as it enters our notebook: header (asset pins), the tier cell (verbatim; an own build changes the prior entry of its config line), tail (receipt);
    `wrap` is build_a0.wrap_cell (the fast-path switch)."""
    cell = cell_of(own); c = CELLS[cell]; pub = is_public(own)
    sp = spec(own); body = tier_text(cell)
    if sp["edit"]:
        assert body.count(sp["edit"][0]) == 1 and not any(x in "".join(sp["pins"]) for x in PUBLIC_TIER_NAMES) and "vtlp" not in "".join(sp["pins"])
        body = body.replace(*sp["edit"])
    e2 = sp.get("edit2")
    if e2:                                         # our own scorers in the cell's NEURAL list; no public scorer file may stay pinned
        assert body.count(e2[0]) == 1 and not any(k.startswith(("casmi-scorer", "casmi26-scorer")) for k in sp["pins"]) and c["lib_own"].count(c["sc_old"]) == 1
        body = body.replace(*e2)
    e3 = sp.get("edit3")
    if e3:                                         # a changed merge rule (one line of the cell)
        assert body.count(e3[0]) == 1
        body = body.replace(*e3)
    e4 = sp.get("edit4")
    if e4:                                         # a public build with a changed evidence config (one entry of the cell's config line)
        assert pub and body.count(e4[0]) == 1
        body = body.replace(*e4)
    e5 = sp.get("edit5")
    if e5:                                         # our SITE step: one block after the runner's result is read, before the merge
        assert body.count(e5[0]) == 1 and "_site_" not in body
        body = body.replace(*e5)
    e6 = sp.get("edit6")
    if e6:                                         # FRANK: a blended prior file in the public row order (one entry of the cell's config line)
        assert pub and body.count(e6[0]) == 1
        body = body.replace(*e6)
    e7 = sp.get("edit7")
    if e7:                                         # scorer ensemble: the cell's scorer list with our own twins added (one entry of the cell's config line)
        assert not e2 and body.count(e7[0]) == 1 and all(any(k.startswith(n) for k in sp["pins"]) for n in ("casmi-scorer-x1full/", "casmi26-scorer-v2-model/", "exp031-scorer-k52a/", "exp031-scorer-x52a/"))
        body = body.replace(*e7)
    if pub:
        lib = c["lib_public"]; extra = ("'rule_change': %r, " % (sp["rule"],) if e3 else "") + ("'evidence_config': %r, " % (sp["ps"],) if e4 else "")
        edit = (" except its merge rule (%s -> %s)" % e3 if e3 else "") + ((" and" if e3 else " except") + " its evidence config (%s -> %s)" % e4 if e4 else "")
        if e6:
            lib += "\n# The prior of this build is a blend: %s; mounted as %s (it holds the public prior: non-commercial, FRANK only)." % (sp["prior"], sp["lpb_slug"])
            extra += "'prior': %r, " % (sp["prior"],)
            edit += (" and" if edit else " except") + " its prior file (%s -> %s)" % e6
        if e7:
            lib += "\n# The re-rank scorers of this build are an %s." % sp["scorers"]
            extra += "'scorers': %r, " % (sp["scorers"],)
            edit += (" and" if edit else " except") + " its scorer list (%s -> %s)" % e7
    else:
        lib = c["lib_own"] % ((sp["tier_slug"], sp["prior"]) + ((sp["parent"],) if cell == 2 else ()))
        extra = "'library': %r, 'prior': %r, " % (sp["library"], sp["prior"]) + ("'scorers': %r, " % sp["scorers"] if e2 else "") + ("'rule_change': %r, " % (sp["rule"],) if e3 else "")
        edit = " except its config line's prior entry (%s -> %s)" % sp["edit"] + (" and scorer list (%s -> %s)" % e2 if e2 else "") + (" and merge rule (%s -> %s)" % e3 if e3 else "")
        if e2:
            lib = lib.replace(c["sc_old"], "The re-rank scorers are our own too (kit_refit.py; %s)." % sp["scorers"])
        if e7:
            assert lib.count(c["sc_old"]) == 1
            lib = lib.replace(c["sc_old"], "The re-rank scorers are an %s." % sp["scorers"]); extra += "'scorers': %r, " % (sp["scorers"],); edit += " and scorer list (%s -> %s)" % e7
    if e5:
        extra += "'site': %r, " % (sp["site"],)
        edit += (" and" if edit else " except") + " our SITE step, one block before the line %r (config %r)" % (SITE_ANCHOR.strip()[:60], sp["site"]["cfg"])
    head = HEAD % {"tag": c["tag"], "source": c["source"], "nb": c["src_sha"], "cell": c["cell_sha"], "pins": dict(sorted(sp["pins"].items())), "extra": extra, "edit": edit, "library": lib}
    agr = ""
    if sp.get("agr"):                              # the public analog channel and its agreement with the tier: plain code after the tier's receipt, in the same cell
        import agr_port as AG
        agr = AG.body_text(own["agr"])
        assert agr.count(AG.MARK) == 1 and AG.MARK not in body and "_ag_" not in body
    return wrap(head + body.rstrip("\n") + "\n" + TAIL + agr)


def local_pins_ok(own=None) -> bool:
    """The local copies the replay roots link are the pinned files (by size; the hashes are in vt_public_pins.json / vt_own_pins.json and checked by the cell)."""
    sp = spec(own)
    for rel, (n, _s) in sp["pins"].items():
        p = sp["local"][rel]
        if not p.is_file() or p.stat().st_size != n:
            return False
    want = CELLS[cell_of(own)]["pins"] if is_public(own) else PINS
    return json.loads((Path(__file__).resolve().parents[1] / "manifests/vt_public_pins.json").read_text()).items() >= {k: list(v) for k, v in want.items()}.items()
