"""EXP031 AGR: the public analog channel + tier agreement as it enters the tier cell (agr_port.py, vt_port option 'agr')."""
import hashlib
import sys
import textwrap
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agr_port as AG  # noqa: E402

pytestmark = pytest.mark.skipif(not AG.SRC.is_file(), reason="the pinned public notebook is not on this machine")


def test_the_pinned_cells_are_the_public_ones_and_carry_the_five_files():
    src = AG.source_cells()
    assert set(src) == {"files", "analog", "agree"}
    for n, (_size, sha) in AG.FILES.items():
        assert src["files"].count("'%s': ('%s'," % (n, sha)) == 1
    assert "# ===== ANALOG CHANNEL (own work)" in src["analog"] and "# ===== VT x ANALOG AGREEMENT (own work) =====" in src["agree"]


def test_the_local_copy_of_the_files_is_the_pinned_one():
    if not AG.LOCAL.is_dir():
        pytest.skip("the dataset folder is not on this machine")
    assert sorted(p.name for p in AG.LOCAL.iterdir() if p.name != "dataset-metadata.json") == sorted(AG.FILES)
    for n, (size, sha) in AG.FILES.items():
        raw = (AG.LOCAL / n).read_bytes()
        assert len(raw) == size and hashlib.sha256(raw).hexdigest() == sha


def test_the_text_is_the_two_cells_with_the_declared_edits_only():
    src, body = AG.source_cells(), AG.body_text({})
    analog = src["analog"][:src["analog"].index(AG.SUPPORT_MARK)].rstrip() + "\n"
    for old, new in AG.EDITS_ANALOG:
        assert analog.count(old) == 1
        analog = analog.replace(old, new)
    agree = src["agree"].rstrip() + "\n"
    for old, new in AG.EDITS_AGREE:
        assert agree.count(old) == 1
        agree = agree.replace(old, new % {"w": 0.5} if "%(" in new else new)
    assert body.count(analog) == 1 and body.count(agree) == 1 and body.index(analog) < body.index(agree)
    assert "ENGINE-SUPPORT" not in body and "SUPPORT_ON" not in body
    assert body.count(AG.MARK) == 1 and body.count("AGREE_W = 0.5\n") == 1
    compile(body, "agr", "exec")
    compile("if not FAST:\n" + textwrap.indent(body, "    "), "agr_wrapped", "exec")


def test_the_weight_is_an_option_and_nothing_else_is():
    assert AG.cfg_of({}) == AG.CFG_BASE and AG.cfg_of({"w": 0.25})["w"] == 0.25
    assert "AGREE_W = 0.25\n" in AG.body_text({"w": 0.25})
    with pytest.raises(AssertionError):
        AG.cfg_of({"mode": "insert"})
    with pytest.raises(AssertionError):
        AG.cfg_of({"budget_s": 9000.0})


def test_the_step_goes_at_the_end_of_the_public_tier_cell_only():
    VT = pytest.importorskip("vt_port")
    if not (VT.SRC2.is_file() and VT.OWN_FILE.is_file()):
        pytest.skip("the pinned tier notebook or the own-library pins are not on this machine")
    wrap = lambda t: t
    base = {"cell": 2, "public": True}
    plain, with_agr = VT.cell_text(wrap, base), VT.cell_text(wrap, {**base, "agr": {}})
    assert with_agr.startswith(plain) and with_agr[len(plain):] == AG.body_text({}) and AG.MARK not in plain
    sp = VT.spec({**base, "agr": {}})
    assert sp["datasets"][-1] == AG.SLUG and sp["datasets"][:-1] == VT.spec(base)["datasets"] and sp["pins"] == VT.spec(base)["pins"]
    assert sp["agr"]["cfg"] == AG.CFG_BASE and sp["agr"]["files"] == {k: list(v) for k, v in AG.FILES.items()}
    with pytest.raises(AssertionError):
        VT.spec({"cell": 2, "lp": "own2", "pid": "pid1", "agr": {}})              # our own library: the step is a public component (FRANK only)
    with pytest.raises(AssertionError):
        VT.spec({**base, "rule": {"kmax": 2}, "agr": {}})                          # the agreement redoes the merge with the cell's own rule


def test_the_public_scope_is_an_option_that_adds_one_line():
    plain, wide = AG.body_text({}), AG.body_text({"scope": "all", "budget_s": 2400.0})
    assert "scope" not in AG.cfg_of({}) and AG.cfg_of({"scope": "all"}) == {**AG.CFG_BASE, "scope": "all"}
    assert AG.ALL_HEAD not in plain and wide.count(AG.ALL_HEAD) == 1 and wide.index(AG.ALL_HEAD) < wide.index("def _analog_overlay")
    cfg_line = lambda c: "EXP031_AGR = {'status': 'not run', 'cfg': %r," % (c,)
    assert plain.count(cfg_line(AG.CFG_BASE)) == 1 and wide.count(cfg_line(AG.cfg_of({"scope": "all", "budget_s": 2400.0}))) == 1
    assert wide.replace(AG.ALL_HEAD, "").replace(cfg_line(AG.cfg_of({"scope": "all", "budget_s": 2400.0})), cfg_line(AG.CFG_BASE)) == plain      # nothing else differs
    assert "AGREE_ON = bool(" in wide and "PROBE 'top1new'" not in wide
    compile(wide, "agr_all", "exec")
    with pytest.raises(AssertionError):
        AG.cfg_of({"scope": "tier"})
    with pytest.raises(AssertionError):
        AG.body_text({"probe": "top1new", "scope": "all"})
    VT = pytest.importorskip("vt_port")
    if VT.SRC2.is_file() and VT.OWN_FILE.is_file():
        assert VT.spec({"cell": 2, "public": True, "agr": {"scope": "all"}})["agr"]["cfg"]["scope"] == "all"
        assert "scope" not in VT.spec({"cell": 2, "public": True, "agr": {}})["agr"]["cfg"]


def test_the_probe_form_changes_only_its_own_build():
    plain, probe = AG.body_text({}), AG.body_text({"probe": "top1new", "budget_s": 2400.0})
    assert "EXP031 probe" not in plain and "PROBE 'top1new'" not in plain and AG.cfg_of({"probe": "top1new"}) == AG.CFG_BASE
    assert probe.count("AGREE_ON = False") == 1 and "AGREE_ON = bool(" not in probe and probe.count("dumped[mid]['top'] = ") == 1
    assert probe.count("_AGR_ONLY = {str(m) for m in _ag_c}") == 1 and "submission_before_agree.csv').is_file(), 'EXP031 AGR: the agreement did not finish'" not in probe
    assert probe.index("_AGR_ONLY = {str(m) for m in _ag_c}") < probe.index("def _analog_overlay") < probe.index("PROBE 'top1new'")
    assert "except Exception as _ag_e:\n    try:        # the agreement writes" not in probe          # a probe's failure is loud: no list is kept
    compile(probe, "agr_probe", "exec")
    compile("if not FAST:\n" + textwrap.indent(probe, "    "), "agr_probe_wrapped", "exec")
    assert AG.probe_of({}) is None and AG.probe_of({"probe": "top1new"}) == "top1new"
    with pytest.raises(AssertionError):
        AG.probe_of({"probe": "all"})
    VT = pytest.importorskip("vt_port")
    if VT.SRC2.is_file() and VT.OWN_FILE.is_file():
        assert VT.spec({"cell": 2, "public": True, "agr": {"probe": "top1new"}})["agr"]["probe"] == "top1new"
        assert "probe" not in VT.spec({"cell": 2, "public": True, "agr": {}})["agr"]
