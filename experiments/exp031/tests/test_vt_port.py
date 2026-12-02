"""EXP031: the tier port (vt_port.py). An own build changes the cell's config line only; the public builds' text stays the recorded one."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
VT = pytest.importorskip("vt_port")
if not (VT.SRC.is_file() and VT.OWN_FILE.is_file()):
    pytest.skip("the pinned public notebook or our pins are not on this machine", allow_module_level=True)
WRAP = lambda t: t
SC = [["k52a", 0.125], ["x52a", 0.375]]
HAVE_SC = all((VT.SCORER_PKG / r / "SOURCE.json").is_file() for r, _ in SC)


def test_public_build_is_the_pinned_cell_plus_header():
    t = VT.cell_text(WRAP)
    assert VT.tier_text().rstrip("\n") in t and "'library'" not in t.split(VT.MARK)[0] and VT.NEURAL_OLD in t and VT.CFG_OLD in t
    rec = VT.D31 / "package/n2v/package_record.json"
    if rec.is_file():      # the text the submitted N2V was built from
        import variants as V
        assert hashlib.sha256(VT.cell_text(V.A.wrap_cell).encode()).hexdigest() == json.loads(rec.read_text())["vtier"]["cell_sha256"]


def test_own_library_build_changes_the_prior_entry_only():
    sp = VT.spec({"lp": "own1"}); t = VT.cell_text(WRAP, {"lp": "own1"}); body = VT.tier_text()
    assert t.split(VT.MARK, 1)[1].rstrip("\n").startswith(body.replace(*sp["edit"]).split(VT.MARK, 1)[1].rstrip("\n"))
    assert sp["edit2"] is None and VT.NEURAL_OLD in t.split(VT.MARK, 1)[1] and not any("casmi26-vt" in k for k in sp["pins"])
    assert sum("scorer" in k for k in sp["pins"]) == 4 and all(k.startswith(("casmi-scorer", "casmi26-scorer", "exp031-vt-own")) for k in sp["pins"])


@pytest.mark.skipif(not HAVE_SC, reason="our scorer packages are not on this machine")
def test_own_scorers_replace_both_public_ones():
    own = {"lp": "own1", "neural": SC}; sp = VT.spec(own); t = VT.cell_text(WRAP, own); cell = t.split(VT.MARK, 1)[1]
    assert VT.NEURAL_OLD not in cell and "'NEURAL': [['exp031-scorer-k52a/**/final_model.pt', 0.125], ['exp031-scorer-x52a/**/final_model.pt', 0.375]]" in cell
    assert not any(k.startswith(("casmi-scorer", "casmi26-scorer", "casmi26-vt")) for k in sp["pins"]) and not any("casmi" in d for d in sp["datasets"])
    assert sorted(k for k in sp["pins"] if "scorer" in k) == ["exp031-scorer-k52a/config_used.json", "exp031-scorer-k52a/final_model.pt",
                                                             "exp031-scorer-x52a/config_used.json", "exp031-scorer-x52a/final_model.pt"]
    other = VT.cell_text(WRAP, {"lp": "own1"}).split(VT.MARK, 1)[1]
    assert cell.replace(sp["edit2"][1], sp["edit2"][0]) == other      # the scorer list is the one difference in the cell


def test_rule_change_touches_the_rule_line_only():
    base = VT.cell_text(WRAP, {"lp": "own1"}).split(VT.MARK, 1)[1]
    for rule in ({"kmax": 1}, {"mode": "vnew"}, {"mode": "vnew", "strat": "restpos"}):
        own = {"lp": "own1", "rule": rule}; sp = VT.spec(own); cell = VT.cell_text(WRAP, own).split(VT.MARK, 1)[1]
        want = dict(VT.RULE_BASE); want.update(rule)
        assert sp["edit3"] == (VT.RULE_OLD, "VT_RULE = %r" % want) and cell.count(sp["edit3"][1]) == 1 and cell.replace(sp["edit3"][1], VT.RULE_OLD) == base
        assert sp["pins"] == VT.spec({"lp": "own1"})["pins"] and sp["datasets"] == VT.spec({"lp": "own1"})["datasets"]
    with pytest.raises(AssertionError):
        VT.spec({"lp": "own1", "rule": {"not_a_key": 1}})
    with pytest.raises(AssertionError):
        VT.spec({"lp": "own1", "rule": {"kmax": 10}})      # no change is not a variant


def test_rule_change_text_does_not_depend_on_key_order():
    import inspect
    assert "def cell_text" in inspect.getsource(VT)
    try:
        a = VT.spec({"lp": "own2", "rule": {"c1": 0.8, "c": 0.3}}); b = VT.spec({"lp": "own2", "rule": {"c": 0.3, "c1": 0.8}})
        p = VT.spec({"lp": "own2", "rule": {"mode": "vnew", "lo": 1, "hi": 1}}); q = VT.spec({"lp": "own2", "rule": {"hi": 1, "lo": 1, "mode": "vnew"}})
    except (KeyError, FileNotFoundError):
        import pytest; pytest.skip("own pins not on this machine")
    assert a["edit3"] == b["edit3"] and repr(a["rule"]) == repr(b["rule"]) and p["edit3"] == q["edit3"] and repr(p["rule"]) == repr(q["rule"])
    assert "'c': 0.3, 'c1': 0.8" in a["edit3"][1] and "'hi': 1, 'lo': 1" in p["edit3"][1]


# ---- cell 2: the .512 notebook's tier cell (kmax 1, third re-rank scorer, parent-spectrum evidence) ---------------------------------------------------------
HAVE_C2 = VT.SRC2.is_file() and "pid1" in VT.own_pins().get("pids", {})


def test_first_cell_text_is_unchanged_for_submitted_builds():
    import variants as V
    for name in ("n2vm2", "n2wqm2", "n2wqsm2"):      # public library; our library and prior; our scorers too
        rec = VT.D31 / f"package/{name}/package_record.json"
        if rec.is_file():
            vt = json.loads(rec.read_text())["vtier"]
            assert hashlib.sha256(VT.cell_text(V.A.wrap_cell, vt.get("own")).encode()).hexdigest() == vt["cell_sha256"], name


@pytest.mark.skipif(not HAVE_C2, reason="the .512 notebook or our parent file is not on this machine")
def test_second_cell_on_our_library_mounts_our_parent_file_and_keeps_the_evidence_config():
    own = {"cell": 2, "lp": "own2", "pid": "pid1"}
    sp = VT.spec(own); t = VT.cell_text(WRAP, own); body = VT.tier_text(2)
    assert VT.cell_of(own) == 2 and not VT.is_public(own) and VT.CELL2_SHA in t and ".512 notebook" in t.split(VT.MARK)[0]
    assert "'kmax': 1," in body and VT.CFG2_OLD in body and VT.NEURAL2_OLD in body and body != VT.tier_text(1)
    assert sp["edit"] == (VT.CFG2_OLD, "'W_LP': 0.25, 'LP': 'vt_lp_own2.npy', 'PS': %r}" % (VT.PS_BASE,))
    assert t.split(VT.MARK, 1)[1].rstrip("\n").startswith(body.replace(*sp["edit"]).split(VT.MARK, 1)[1].rstrip("\n"))
    assert "exp031-vt-own-pid1/vt_pid.npy" in sp["pins"] and "menoobedrosian/exp031-vt-own-pid1" in sp["datasets"]
    assert not any(x in " ".join(list(sp["pins"]) + sp["datasets"]) for x in VT.PUBLIC_TIER_NAMES)
    assert VT.NEURAL2_OLD in t and sp["edit2"] is None                      # the cell's scorers: two public files and the pipeline's own v80 bundle


@pytest.mark.skipif(not HAVE_C2, reason="the .512 notebook or our parent file is not on this machine")
def test_second_cell_evidence_off_needs_no_parent_file():
    own = {"cell": 2, "lp": "own2", "ps": None}
    sp = VT.spec(own); t = VT.cell_text(WRAP, own)
    assert sp["edit"][1] == "'W_LP': 0.25, 'LP': 'vt_lp_own2.npy'}" and "'PS'" not in t.split(VT.MARK, 1)[1].split("_VT_FILES")[0]
    assert not any("pid" in k for k in sp["pins"]) and "evidence is off" in sp["parent"]


@pytest.mark.skipif(not (HAVE_C2 and HAVE_SC), reason="the .512 notebook, our parent file or our scorers are not on this machine")
def test_second_cell_with_our_scorers_drops_all_three_of_the_cell():
    own = {"cell": 2, "lp": "own2", "pid": "pid1", "neural": SC}
    sp = VT.spec(own); t = VT.cell_text(WRAP, own)
    assert VT.NEURAL2_OLD not in t.split(VT.MARK, 1)[1] and "OURS_BUNDLE" not in t.split(VT.MARK, 1)[1].split("_VT_FILES")[0] and sp["edit2"][0] == VT.NEURAL2_OLD   # (the header names the old list)
    assert not any(k.startswith(("casmi-scorer", "casmi26-scorer")) for k in sp["pins"]) and "The re-rank scorers are our own too" in t


def test_first_cell_refuses_the_second_cell_options():
    with pytest.raises(AssertionError):
        VT.spec({"lp": "own2", "pid": "pid1"})
    with pytest.raises(AssertionError):
        VT.spec({"cell": 2, "public": True, "lp": "own2"})


@pytest.mark.skipif(not HAVE_C2, reason="the .512 notebook is not on this machine")
def test_second_cell_rule_change_starts_from_its_own_rule():
    own = {"cell": 2, "lp": "own2", "pid": "pid1", "rule": {"c1": 0.8, "c": 0.3}}
    sp = VT.spec(own)
    assert sp["edit3"][0] == "VT_RULE = %r" % VT.RULE2_BASE and "'kmax': 1," in sp["edit3"][1] and "'c': 0.3, 'c1': 0.8," in sp["edit3"][1]


@pytest.mark.skipif(not (VT.SRC2.is_file() and VT.CELLS[2]["pins"]), reason="the .512 notebook or the public parent file's pin is not on this machine")
def test_second_cell_public_build_is_verbatim_and_pins_the_public_parent_file():
    own = {"cell": 2, "public": True}
    sp = VT.spec(own); t = VT.cell_text(WRAP, own)
    assert VT.is_public(own) and sp["edit"] is None and VT.tier_text(2).rstrip("\n") in t and "'library'" not in t.split(VT.MARK)[0]
    assert sp["datasets"] == VT.DATASETS + [VT.PID_DATASET] and VT.PID_REL in sp["pins"] and len(sp["pins"]) == len(VT.PINS) + 1


def test_the_evidence_config_enters_the_cell_in_the_cells_key_order():
    """The package record stores the config with sorted keys; the gate rebuilds the cell from the record, so the text must be the same either way."""
    import variants as V
    g = {"w": 1.0, "minm": 4, "gate": True}
    for own in ({"cell": 2, "public": True}, {"cell": 2, "lp": "own2", "pid": "pid1"}):
        try:
            a = VT.cell_text(V.A.wrap_cell, {**own, "ps": dict(g)})
            b = VT.cell_text(V.A.wrap_cell, {**own, "ps": dict(sorted(g.items()))})
            base = VT.cell_text(V.A.wrap_cell, own)
        except (KeyError, FileNotFoundError, AssertionError):
            pytest.skip("our own pins are not on this machine")
        assert a == b and a != base and "'PS': {'w': 1.0, 'minm': 4, 'gate': True}}" in a and "'PS': {'w': 1.0, 'minm': 4, 'gate': True}}" not in base
    with pytest.raises(AssertionError):
        VT.spec({"cell": 2, "public": True, "ps": dict(VT.PS_BASE)})          # a public build names the config only when it differs from the cell's
