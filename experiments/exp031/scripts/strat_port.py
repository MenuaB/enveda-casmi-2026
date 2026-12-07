"""EXP031 STRAT: the late re-rankers act only outside the weak group (user order of 2026-11-30: use further public finds on the full stack).

Rule source (untrusted, read as text, hash-pinned): omerfarukmerey/casmi26-lb-0-524-rerank-only-where-it-helps, pulled 2026-12-06 (public .524; the public .521
chain + three cells). Its finding: the documentation overlay, the analog rank-2 insert and the ICEBERG + GLACIER re-rank were each kept on the whole board; in the
"weak" group (the virtual tier's 'restpos' stratum: no library match >= 0.825, the external library left rank 1 alone, positive spectra only) they lose, so every
weak molecule gets its list back from a copy saved before those stages. Board readings in that notebook: .521 -> .524.

What is taken verbatim: cell 42, the helper `_weak_group()` that rebuilds the stratum from files the chain has written (it is the tier cell's own test, see
untrusted/pub512_ps/tier_cell.txt lines 102-121: the same three conditions on the same files; our chain writes no submission_pre_uniq.csv, so both read rank 1 of
the list the tier was given, submission_before_vt.csv). What is ours: the call. The public cell 44 swaps lists from its own snapshot file; our chain already keeps a
backup before each late step (submission_before_doc.csv, submission_before_fwd.csv), so no snapshot cell is added: the step reads the first of the configured
backups that exists. The text goes at the end of the forward re-rank cell (fwd_port option `strat`), which is the last list-changing cell of every build with it.

Options (fwd_port `strat`): True = the public rule (group 'weak', the lists from before the documentation step: both late steps undone there);
{'snap': 'fwd'} = the lists from before the forward re-rank (only that step undone; the form for a chain without the documentation step, and the arm that
separates the two steps); {'group': 'nonweak'} = the public notebook's mirror test;
{'group': 'weakany'} (ours, 12-07) = the weak group without its third condition: every molecule with no library match and rank 1 untouched by the external
library, whatever the polarity of its spectra. The positive-only condition is the tier's own stratum rule, not a finding about the late re-rankers; about three
in ten molecules of the visible test file have a negative spectrum.

No query label enters: the inputs are the chain's own lists, the library-match score of the main stage and the ionisation mode of the query spectra.
Fail closed: any error keeps the list. Receipt: exp031_strat_receipt.json.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
SOURCE = "omerfarukmerey/casmi26-lb-0-524-rerank-only-where-it-helps"
SRC = D31 / "untrusted/pub_1206/omerfarukmerey__casmi26-lb-0-524-rerank-only-where-it-helps/casmi26-lb-0-524-rerank-only-where-it-helps.ipynb"
SRC_SHA = "bc7284fff85e56edb35d5b4d99bfe7695326e0f796d867d2829e78baf6fcee6f"
HELPER_CELL = (42, "429874b5f59bde308b741b0d6eb6a14957f68cddda5900a5411e30eeeaabb2d0")      # def _weak_group(work, lib_tau): taken verbatim
RULE_CELL = (44, "e286c48b5ac44bd20c25e1bea1b4685da09d0c9bc191bb3f66b105214834d14c")        # the list swap: the rule our call follows (not copied)
MARK = "# ===== EXP031 STRAT: the late re-rankers only outside the weak group ====="
SNAPSHOTS = {"doc": ["submission_before_doc.csv", "submission_before_fwd.csv"],      # the list from before the documentation step; if that step left no backup
             "fwd": ["submission_before_fwd.csv"]}                                   # (it did not act), the list from before the forward re-rank is the same list
GROUPS = ("weak", "nonweak", "weakany")
CFG_BASE = {"group": "weak", "snap": "doc", "lib_tau": 0.825, "top_n": 25}
OPTIONS = ("group", "snap")

HEAD = '''

%(mark)s
# Rule source: %(source)s (notebook sha256 %(nb)s). Its cell %(helper_index)d (sha256 %(helper)s), the helper that rebuilds
# the virtual tier's 'restpos' stratum from the chain's files, follows verbatim. Its cell %(rule_index)d (sha256 %(rule)s) is the rule of our call below:
# every molecule of the %(group)s group gets its list back from the copy saved before the late re-rankers (%(snaps)s); every other list stays.
# Ours: the chain's own backups as the snapshot, a receipt, fail closed (any error keeps the list).
'''

TAIL = '''

_st_t0 = time.time()
EXP031_STRAT = {'status': 'not run', 'cfg': %(cfg)r, 'rule_source': %(source)r, 'helper_cell_sha256': %(helper)r, 'rule_cell_sha256': %(rule)r}
try:
    import hashlib as _st_hl, shutil as _st_sh
    _st_cfg = EXP031_STRAT['cfg']
    _st_sub = Path(ROOT) / 'submission.csv'
    _st_cur = pd.read_csv(_st_sub, dtype=str, keep_default_na=False)
    assert list(_st_cur.columns) == ['molecule_id', 'smiles'] and _st_cur.molecule_id.is_unique and len(_st_cur) > 0
    _st_ids = [str(m) for m in _st_cur.molecule_id]
    _st_name = next((n for n in _st_cfg['snapshots'] if (Path(ROOT) / n).is_file()), None)
    EXP031_STRAT.update({'molecules': len(_st_ids), 'snapshot': _st_name})
    if _st_name is None:        # no late step left a backup: none of them changed a list, so there is nothing to undo
        EXP031_STRAT['status'] = 'applied: no late step changed a list, nothing to undo'
    else:
        # the stratum is rebuilt from the list the tier was given: without that file the helper would read rank 1 of the final list
        assert (Path(ROOT) / 'submission_before_vt.csv').is_file(), 'EXP031 STRAT: no list from before the tier'
        _st_rd = lambda n: dict(pd.read_csv(Path(ROOT) / n, dtype=str, keep_default_na=False).iloc[:, :2].astype(str).values)
        _st_snap, _st_bvt = _st_rd(_st_name), _st_rd('submission_before_vt.csv')
        assert set(_st_snap) == set(_st_ids) == set(_st_bvt), 'EXP031 STRAT: a backup holds other molecules'
        _st_weak = {str(m) for m in _weak_group(str(ROOT), lib_tau=_st_cfg['lib_tau'])} & set(_st_ids)
        _st_pick = {m for m in _st_ids if (m in _st_weak) == (_st_cfg['group'] == 'weak')}
        _st_new, _st_n = [], {'picked': len(_st_pick), 'changed': 0, 'rank1': 0, 'rank2': 0, 'rank3': 0, 'missing': 0}
        for _st_m, _st_x in zip(_st_ids, _st_cur.smiles):
            _st_y = _st_x
            if _st_m in _st_pick:
                _st_l = [t for t in _st_snap[_st_m].split(';') if t][:_st_cfg['top_n']]
                if _st_l:
                    _st_y = ';'.join(_st_l)
                else:
                    _st_n['missing'] += 1
            if _st_y != _st_x:
                _st_n['changed'] += 1
                _st_a, _st_b = _st_y.split(';'), _st_x.split(';')
                for _st_k in (1, 2, 3):
                    _st_n['rank%%d' %% _st_k] += int(_st_a[_st_k - 1:_st_k] != _st_b[_st_k - 1:_st_k])
            _st_new.append(_st_y)
        _st_out = _st_cur.assign(smiles=_st_new)
        assert list(_st_out.molecule_id) == list(_st_cur.molecule_id) and len(_st_out) == len(_st_cur)
        assert all(1 <= len(v.split(';')) <= _st_cfg['top_n'] and all(v.split(';')) for v in _st_new), 'EXP031 STRAT: a bad list'
        EXP031_STRAT.update({'weak': len(_st_weak), 'lists': _st_n,
                             # weak lists whose snapshot differs from the list the tier was given (snapshot before the documentation step: the tier and the agreement act outside the weak group, so 0 is expected)
                             'weak_snapshot_differs_from_tier_input': sum(_st_snap[m] != _st_bvt[m] for m in _st_weak),
                             'picked_sha256': _st_hl.sha256('\\n'.join(sorted(_st_pick)).encode()).hexdigest()})
        if _st_n['changed']:
            _st_sh.copy(_st_sub, Path(ROOT) / 'submission_before_strat.csv')
            _st_out.to_csv(Path(ROOT) / 'submission.csv.strat_tmp', index=False)
            os.replace(Path(ROOT) / 'submission.csv.strat_tmp', _st_sub)
        EXP031_STRAT['status'] = 'applied'
except Exception as _st_e:
    EXP031_STRAT['status'] = 'not applied: the list is kept (' + repr(_st_e)[:400] + ')'
EXP031_STRAT['seconds'] = round(time.time() - _st_t0, 1)
json.dump(EXP031_STRAT, open(Path(ROOT) / 'exp031_strat_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP031 STRAT receipt', json.dumps(EXP031_STRAT, default=str)[:2000], flush=True)
'''


# 'weakany' (ours): the pick line of the call is replaced; the text of every other build is unchanged. The helper stays verbatim: the first two conditions are
# written again from the same files and checked against the helper on the positive molecules (there the two must give the same set).
PICK_OLD = "        _st_pick = {m for m in _st_ids if (m in _st_weak) == (_st_cfg['group'] == 'weak')}\n"
PICK_NEW = """        # EXP031 'weakany' (ours): no library match >= lib_tau and rank 1 untouched by the external library, for every polarity
        _st_lm = pd.read_parquet(Path(ROOT) / 'frozen_candidate_evidence.parquet', columns=['molecule_id', 'library_max'])
        _st_lm = {str(k): float(v) for k, v in _st_lm.groupby('molecule_id').library_max.max().items()}
        _st_pre = _st_rd('submission_pre_apex_extlib.csv') if (Path(ROOT) / 'submission_pre_apex_extlib.csv').is_file() else {}
        _st_pu = _st_rd('submission_pre_uniq.csv') if (Path(ROOT) / 'submission_pre_uniq.csv').is_file() else {}
        _st_r1 = lambda s: s.split(';')[0]
        _st_any = {m for m in _st_ids if not _st_lm.get(m, 0.0) >= _st_cfg['lib_tau'] and _st_r1(_st_pre.get(m, _st_bvt[m])) == _st_r1(_st_pu.get(m, _st_bvt[m]))}
        _st_tp = pd.read_parquet(Path(COMP) / 'test.parquet', columns=['molecule_id', 'ionization_mode'])
        _st_pos = _st_tp.assign(p=_st_tp.ionization_mode.astype(str).str.lower().str.startswith('pos')).groupby('molecule_id').p.all()
        _st_pos = {str(k) for k, v in _st_pos.items() if bool(v)}
        assert _st_any & _st_pos == _st_weak, 'EXP031 STRAT: the wider group does not hold the public weak group'
        _st_pick = set(_st_any)
        EXP031_STRAT['weakany'] = {'picked': len(_st_pick), 'not_all_positive': len(_st_pick - _st_pos)}
"""


def _cell(index: int, sha: str) -> str:
    raw = SRC.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SRC_SHA:
        raise RuntimeError("pinned STRAT notebook hash changed")
    c = json.loads(raw)["cells"][index]
    text = c["source"] if isinstance(c["source"], str) else "".join(c["source"])
    if c["cell_type"] != "code" or hashlib.sha256(text.encode()).hexdigest() != sha:
        raise RuntimeError(f"pinned STRAT cell {index} hash changed")
    return text


def helper_text() -> str:
    """The public helper cell, verbatim, hash-checked; what our call relies on is really in the pinned text."""
    src = _cell(*HELPER_CELL)
    assert "def _weak_group(work='/kaggle/working', lib_tau=0.825):" in src and src.rstrip().endswith("return weak")
    for need in ("'frozen_candidate_evidence.parquet', 'submission_pre_apex_extlib.csv'", "'submission_pre_uniq.csv', 'submission_before_vt.csv'",
                 "os.path.join(str(COMP), 'test.parquet'), columns=['molecule_id', 'ionization_mode']",
                 "if not lm.get(m, 0.0) >= lib_tau and r1(pr.get(m, x0)) == r1(cur.get(m, x0)) and bool(po.get(m, False)):"):
        assert src.count(need) == 1, need
    for bad in ("subprocess", "socket", "urllib", "requests", "os.system", "eval(", "exec(", "__import__", "pickle", "open(", "to_csv", "os.replace", "shutil"):
        assert bad not in src, f"unexpected token in the pinned helper: {bad}"
    return src.rstrip("\n") + "\n"


def rule_checked() -> None:
    """The public rule cell says what our call does: the picked group's lists come from the snapshot, cut to 25, every other list stays."""
    src = _cell(*RULE_CELL)
    for need in ("pick = set(m for m in ids if (m in weak) == (STRAT_GROUP == 'weak'))", "lst = [t for t in (s or '').split(';') if t][:25]",
                 "STRAT_GROUP = 'weak'", "STRAT_SNAPSHOT = 'submission_pre_overlay.csv'"):
        assert src.count(need) == 1, need


def cfg_of(opts=None) -> dict:
    """The step's configuration: True (or {}) = the public rule; else OPTIONS only."""
    opts = {} if opts is True or opts is None else dict(opts)
    assert set(opts) <= set(OPTIONS), f"unknown STRAT options: {sorted(set(opts) - set(OPTIONS))}"
    cfg = {**CFG_BASE, **{k: opts[k] for k in OPTIONS if k in opts}}
    assert cfg["group"] in GROUPS and cfg["snap"] in SNAPSHOTS
    cfg["snapshots"] = list(SNAPSHOTS[cfg["snap"]])
    return cfg


def text(opts=None) -> str:
    """The step's text, appended to the forward re-rank cell's body (plain code; the cell is wrapped under the fast-path switch as a whole)."""
    cfg = cfg_of(opts)
    rule_checked()
    fmt = {"mark": MARK, "source": SOURCE, "nb": SRC_SHA, "helper_index": HELPER_CELL[0], "helper": HELPER_CELL[1], "rule_index": RULE_CELL[0], "rule": RULE_CELL[1],
           "group": cfg["group"], "snaps": " or ".join(cfg["snapshots"]), "cfg": cfg}
    tail = TAIL % fmt
    assert tail.count(PICK_OLD) == 1
    if cfg["group"] == "weakany":
        tail = tail.replace(PICK_OLD, PICK_NEW)
    out = HEAD % fmt + helper_text() + tail
    assert out.count(MARK) == 1 and out.count("def _weak_group(") == 1
    return out
