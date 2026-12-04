"""EXP031 DOC: a documentation re-rank of the final lists (user order of 2026-11-30: use further public finds on the full stack).

Rule source (untrusted, read as text, hash-pinned): dennis6886/casmi26-parent-spectrum-reranking, pulled 2026-12-02. Its cell 33 re-sorts the first 25 ranks of
every molecule by -log(1 + rank index) + 1.35 x a signal built from how well a candidate is documented (PubMed count, LOTUS references, PubChem substance count,
number of sources, natural-product flags), its formula's share among the first ten ranks and the mass error of its formula. Rank 1 changes only under a guard:
  - 'corroborated_challenger' (that notebook's call; its parent read .514 and Kaggle's page for it .515): the challenger stood at rank 2 or 3, has the leader's
    formula, PubMed and natural-product evidence above fixed bars and a margin of .15;
  - 'formula_consensus' (the same cell with the other mode, as called in kozykappa/casmi26-0516-e-overlay-then-ice-gl-isomer-fusion, where it runs BEFORE the
    forward-model re-rank): the challenger stood at ranks 2 to 4.
The data files are the chain's own inputs (the pool table of casmi26-v2-pool and the casmi26-pubchem-popularity-prior tables, both already read by the main
stage's documentation prior), so no dataset is added. No query label enters: the inputs are the candidate lists, catalogue counts and the precursor mass.

The public cell's four functions are taken verbatim (they are the rule); what is ours is the call: the pipeline's own spectra table instead of test.parquet
(written as a three-column file the public function reads), the chain's pinned chem.py checked by hash before it is loaded, a backup of the list, a receipt
(exp031_doc_receipt.json) and fail-closed handling: any error keeps the list.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
SRC = D31 / "untrusted/pub_1202a/dennis6886__casmi26-parent-spectrum-reranking/casmi26-parent-spectrum-reranking.ipynb"
SRC_SHA = "be679d399a838a387047b48c7c48c103944129fc0bee80ddbb6201c8c3d54c09"
CELL_INDEX = 33
CELL_SHA = "a60d1653069d7ef889f90426023fa0e452c3b719b17eb394324e35366f6046b4"
SOURCE = "dennis6886/casmi26-parent-spectrum-reranking"
# the same cell with the other mode, as the second public notebook calls it (hash of that notebook's cell 29: checked by the tests against the pulled copy)
ALT_SOURCE = "kozykappa/casmi26-0516-e-overlay-then-ice-gl-isomer-fusion"
ALT_CELL_SHA = "321b8a1be1d4ba6e966fc3e0e29559e3b862ca50ced58ea669b4ff9729084e06"
MARK = "# ===== EXP031 DOC: documentation re-rank of the final lists ====="
CALL = "print(apply_overlay('corroborated_challenger', Path('/kaggle/working/submission.csv'), Path(COMP), Path('/kaggle/input')))"
MODES = ("corroborated_challenger", "formula_consensus")
PINS = {"casmi26-v4b-models/code/casmi/chem.py": "99474f23d8a67040b0c0f8c70e73592a6f7f656f50103e350ca473451e2169f1"}
DATA = ("casmi26-v2-pool/pool_meta.parquet", "casmi26-pubchem-popularity-prior/pubchemlite_annotations.parquet",
        *(f"casmi26-pubchem-popularity-prior/pool_{c}.npy" for c in ("lsid", "lpmid", "lotus_refs", "np", "src_mask")))
# session clock: the public function's cost is one tautomer-canonical key per distinct structure of the first 25 ranks (78 ms each on a cluster CPU, measured
# 2026-12-02 on 1,196 structures; .25 s assumed on Kaggle). The cell starts only if that estimate ends 10 minutes before the 9-hour limit; else the list is kept.
CFG_BASE = {"mode": "corroborated_challenger", "scale": 1.35, "top_n": 25, "fixed_s": 60.0, "per_structure_s": 0.25, "session_limit_s": 31800.0}
OPTIONS = ("mode", "an2")      # an2: the public analog rank-2 insert at the end of this cell (agr_port.an2_text; True = the public thresholds)
FWD_SESSION_S_BEFORE_DOC = 28800.0      # a forward re-rank that this step follows ends by hour 8 (fwd_port session_s)

HEAD = '''# ===== EXP031 DOC: documentation re-rank of the final lists =====
# The first %(top_n)d ranks of a molecule are re-sorted by -log(1 + rank index) + %(scale)s x a documentation signal (PubMed, LOTUS, PubChem substances, sources,
# formula share, mass error); rank 1 changes only under the guard of mode %(mode)r. The four functions below are cell %(cell_index)d of the public notebook
# %(source)s (notebook sha256 %(nb)s, cell sha256 %(cell)s), verbatim; the call after them is ours:
# the pipeline's own spectra table, the chain's pinned chem.py checked by hash, a backup, a receipt. Any error keeps the list.
'''

TAIL = '''

_dc_t0 = time.time()
EXP031_DOC = {'status': 'not run', 'cfg': %(cfg)r, 'rule_source': %(source)r, 'rule_cell_sha256': %(cell)r}
try:
    import hashlib as _dc_hl, shutil as _dc_sh, sys
    _dc_in = Path(INPUT)
    for _dc_rel, _dc_sha in sorted(%(pins)r.items()):
        _dc_hits = sorted(str(p) for p in _dc_in.rglob(_dc_rel))
        assert len(_dc_hits) == 1, 'EXP031 DOC: %%s found %%d times' %% (_dc_rel, len(_dc_hits))
        if _dc_hl.sha256(open(_dc_hits[0], 'rb').read()).hexdigest() != _dc_sha:
            raise RuntimeError('EXP031 DOC: hash differs for ' + _dc_rel)
    _dc_sub = Path(ROOT) / 'submission.csv'
    _dc_before = pd.read_csv(_dc_sub, dtype=str, keep_default_na=False)
    assert list(_dc_before.columns) == ['molecule_id', 'smiles'] and _dc_before.molecule_id.is_unique and len(_dc_before) > 0
    _dc_u = len({x for l in _dc_before.smiles for x in l.split(';')[:%(top_n)d] if x})
    _dc_need = EXP031_DOC['cfg']['fixed_s'] + EXP031_DOC['cfg']['per_structure_s'] * _dc_u
    EXP031_DOC.update({'structures': _dc_u, 'session_h_at_start': round((time.time() - NB_T0) / 3600, 2), 'estimate_s': round(_dc_need, 1)})
    if (time.time() - NB_T0) + _dc_need > EXP031_DOC['cfg']['session_limit_s']:
        raise RuntimeError('EXP031 DOC: session clock')
    _dc_work = Path(ROOT) / 'doc_work'
    _dc_work.mkdir(exist_ok=True)
    pd.read_parquet(Path(ROOT) / 'effective_query_spectra.parquet', columns=['molecule_id', 'adduct', 'precursor_mz']).to_parquet(_dc_work / 'test.parquet', index=False)
    _dc_sh.copy(_dc_sub, Path(ROOT) / 'submission_before_doc.csv')
    _dc_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True      # the public function loads chem.py from the inputs: no cache file is written beside it
    try:
        _dc_diag = apply_overlay(EXP031_DOC['cfg']['mode'], _dc_sub, _dc_work, _dc_in)
    finally:
        sys.dont_write_bytecode = _dc_dwb
    _dc_after = pd.read_csv(_dc_sub, dtype=str, keep_default_na=False)
    assert list(_dc_after.columns) == ['molecule_id', 'smiles'] and list(_dc_after.molecule_id) == list(_dc_before.molecule_id)
    _dc_n = {'changed': 0, 'rank1': 0, 'rank2': 0, 'rank3': 0}
    for _dc_b, _dc_a in zip(_dc_before.smiles, _dc_after.smiles):
        _dc_lb, _dc_la = _dc_b.split(';'), _dc_a.split(';')
        assert sorted(_dc_lb) == sorted(_dc_la) and _dc_lb[%(top_n)d:] == _dc_la[%(top_n)d:], 'EXP031 DOC: not a permutation of the first ranks'
        if _dc_la != _dc_lb:
            _dc_n['changed'] += 1
            for _dc_k in (1, 2, 3):
                _dc_n['rank%%d' %% _dc_k] += int(len(_dc_lb) >= _dc_k and _dc_la[_dc_k - 1] != _dc_lb[_dc_k - 1])
    assert _dc_n['changed'] == _dc_diag['changed_lists'] and _dc_n['rank1'] == _dc_diag['changed_leaders']
    EXP031_DOC.update({'molecules': len(_dc_before), 'lists': _dc_n, 'matched_structures': int(_dc_diag['matched_structures']),
                       'unique_structures': int(_dc_diag['unique_structures']), 'neutral_mass_rows': int(_dc_diag['neutral_mass_rows']), 'status': 'applied'})
except Exception as _dc_e:
    try:        # the public function writes the list in one step at its end; if anything failed after that step, the backup goes back
        if (Path(ROOT) / 'submission_before_doc.csv').is_file() and (Path(ROOT) / 'submission_before_doc.csv').read_bytes() != (Path(ROOT) / 'submission.csv').read_bytes():
            os.replace(Path(ROOT) / 'submission_before_doc.csv', Path(ROOT) / 'submission.csv')
    except Exception as _dc_e2:
        EXP031_DOC['restore_error'] = repr(_dc_e2)[:200]
    EXP031_DOC['status'] = 'not applied: the list is kept (' + repr(_dc_e)[:400] + ')'
EXP031_DOC['seconds'] = round(time.time() - _dc_t0, 1)
json.dump(EXP031_DOC, open(Path(ROOT) / 'exp031_doc_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP031 DOC receipt', json.dumps(EXP031_DOC, default=str)[:2000], flush=True)
'''


def source_cell() -> str:
    """The public notebook's rule cell, hash-checked. Read as data; its four functions go into our cell as text."""
    raw = SRC.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SRC_SHA:
        raise RuntimeError("pinned documentation-rerank notebook hash changed")
    text = "".join(json.loads(raw)["cells"][CELL_INDEX]["source"])
    if hashlib.sha256(text.encode()).hexdigest() != CELL_SHA:
        raise RuntimeError("pinned documentation-rerank cell hash changed")
    return text


def functions_text() -> str:
    """The public cell without its last line (the call on /kaggle paths): the rule's functions, verbatim."""
    src = source_cell()
    assert src.count(CALL) == 1 and src.rstrip().endswith(CALL)
    body = src[:src.index(CALL)].rstrip() + "\n"
    # what our call relies on is really in the pinned text: the scale, the 25 ranks, the single write at the end, no other file or network access
    assert "order=evidence_order(rows,masses.get(mid),mode,1.35)" in body and "for smiles in lst[:25]:" in body and "tmp.replace(submission)" in body
    assert "def apply_overlay(mode, submission, competition, assets):" in body and "competition/'test.parquet',columns=['molecule_id','adduct','precursor_mz']" in body
    for bad in ("subprocess", "socket", "urllib", "requests", "os.system", "eval(", "__import__", "pickle"):
        assert bad not in body, f"unexpected token in the pinned cell: {bad}"
    return body


def cfg_of(opts=None) -> dict:
    """The cell's configuration: CFG_BASE with the variant's options (OPTIONS only)."""
    opts = dict(opts or {})
    assert set(opts) <= set(OPTIONS), f"unknown DOC options: {sorted(set(opts) - set(OPTIONS))}"
    an2 = opts.pop("an2", None)
    cfg = {**CFG_BASE, **opts}
    assert cfg["mode"] in MODES
    if an2 is not None:            # the key exists only in a build that asks for it (every other build's configuration and cell are unchanged)
        import agr_port as AG
        cfg["an2"] = AG.an2_cfg(an2)
    return cfg


def body_text(opts=None) -> str:
    cfg = cfg_of(opts)
    fmt = {"top_n": cfg["top_n"], "scale": repr(cfg["scale"]), "mode": cfg["mode"], "cell_index": CELL_INDEX, "source": SOURCE, "nb": SRC_SHA, "cell": CELL_SHA,
           "cfg": cfg, "pins": PINS}
    text = HEAD % fmt + functions_text() + TAIL % fmt
    if "an2" in cfg:               # the public rank-2 insert follows the documentation step, as in the public notebook (before the forward re-rank)
        import agr_port as AG
        text += AG.an2_text((opts or {})["an2"])
        assert text.count(AG.AN2_MARK) == 1
    return text


def cell_text(wrap, opts=None) -> str:
    """The cell as it goes into the notebook: under the fast-path switch, like every stage."""
    return wrap(body_text(opts))


def local_pins_ok(root: Path) -> bool:
    """The replay root holds the pinned chem.py once, and every data file the rule reads once."""
    root = Path(root)
    for rel, sha in PINS.items():
        hits = sorted(root.rglob(rel))
        if len(hits) != 1 or hashlib.sha256(hits[0].read_bytes()).hexdigest() != sha:
            return False
    return all(len(sorted(root.rglob(rel))) == 1 for rel in DATA)
