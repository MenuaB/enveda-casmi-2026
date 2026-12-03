"""EXP031: the SITE step's tier form (site_tier.py) on a made-up three-row library, and its place in the tier cell (vt_port.py option 'site')."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("rdkit")
import site_tier as TI  # noqa: E402
import site_transfer as ST  # noqa: E402
from rdkit import Chem  # noqa: E402
from rdkit.Chem import Descriptors  # noqa: E402

A = "OCCc1ccc(O)cc1"                                   # the parent (tyrosol)
C_ALI, C_ARO, OTHER = "COCCc1ccc(O)cc1", "OCCc1ccc(OC)cc1", "CCCCCCCCC(=O)O"
CH2 = 14.01565


def world(tmp_path, query_like):
    """A library of three rows (two position isomers of one parent and an unrelated row), the parent's training spectrum, one query."""
    an = ST.Analogue(A)
    fm = lambda smarts: sum(an.am[i] for i in an.mol.GetSubstructMatch(Chem.MolFromSmarts(smarts))) + ST.PROTON
    ring, chain, prec = fm("c1ccc(O)cc1"), fm("OCC"), an.mass + ST.PROTON
    rows = sorted([(Descriptors.ExactMolWt(Chem.MolFromSmiles(s)), s) for s in (C_ALI, C_ARO, OTHER)])
    tier = tmp_path / "tier"
    tier.mkdir(parents=True)
    blob = "".join(s for _, s in rows).encode()
    off = np.cumsum([0] + [len(s) for _, s in rows]).astype(np.uint64)
    np.save(tier / "vt_mass.npy", np.array([m for m, _ in rows]))
    np.save(tier / "vt_off.npy", off)
    np.save(tier / "vt_smiles.npy", np.frombuffer(blob, np.uint8))
    np.save(tmp_path / "vt_pid.npy", np.array([7 if s in (C_ALI, C_ARO) else -1 for _, s in rows], np.int32))
    pd.DataFrame({"pid": [7], "key": ["PARENTKEY00000"], "smiles": [A]}).to_parquet(tmp_path / "pool_meta.parquet")
    a_mz, a_it = [chain, ring, prec], [0.6, 1.0, 0.3]
    pd.DataFrame({"inchikey14": ["PARENTKEY00000"], "adduct": ["[M+H]+"], "ionization_mode": ["positive"], "precursor_mz": [prec], "ms2_mzs": [a_mz],
                  "ms2_normalized_intensities": [a_it], "num_peaks": [3]}).to_parquet(tmp_path / "train.parquet")
    q_mz = [chain, ring + CH2, prec + CH2] if query_like == "aro" else [chain + CH2, ring, prec + CH2]
    pd.DataFrame({"molecule_id": ["m1", "m2"], "adduct": ["[M+H]+", "[M-H]-"], "ionization_mode": ["positive", "negative"], "precursor_mz": [prec + CH2] * 2,
                  "ms2_mzs": [sorted(q_mz)] * 2, "ms2_normalized_intensities": [[0.6, 1.0, 0.3]] * 2}).to_parquet(tmp_path / "test.parquet")
    tg = Descriptors.ExactMolWt(Chem.MolFromSmiles(C_ALI))
    rec = lambda: {"smiles": [OTHER, C_ALI, C_ARO], "keys": ["K0", "K1", "K2"], "s": [3.0, 2.0, 1.0], "fz": [1.0, 2.0, 3.0], "target": tg, "sn": [9, 8, 7],
                   "tower_fz": [10.0], "fz_mean": 0.0, "fz_sd": 5.0}
    return tier, {"m1": rec(), "m2": rec()}


def run(tmp_path, like, tower=None, edit=None, **opts):
    tier, R = world(tmp_path, like)
    if edit:
        edit(R["m1"])
    cfg = {**TI.CFG_BASE, "min_peaks": 3, **opts}
    rec = TI.apply(R, tmp_path / "test.parquet", str(tier), tmp_path / "vt_pid.npy", tmp_path / "pool_meta.parquet", tmp_path / "train.parquet", ST, cfg,
                   rule={"c": 0.3, "c1": 0.8}, tower=tower, log=lambda *a: None)
    return R, rec


def test_the_row_at_the_right_position_is_promoted(tmp_path):
    R, rec = run(tmp_path, "aro", pos=0)
    assert rec["in_stratum"] == 2 and rec["with_mh"] == 1 and rec["scored"] == 1 and rec["fired"] == 1 and rec["promoted"] == 1 and rec["errors"] == 0 and rec["budget_stop"] is False
    assert R["m1"]["smiles"] == [C_ARO, OTHER, C_ALI] and R["m1"]["keys"] == ["K2", "K0", "K1"] and R["m1"]["s"] == [1.0, 3.0, 2.0] and "sn" not in R["m1"]
    assert R["m2"]["smiles"] == [OTHER, C_ALI, C_ARO]              # no positive [M+H]+ spectrum: untouched
    d = rec["details"][0]
    assert d["promoted"] and d["candidate"] == 3 and d["score"] > 0.99 and d["gap"] > 0.3 and d["parent"] == "PARENTKEY00000"


def test_the_other_query_promotes_the_other_row_and_pos_1_keeps_the_first(tmp_path):
    R, rec = run(tmp_path, "ali", pos=1)
    assert rec["promoted"] == 0 and R["m1"]["smiles"] == [OTHER, C_ALI, C_ARO]      # the right row already stands second
    assert rec["details"][0]["candidate"] == 2 and rec["details"][0]["promoted"]


def test_rank2_lifts_the_score_to_just_under_the_rank_1_threshold(tmp_path):
    R, rec = run(tmp_path, "aro", pos="rank2", edit=lambda d: d.update(s=[1.0, 0.5, 0.2]))      # the tier's own first row would not enter rank 1 or 2
    assert R["m1"]["smiles"] == [C_ARO, OTHER, C_ALI] and R["m1"]["s"][0] == pytest.approx(10.0 / 5.0 + 0.8 - 1e-6) and rec["details"][0]["lifted"]


def test_rank2_leaves_a_tier_row_that_enters_rank_1_by_the_rule_in_front(tmp_path):
    R, rec = run(tmp_path, "aro", pos="rank2")                                                # the first row's own score 3.0 is above 10 / 5 + 0.8
    assert R["m1"]["smiles"] == [OTHER, C_ARO, C_ALI] and R["m1"]["s"] == [3.0, 1.0, 2.0] and "lifted" not in rec["details"][0] and rec["promoted"] == 1


def test_a_pipeline_answer_that_fits_as_well_holds_the_promotion(tmp_path):
    R, rec = run(tmp_path, "aro", pos=0, tower={"m1": [C_ARO, OTHER]})                         # the pipeline holds the structure itself: same evidence, no gap
    assert rec["fired"] == 0 and rec["held_by_pipeline_answer"] == 1 and R["m1"]["smiles"] == [OTHER, C_ALI, C_ARO] and rec["details"][0]["pipeline_best"] > 0.99
    R, rec = run(tmp_path / "b", "aro", pos=0, tower={"m1": [C_ALI, OTHER, "C"]})              # the pipeline holds the other position: it loses clearly
    assert rec["fired"] == 1 and rec["promoted"] == 1 and R["m1"]["smiles"][0] == C_ARO and rec["details"][0]["pipeline_best"] < 0.7


def test_a_molecule_outside_the_stratum_is_left_alone(tmp_path):
    tier, R = world(tmp_path, "aro")
    cfg = {**TI.CFG_BASE, "min_peaks": 3, "pos": 0}
    rec = TI.apply(R, tmp_path / "test.parquet", str(tier), tmp_path / "vt_pid.npy", tmp_path / "pool_meta.parquet", tmp_path / "train.parquet", ST, cfg,
                   only={"m2"}, log=lambda *a: None)
    assert rec["in_stratum"] == 1 and rec["with_mh"] == 0 and rec["promoted"] == 0 and R["m1"]["smiles"] == [OTHER, C_ALI, C_ARO]


def test_a_row_the_pipeline_list_already_holds_is_not_promoted(tmp_path):
    R, rec = run(tmp_path, "aro", pos=0, edit=lambda d: d.update(tower_keys=["K2"]))
    assert rec["already_in_pipeline_list"] == 1 and rec["promoted"] == 0 and R["m1"]["smiles"] == [OTHER, C_ALI, C_ARO]


def test_no_promotion_below_the_thresholds(tmp_path):
    R, rec = run(tmp_path, "aro", pos=0, min_gap=0.99)
    assert rec["scored"] == 1 and rec["promoted"] == 0 and R["m1"]["smiles"] == [OTHER, C_ALI, C_ARO] and not rec["details"][0]["promoted"]


def test_the_tier_cell_carries_the_step_once_and_its_text_does_not_depend_on_option_order():
    VT = pytest.importorskip("vt_port")
    if not (VT.SRC2.is_file() and VT.OWN_FILE.is_file()):
        pytest.skip("the pinned notebook or the own-library pins are not on this machine")
    wrap = lambda t: t
    base = {"cell": 2, "lp": "own2", "pid": "pid1"}
    plain = VT.cell_text(wrap, base)
    a = VT.cell_text(wrap, {**base, "site": {"pos": 0, "min_gap": 0.1}})
    b = VT.cell_text(wrap, {**base, "site": {"min_gap": 0.1, "pos": 0}})
    assert a == b and "_site_" not in plain and a.count("EXP031 SITE (our own addition") == 1 and a.count(VT.SITE_ANCHOR) == 1
    sp = VT.spec({**base, "site": {"pos": 0}})
    assert sp["site"]["cfg"]["pos"] == 0 and sp["site"]["cfg"]["min_score"] == TI.CFG_BASE["min_score"] and sorted(sp["site"]["modules"]) == ["site_tier.py", "site_transfer.py"]
    assert json.loads(json.dumps(sp["site"]["cfg"])) == sp["site"]["cfg"]          # the gate compares the receipt's configuration after a JSON round trip
    with pytest.raises(AssertionError):
        VT.spec({**base, "site": {"pos": 3}})
    with pytest.raises(AssertionError):
        VT.spec({"lp": "own2", "site": {}})                                      # cell 1 has no parent file
    compile(a, "tier_cell", "exec")


def test_the_alone_probe_form_adds_its_lines_only_when_asked_and_only_to_a_probe():
    VT = pytest.importorskip("vt_port")
    if not (VT.SRC2.is_file() and VT.OWN_FILE.is_file()):
        pytest.skip("the pinned notebook or the own-library pins are not on this machine")
    base = {"lp": "own2", "cell": 2, "pid": "pid1"}
    wrap = lambda s: s
    probe = {**base, "rule": {"mode": "vnew", "hi": 1}, "k": 200}
    plain = VT.cell_text(wrap, {**probe, "site": {"min_score": 0.0, "min_gap": 0.0, "pos": 0}})
    alone = VT.cell_text(wrap, {**probe, "site": {"min_score": 0.0, "min_gap": 0.0, "pos": 0, "alone": True}})
    assert "EXP031 SITE alone" not in plain and alone.count("strat = set(str(_site_x['molecule'])") == 1
    assert alone.index("_site_rec = _site_mod") < alone.index("strat = set(str(_site_x['molecule'])") < alone.index(VT.SITE_ANCHOR.strip())
    sp = VT.spec({**probe, "site": {"pos": 0, "alone": True}})
    assert sp["site"]["alone"] is True and "alone" not in sp["site"]["cfg"]
    assert "alone" not in VT.spec({**probe, "site": {"pos": 0}})["site"]
    with pytest.raises(AssertionError):
        VT.spec({**base, "k": 200, "site": {"pos": 0, "alone": True}})           # not a probe: the merge rule is the cell's
    with pytest.raises(AssertionError):
        VT.spec({**base, "rule": {"mode": "vnew"}, "k": 200, "site": {"pos": 0, "alone": True}})   # the cut to one structure is part of the form
