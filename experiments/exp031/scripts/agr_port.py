"""EXP031 AGR: the public analog channel and its agreement with the virtual tier (user order of 2026-11-30: use further public finds on the full stack; FRANK only).

Rule source (untrusted, read as text, hash-pinned): kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl, pulled 2026-12-03 (the same three cells, byte for byte, are in
mizeroluckygall/casmi26-v66ag-analog-channel, koushikrudra/lb-0-519-casmi-overlay-of-baseline and banany338/casmi26-v66ag-explained-public-inputs-only; their origin
is josepedrosolano/casmi26-v66ag, whose analog files were a private dataset until they were republished inside these notebooks).
  cell 31  five files (analog_core.py, analog_gen.py, frag_rescore.py, analog_fpnet.py, analog_ranker3.txt), packed in the cell with their sha256
  cell 32  the ANALOG CHANNEL: for a test molecule, training spectra (enveda-180 left out) whose precursor differs by one or two of 36 biotransformations and
           that match under a modified cosine (>= .5, >= 4 peaks, the best 8 structures); the edit is applied to the neighbour at every valid site and the
           products are ranked by a LightGBM ranker (19 features; 4 of them from the chain's own fingerprint networks). Mode 'dump': it only writes
           analog_cands.json (200 keys per molecule); no analog enters a list
  cell 34  the AGREEMENT: a tier candidate the channel also proposes gets s += 0.5 * (1 + clip(pred, -3, 3) / 3) (pred >= -1) and the tier's merge is redone
           with the tier's own rule; molecules with a direct library match (cosine >= .80) and molecules whose list is not exactly the tier's merge are skipped
Public evidence (banany338's notebook text, one reading): a fork that silently skipped the two cells read .512, the chain with them .517.

What is ours: the five files as a pinned PRIVATE dataset (the packed cell is 498 KB and our notebook has no room for it), a hash check of each file, the list of
molecules whose list the tier changed (the agreement can touch no other, so the channel runs for those only), a session budget, a receipt
(exp031_agr_receipt.json) and fail-closed handling. Declared edits of the two public cells: EDITS_ANALOG / EDITS_AGREE below. The text goes into the tier cell,
after its receipt (vt_port option 'agr'), so the cell order of the notebook is unchanged.

Licence / provenance flags: no licence is stated for the analog code or the ranker; the ranker's training data is described only by a code comment ("trained on
held-out library molecules"), so its provenance is unverified. The channel reads the competition's train.parquet (no NIST-named source library is in it: checked
2026-12-03, eleven `ingest_lib` values) and the chain's own fingerprint networks.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
SRC = D31 / "public_1203/kozykappa__casmi26-lb-0-520-v66ag-overlay-ice-gl/casmi26-lb-0-520-v66ag-overlay-ice-gl.ipynb"
SRC_SHA = "f7c0e515faacfb752ad1adc488e42614086b25a911372a509b36d4cf83810afe"
SOURCE = "kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl"
ORIGIN = "josepedrosolano/casmi26-v66ag"
CELLS = {"files": (31, "96b53fc4ffcaee7aeec6caed2d7f0fdf6bfccc538c5e453dfadba0179968e3f2"), "analog": (32, "c836071d45aabf0e70f9a9fcf813a6713c232badf6f80b8f76c243fb42a9f9e1"),
         "agree": (34, "6eec51a75b76a6831616cb18d3e6f33dc00428b2270b39eb8fcb20c6e25c5c88")}
SLUG = "menoobedrosian/exp031-analog-v66ag"
NAME = SLUG.split("/")[1]
LOCAL = D31 / "agr/dataset"
FILES = {"analog_core.py": (11166, "ea75f345732cf410375297706ce54bf1206b7472360af5e9f42347bf02a52f0c"),
         "analog_fpnet.py": (3771, "113f310d7c9e85258eaab6ae92515de664792decb7b0d730f8d43bdcf5d4b420"),
         "analog_gen.py": (12113, "32b323a033f12aec7dff5c04e05927077efa261d617b3ff066e264b6791385d9"),
         "analog_ranker3.txt": (1057693, "83ee5eab12497add3d8c1e31761c5a2c5d704729331f32d5f171bcaf6ce87ee0"),
         "frag_rescore.py": (12857, "eeacdcf0afb173a8b438054d93c30f061df7c9c69d1ae32db3530b2916f2e6a7")}
# the chain's own files the channel's fingerprint features read (found by the public cell under /kaggle/input; already mounted by every N2 build)
CHAIN_FILES = ("casmi26-v3-models/code/casmi/fpnet.py", "casmi26-v3-models/fpnet_0.pt", "casmi26-v3-models/fpnet_1.pt", "fpnet_fold0.pt", "casmi26-v2-pool/fp_bits.npy")
MARK = "# ===== EXP031 AGR: the public analog channel and its agreement with the tier ====="
SUPPORT_MARK = "\n\n# ===== ENGINE-SUPPORT RULE (own): a final leader no engine ranked first yields to the main engine's leader =====\n"
# budget_s: the channel's own time (the agreement takes seconds); a molecule it does not reach keeps its list. session_limit_s: the notebook's clock (NB_T0)
# after which the channel does not start: the documentation step and the forward re-rank follow it and end by their own clocks (8.45 h for the last runner).
CFG_BASE = {"w": 0.5, "budget_s": 1500.0, "session_limit_s": 25800.0}
OPTIONS = ("w", "budget_s", "scope")
# scope 'all' (12-03 18:20 UTC, after reading the public cell again): the public notebook runs the channel for EVERY molecule, and its agreement cell acts wherever the
# current list equals the tier's merge. That can include a list the merge left as it was inside the tier's stratum (a tier candidate below the margin can enter
# once it has the bonus). The first form of this port ran the channel only where the tier had changed the list. Measured on the replay (job 417354): the 22 molecules
# the first form skips are all outside the tier's stratum, where the agreement does not act ('outside' 8 of the 8 that have channel candidates), so the two forms
# give the same lists there; they can differ only on an in-stratum molecule whose list the merge does not change. With the option the channel's scope is the
# public notebook's (about twice the channel time); a build without the option keeps its text byte for byte.
SCOPES = ("all",)
ALL_HEAD = '''if _ag_go:
    _AGR_ONLY = {str(m) for m in _ag_c}      # EXP031 scope 'all': the channel runs for every molecule, as in the public notebook
'''
# Probe form (option 'probe': 'top1new'; not a candidate for a pick): the channel runs for EVERY molecule, no agreement follows, and the list becomes the
# channel's best structure that the list after the tier does not hold, alone ('C' for every other molecule). Its score is the share of public molecules whose
# answer is that structure: what any use of the channel's first proposal could win. A failure is loud (a kept list would read as a score).
PROBES = ("top1new",)

# Declared edits of the public analog cell (everything else verbatim, up to its ENGINE-SUPPORT section, which the source switches off and we leave out):
EDITS_ANALOG = (
    # the switch follows our checks (pins, tier acted, session clock)
    ("ANALOG_ON = True\n", "ANALOG_ON = bool(globals().get('_ag_go'))      # EXP031: on only when our checks above passed\n"),
    # only the molecules whose list the tier changed: the agreement cell touches no other (in mode 'dump' the channel changes no list)
    ("    test = pd.read_parquet(COMP / 'test.parquet')\n",
     "    sub = sub[sub.molecule_id.astype(str).isin(_AGR_ONLY)]      # EXP031: only the molecules whose list the tier changed\n"
     "    test = pd.read_parquet(COMP / 'test.parquet')\n"),
    # a molecule with a direct library match is skipped by the agreement cell (same threshold): its neighbours are not searched; and the session budget
    ("            dm, _ = ac.direct_match(lib, q)\n            nb = ac.neighbours(lib, q)\n",
     "            dm, _ = ac.direct_match(lib, q)\n"
     "            if dm >= ANALOG_DIRECT_TAU or time.time() - t0 > _AGR_BUDGET_S:      # EXP031: the agreement keeps this molecule's list (direct match; or our budget is used up)\n"
     "                audit['direct' if dm >= ANALOG_DIRECT_TAU else 'budget'] += 1\n"
     "                dumped[mid] = dict(direct=float(max(dm, ANALOG_DIRECT_TAU)), cands={})\n"
     "                new.append(smis)\n"
     "                continue\n"
     "            nb = ac.neighbours(lib, q)\n"),
    # the channel's own counts go into our receipt
    ("        print(f'[analog] dumped candidates for {len(dumped)} molecules in {time.time() - t0:.0f}s')\n",
     "        print(f'[analog] dumped candidates for {len(dumped)} molecules in {time.time() - t0:.0f}s')\n"
     "        globals()['_ag_audit'] = dict(audit, rows=len(rows), seconds=round(time.time() - t0, 1), library_spectra=int(len(lib.prec)), logits=len(logits))\n"),
)
EDITS_AGREE = (
    ("AGREE_ON = True\n", "AGREE_ON = bool(globals().get('_ag_go'))      # EXP031: on only when our checks above passed\n"),
    ("AGREE_W = 0.5\n", "AGREE_W = %(w)r\n"),
    ("    print('[agree]', dict(audit), flush=True)\n", "    print('[agree]', dict(audit), flush=True)\n    globals()['_ag_agree'] = dict(audit)\n"),
)

EDITS_ANALOG_PROBE = (
    ("                dumped[mid] = dict(direct=float(dm), cands={k: float(p) for k, p in zip(top.ik14, top.pred)})\n",
     "                dumped[mid] = dict(direct=float(dm), cands={k: float(p) for k, p in zip(top.ik14, top.pred)})\n"
     "                dumped[mid]['top'] = [[str(k), str(s), float(p)] for k, s, p in zip(top.ik14[:25], top.smiles[:25], top.pred[:25])]      # EXP031 probe: the first candidates' structures\n"),
)
EDITS_AGREE_PROBE = (
    ("AGREE_ON = True\n", "AGREE_ON = False      # EXP031 probe: no agreement; the probe below replaces the list\n"),
)
PROBE_HEAD = '''if _ag_go:
    _AGR_ONLY = {str(m) for m in _ag_c}      # EXP031 probe: the channel runs for every molecule
'''
PROBE_TAIL = '''

# ----- ours: PROBE 'top1new' (not a candidate for a pick): the channel's best structure that the list does not hold, alone; 'C' for every other molecule -----
EXP031_AGR['probe'] = 'top1new'
try:
    assert _ag_go, EXP031_AGR['status']
    _ag_audit = globals().get('_ag_audit')      # set by the channel's cell when it finishes
    assert isinstance(_ag_audit, dict), 'EXP031 AGR: the channel did not finish'
    assert ANALOG_MODE == 'dump' and not AGREE_ON and not _ag_audit.get('budget') and not _ag_audit.get('error'), 'EXP031 AGR probe: the channel did not reach every molecule'
    _ag_a = json.load(open(Path(ROOT) / 'analog_cands.json', encoding='utf-8'))
    import analog_core as _ag_ac      # the pinned module, from the folder the public function put on the path
    _ag_new, _ag_kept = [], {}
    for _ag_m, _ag_l in _ag_c.items():
        _ag_v, _ag_pick = _ag_a.get(str(_ag_m)), None
        if _ag_v and _ag_v.get('top') and _ag_v['direct'] < ANALOG_DIRECT_TAU:
            _ag_have = {_ag_ac.ik14(s) for s in _ag_l.split(';')[:25] if s}
            _ag_pick = next(((i, t) for i, t in enumerate(_ag_v['top']) if t[0] not in _ag_have), None)
        if _ag_pick is not None:
            assert _ag_pick[1][1] and ';' not in _ag_pick[1][1]
            _ag_kept[str(_ag_m)] = {'key': _ag_pick[1][0], 'pred': round(float(_ag_pick[1][2]), 4), 'place': _ag_pick[0] + 1}
            _ag_new.append(_ag_pick[1][1])
        else:
            _ag_new.append('C')
    pd.DataFrame({'molecule_id': list(_ag_c), 'smiles': list(_ag_c.values())}).to_csv(Path(ROOT) / 'submission_before_agr_probe.csv', index=False)
    pd.DataFrame({'molecule_id': list(_ag_c), 'smiles': _ag_new}).to_csv(Path(ROOT) / 'submission.csv.agr_tmp', index=False)
    os.replace(Path(ROOT) / 'submission.csv.agr_tmp', Path(ROOT) / 'submission.csv')
    EXP031_AGR.update({'channel': _ag_audit, 'channel_molecules': len(_ag_a), 'with_candidates': sum(1 for v in _ag_a.values() if v['cands']),
                       'direct': sum(1 for v in _ag_a.values() if v['direct'] >= ANALOG_DIRECT_TAU), 'kept': _ag_kept, 'status': 'applied'})
finally:
    EXP031_AGR['seconds'] = round(time.time() - _ag_t0, 1)
    json.dump(EXP031_AGR, open(Path(ROOT) / 'exp031_agr_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
    print('EXP031 AGR receipt', json.dumps(EXP031_AGR, default=str)[:2000], flush=True)
'''

HEAD = '''

# ===== EXP031 AGR: the public analog channel and its agreement with the tier =====
# Cells %(i_analog)d and %(i_agree)d of the public notebook %(source)s (notebook sha256 %(nb)s; cell sha256
# %(c_analog)s and %(c_agree)s; origin %(origin)s), verbatim except the edits marked 'EXP031'; the channel's five
# files are a pinned private copy of the ones packed in that notebook's cell %(i_files)d (same sha256). Ours: the checks before, the receipt after. Any error keeps the list.
_ag_t0 = time.time()
EXP031_AGR = {'status': 'not run', 'cfg': %(cfg)r, 'rule_source': %(source)r, 'analog_cell_sha256': %(c_analog)r, 'agree_cell_sha256': %(c_agree)r}
_ag_go = False
try:
    import hashlib as _ag_hl
    _ag_dirs = sorted({str(p.parent) for p in Path(INPUT).rglob('analog_ranker3.txt')})
    assert len(_ag_dirs) == 1, 'EXP031 AGR: the analog files were found %%d times' %% len(_ag_dirs)
    _v66ag_input = Path(_ag_dirs[0])
    assert sorted(p.name for p in _v66ag_input.iterdir() if p.is_file()) == sorted(%(files)r), 'EXP031 AGR: unexpected file set'
    for _ag_n, (_ag_size, _ag_sha) in sorted(%(files)r.items()):
        if _ag_hl.sha256((_v66ag_input / _ag_n).read_bytes()).hexdigest() != _ag_sha:
            raise RuntimeError('EXP031 AGR: hash differs for ' + _ag_n)
    assert (Path(ROOT) / 'submission_before_vt.csv').is_file() and (Path(ROOT) / 'vt_lists.json').is_file(), 'EXP031 AGR: the tier did not act'
    _ag_b = dict(pd.read_csv(Path(ROOT) / 'submission_before_vt.csv', dtype=str, keep_default_na=False).values)
    _ag_c = dict(pd.read_csv(Path(ROOT) / 'submission.csv', dtype=str, keep_default_na=False).values)
    assert list(_ag_b) == list(_ag_c) and len(_ag_c) > 0
    _AGR_ONLY = {str(m) for m in _ag_c if _ag_b[m] != _ag_c[m]}
    _AGR_BUDGET_S = float(EXP031_AGR['cfg']['budget_s'])
    EXP031_AGR.update({'molecules': len(_ag_c), 'tier_changed': len(_AGR_ONLY), 'session_h_at_start': round((time.time() - NB_T0) / 3600, 2)})
    if (time.time() - NB_T0) > EXP031_AGR['cfg']['session_limit_s']:
        raise RuntimeError('EXP031 AGR: session clock')
    for _ag_f in ('analog_cands.json', 'submission_before_agree.csv'):      # nothing of an earlier pass may be read as this one's
        if (Path(ROOT) / _ag_f).exists():
            os.remove(Path(ROOT) / _ag_f)
    globals().pop('_ag_audit', None); globals().pop('_ag_agree', None)
    _ag_go = True
except Exception as _ag_e:
    EXP031_AGR['status'] = 'not applied: the list is kept (' + repr(_ag_e)[:400] + ')'

# ----- public cell %(i_analog)d (the channel; mode 'dump') -----
'''

MID = '''

# ----- public cell %(i_agree)d (the agreement) -----
'''

TAIL = '''

# ----- ours: the receipt -----
try:
    if _ag_go:
        assert ANALOG_MODE == 'dump' and ANALOG_DIRECT_TAU == AGREE_DIRECT_TAU and not AGREE_TOWER and not AGREE_VARIANTS
        _ag_audit, _ag_agree = globals().get('_ag_audit'), globals().get('_ag_agree')      # set by the two cells above when they finish
        assert isinstance(_ag_audit, dict), 'EXP031 AGR: the channel did not finish'
        assert isinstance(_ag_agree, dict) and (Path(ROOT) / 'submission_before_agree.csv').is_file(), 'EXP031 AGR: the agreement did not finish'
        _ag_a = json.load(open(Path(ROOT) / 'analog_cands.json', encoding='utf-8'))
        _ag_x = pd.read_csv(Path(ROOT) / 'submission_before_agree.csv', dtype=str, keep_default_na=False)
        _ag_y = pd.read_csv(Path(ROOT) / 'submission.csv', dtype=str, keep_default_na=False)
        assert list(_ag_y.columns) == ['molecule_id', 'smiles'] and list(_ag_x.molecule_id) == list(_ag_y.molecule_id) == list(_ag_c)
        assert list(_ag_x.smiles) == list(_ag_c.values()), 'EXP031 AGR: the list changed between the tier and the agreement'
        _ag_n = {'changed': 0, 'rank1': 0, 'rank2': 0}
        for _ag_m, _ag_p, _ag_q in zip(_ag_x.molecule_id, _ag_x.smiles, _ag_y.smiles):
            _ag_lp, _ag_lq = _ag_p.split(';'), _ag_q.split(';')
            assert 1 <= len(_ag_lq) <= 25 and all(_ag_lq) and (_ag_lp == _ag_lq or str(_ag_m) in _AGR_ONLY), 'EXP031 AGR: an unexpected list'
            _ag_n['changed'] += int(_ag_lp != _ag_lq); _ag_n['rank1'] += int(_ag_lp[0] != _ag_lq[0]); _ag_n['rank2'] += int(_ag_lp[:2] != _ag_lq[:2])
        assert _ag_n['changed'] == _ag_agree.get('changed', 0)
        EXP031_AGR.update({'channel': _ag_audit, 'channel_molecules': len(_ag_a), 'with_candidates': sum(1 for v in _ag_a.values() if v['cands']),
                           'agreement': _ag_agree, 'lists': _ag_n, 'status': 'applied'})
except Exception as _ag_e:
    try:        # the agreement writes the list in one step; if anything failed after it, the list from before it goes back
        _ag_bk = Path(ROOT) / 'submission_before_agree.csv'
        if _ag_bk.is_file() and _ag_bk.read_bytes() != (Path(ROOT) / 'submission.csv').read_bytes():
            os.replace(_ag_bk, Path(ROOT) / 'submission.csv')
    except Exception as _ag_e2:
        EXP031_AGR['restore_error'] = repr(_ag_e2)[:200]
    EXP031_AGR['status'] = 'not applied: the list is kept (' + repr(_ag_e)[:400] + ')'
EXP031_AGR['seconds'] = round(time.time() - _ag_t0, 1)
json.dump(EXP031_AGR, open(Path(ROOT) / 'exp031_agr_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP031 AGR receipt', json.dumps(EXP031_AGR, default=str)[:2000], flush=True)
'''


def source_cells() -> dict:
    """The three public cells, hash-checked. Read as data."""
    raw = SRC.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SRC_SHA:
        raise RuntimeError("pinned analog-channel notebook hash changed")
    cells = json.loads(raw)["cells"]
    out = {}
    for k, (i, sha) in CELLS.items():
        text = "".join(cells[i]["source"])
        if hashlib.sha256(text.encode()).hexdigest() != sha:
            raise RuntimeError(f"pinned analog-channel cell hash changed: {k}")
        out[k] = text
    return out


def _edited(text: str, edits, fmt=None) -> str:
    for old, new in edits:
        assert text.count(old) == 1, f"edit anchor not found exactly once: {old[:60]!r}"
        text = text.replace(old, new % fmt if fmt and "%(" in new else new)
    return text


def cfg_of(opts=None) -> dict:
    """The step's configuration: CFG_BASE with the variant's options (OPTIONS only)."""
    opts = dict(opts or {})
    opts.pop("probe", None)                                    # the probe form: see probe_of
    assert set(opts) <= set(OPTIONS), f"unknown AGR options: {sorted(set(opts) - set(OPTIONS))}"
    cfg = {k: opts.get(k, v) for k, v in CFG_BASE.items()}
    assert 0.0 < float(cfg["w"]) <= 2.0 and 120.0 <= float(cfg["budget_s"]) <= 2400.0
    if "scope" in opts:                                        # the key exists only in a build that asks for it (the plain form's record is unchanged)
        assert opts["scope"] in SCOPES, f"unknown AGR scope: {opts['scope']!r}"
        cfg["scope"] = opts["scope"]
    return cfg


def probe_of(opts=None):
    """None (a candidate build) or the name of the probe form."""
    pb = dict(opts or {}).get("probe")
    assert pb is None or pb in PROBES, f"unknown AGR probe form: {pb!r}"
    return pb


def body_text(opts=None) -> str:
    """Our checks, the two public cells with the declared edits, our receipt: plain code for the end of the tier cell."""
    cfg, probe = cfg_of(opts), probe_of(opts)
    src = source_cells()
    # the files cell is the public notebook's own packing of the five files: the same names and hashes as our pinned copy
    assert all(src["files"].count("'%s': ('%s'," % (n, h)) == 1 for n, (_s, h) in FILES.items()) and src["files"].count("': ('") == len(FILES)
    analog = src["analog"]
    assert analog.count(SUPPORT_MARK) == 1 and "SUPPORT_ON = False" in analog[analog.index(SUPPORT_MARK):]
    analog = _edited(analog[:analog.index(SUPPORT_MARK)].rstrip() + "\n", EDITS_ANALOG + (EDITS_ANALOG_PROBE if probe else ()))
    agree = _edited(src["agree"].rstrip() + "\n", (EDITS_AGREE_PROBE + EDITS_AGREE[1:]) if probe else EDITS_AGREE, {"w": float(cfg["w"])})
    # what our call relies on is really in the pinned text
    assert "ANALOG_MODE = 'dump'" in analog and "ANALOG_DIRECT_TAU = 0.80" in analog and "AGREE_DIRECT_TAU = 0.80" in agree and "AGREE_TOWER = False" in agree
    assert "json.dump(dumped, open(os.path.join(work, 'analog_cands.json'), 'w', encoding='utf-8'))" in analog and "AGREE_VARIANTS = ()" in agree
    assert "sub.to_csv(os.path.join(work, 'submission_before_agree.csv'), index=False)" in agree and "if ';'.join(vt_core.merge(L, d, VT_RULE)) != cur:" in agree
    for bad in ("socket", "urllib", "requests", "os.system", "eval(", "__import__", "pickle"):
        assert bad not in analog and bad not in agree, f"unexpected token in a pinned cell: {bad}"
    # one process call: the chain's fingerprint networks on the test spectra (analog_fpnet.py of the pinned files)
    assert analog.count("subprocess.") == 1 and "subprocess.run([sys.executable, os.path.join(dst, 'analog_fpnet.py')" in analog and "Popen" not in analog and "subprocess" not in agree
    fmt = {"i_files": CELLS["files"][0], "i_analog": CELLS["analog"][0], "i_agree": CELLS["agree"][0], "source": SOURCE, "origin": ORIGIN, "nb": SRC_SHA,
           "c_analog": CELLS["analog"][1], "c_agree": CELLS["agree"][1], "cfg": cfg, "files": {k: tuple(v) for k, v in sorted(FILES.items())}}
    if probe:
        assert "scope" not in cfg, "the probe form has its own scope (every molecule)"
        return HEAD % fmt + PROBE_HEAD + analog + MID % fmt + agree + PROBE_TAIL
    return HEAD % fmt + (ALL_HEAD if cfg.get("scope") == "all" else "") + analog + MID % fmt + agree + TAIL


def local_pins_ok(root: Path) -> bool:
    """The local copy of the dataset is the pinned five files, and the replay root holds them once (plus the chain's files the channel reads)."""
    for n, (size, sha) in FILES.items():
        p = LOCAL / n
        if not p.is_file() or p.stat().st_size != size or hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            return False
    root = Path(root)
    hits = sorted(root.rglob("analog_ranker3.txt"))
    if len(hits) != 1 or sorted(p.name for p in hits[0].parent.iterdir() if p.is_file()) != sorted(FILES):
        return False
    if any(hashlib.sha256((hits[0].parent / n).read_bytes()).hexdigest() != sha for n, (_s, sha) in FILES.items()):
        return False
    return all(len(sorted(root.rglob(rel))) == 1 for rel in CHAIN_FILES)
