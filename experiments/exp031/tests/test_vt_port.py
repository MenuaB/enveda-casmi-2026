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
