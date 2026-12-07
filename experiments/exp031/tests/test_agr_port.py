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


# ---- v2 (12-04): prebuilt library, our clock alone, memory in the receipt; the loud form ----
def _with_lib(monkeypatch):
    monkeypatch.setattr(AG, "LIB_FILES", {"analog_lib.npz": (10, "a" * 64), "analog_lib_adducts.parquet": (11, "b" * 64), "analog_lib_structs.parquet": (12, "c" * 64)})


def test_v2_changes_three_lines_of_the_public_cell_and_adds_our_blocks(monkeypatch):
    _with_lib(monkeypatch)
    base, v2 = AG.body_text({"scope": "all"}), AG.body_text({"scope": "all", "v": 2})
    assert AG.cfg_of({"scope": "all", "v": 2}) == {**AG.CFG_BASE, "scope": "all", "v": 2}
    for old, new in AG.EDITS_ANALOG_V2:      # an edit either replaces a line or adds lines after one
        assert base.count(old) == 1 and v2.count(new) == 1 and (new.startswith(old) or v2.count(old) == 0)
    assert v2.count("os.environ['CUDA_VISIBLE_DEVICES'] = ''") == 1 and v2.count("_ag_torch.cuda.empty_cache()") == 1 and v2.count("EXP031_AGR['fingerprint_retry']") == 1
    assert "ANALOG_MAX_HOURS = 99.0" in v2 and "library_from_parquet" not in v2 and v2.count("ac.library_from_npz(_AGR_LIB_PREFIX)") == 1 and "timeout=900)" in v2
    assert v2.count("def _ag_rss():") == 1 and v2.index("def _ag_rss():") < v2.index("def _analog_overlay") and v2.count("EXP031_AGR['rss_gb_after'] = _ag_rss()") == 1
    assert "LOUD form" not in v2 and "LOCAL TEST BUILD" not in v2
    compile(v2, "agr_v2", "exec")
    compile("if not FAST:\n" + textwrap.indent(v2, "    "), "agr_v2_wrapped", "exec")
    probe = AG.body_text({"probe": "top1new", "v": 2, "budget_s": 2400.0})
    assert "_ag_audit.get('budget')" not in probe and probe.count("EXP031_AGR['rss_gb_after'] = _ag_rss()") == 1 and "ac.library_from_npz(_AGR_LIB_PREFIX)" in probe
    compile(probe, "agr_v2_probe", "exec")
    with pytest.raises(AssertionError):
        AG.cfg_of({"loud": True})                      # the loud form is a v2 form
    with pytest.raises(AssertionError):
        AG.cfg_of({"v": 2, "test_fail": "head"})       # a forced failure only in a loud build
    with pytest.raises(AssertionError):
        AG.body_text({"probe": "top1new", "v": 2, "loud": True})


def test_v2_needs_the_library_pins(monkeypatch):
    monkeypatch.setattr(AG, "LIB_FILES", {})
    with pytest.raises(AssertionError):
        AG.cfg_of({"v": 2})


@pytest.mark.parametrize("status,go,audit,changed,code,kept", [
    ("applied", True, {"rows": 3, "logits": 5}, 2, "acted", list(range(8))),
    ("applied", True, {"rows": 3, "logits": 5}, 0, "unchanged", [1, 2, 3, 5, 6, 7]),
    ("applied", True, {"rows": 3, "logits": 0}, 2, "nologits", [0]),
    ("not applied: the list is kept (x)", False, None, 0, "head", [0, 2, 4, 6]),
    ("not applied: the list is kept (x)", True, {"rows": 3}, 0, "agreement", [0, 4]),
    ("not applied: the list is kept (x)", True, None, 0, "channel", []),
])
def test_the_loud_form_writes_the_outcome_into_the_lists_and_never_raises(tmp_path, monkeypatch, status, go, audit, changed, code, kept):
    import json
    import os
    import pandas as pd
    _with_lib(monkeypatch)
    text = AG.LOUD_TAIL % {"loud_keep": AG.LOUD_KEEP}
    lists = ["CCO;CCN;CCC%d" % i for i in range(8)]
    pd.DataFrame({"molecule_id": ["m%d" % i for i in range(8)], "smiles": lists}).to_csv(tmp_path / "submission.csv", index=False)
    g = {"pd": pd, "Path": Path, "os": os, "json": json, "ROOT": str(tmp_path), "_ag_go": go,
         "EXP031_AGR": {"status": status, **({"lists": {"changed": changed}} if status == "applied" else {})}}
    if audit is not None:
        g["_ag_audit"] = audit
    exec(compile(text, "loud", "exec"), g)
    out = pd.read_csv(tmp_path / "submission.csv", dtype=str, keep_default_na=False)
    assert list(out.molecule_id) == ["m%d" % i for i in range(8)]
    assert [i for i, s in enumerate(out.smiles) if s != "C"] == kept and all(out.smiles[i] == lists[i] for i in kept)
    rec = json.loads((tmp_path / "exp031_agr_receipt.json").read_text())
    assert rec["loud"] == code and "loud_error" not in rec and (code == "acted" or rec["loud_kept"] == len(kept))


def test_the_loud_form_survives_a_missing_list(tmp_path, monkeypatch):
    import json
    import os
    import pandas as pd
    _with_lib(monkeypatch)
    g = {"pd": pd, "Path": Path, "os": os, "json": json, "ROOT": str(tmp_path), "_ag_go": False, "EXP031_AGR": {"status": "not applied"}}
    exec(compile(AG.LOUD_TAIL % {"loud_keep": AG.LOUD_KEEP}, "loud", "exec"), g)      # no submission.csv: recorded, not raised
    assert "loud_error" in json.loads((tmp_path / "exp031_agr_receipt.json").read_text())


def test_parents_and_tower_are_one_line_each(monkeypatch):
    _with_lib(monkeypatch)
    base = AG.body_text({"scope": "all", "v": 2})
    wide = AG.body_text({"scope": "all", "v": 2, "parents": 32})
    tower = AG.body_text({"scope": "all", "v": 2, "tower": True})
    assert "ac.TOP_NEIGHBOURS" not in base and wide.count("ac.TOP_NEIGHBOURS = 32 ") == 1 and "AGREE_TOWER = False" in base and "AGREE_TOWER = False" in wide
    assert tower.count("AGREE_TOWER = True ") == 1 and "AGREE_TOWER = False" not in tower and tower.count("and AGREE_TOWER and not AGREE_VARIANTS") == 1 and "and not AGREE_TOWER" not in tower
    strip = lambda s, c: s.replace("EXP031_AGR = {'status': 'not run', 'cfg': %r," % (AG.cfg_of(c),), "CFG")
    b = strip(base, {"scope": "all", "v": 2})
    w = strip(wide, {"scope": "all", "v": 2, "parents": 32})
    assert len(w) - len(b) == len("    ac.TOP_NEIGHBOURS = 32      # EXP031: parents kept per molecule (the public value is 8)\n")
    for text in (wide, tower):
        compile(text, "agr_var", "exec")
    with pytest.raises(AssertionError):
        AG.cfg_of({"scope": "all", "v": 2, "parents": 16})
    with pytest.raises(AssertionError):
        AG.cfg_of({"tower": True})


def test_late_moves_the_start_limit_and_keeps_the_end(monkeypatch):
    if not AG.SRC.is_file():
        pytest.skip("the pinned public notebook is not on this machine")
    base = {"scope": "all", "v": 2, "tower": True, "parents": 32, "budget_s": 2400.0}
    c0, c1 = AG.cfg_of(base), AG.cfg_of({**base, "late": True})
    assert "end_s" not in c0 and c0["session_limit_s"] == 25800.0 and c1["session_limit_s"] == 27000.0 and c1["end_s"] == 28200.0 == c0["session_limit_s"] + 2400.0
    assert {k: v for k, v in c1.items() if k not in ("session_limit_s", "end_s")} == {k: v for k, v in c0.items() if k != "session_limit_s"}
    t0, t1 = AG.body_text(base), AG.body_text({**base, "late": True})
    assert AG.LATE_NEW not in t0 and t1.count(AG.LATE_NEW) == 1
    assert t1.replace(AG.LATE_NEW, AG.LATE_OLD).replace(repr(c1), repr(c0)) == t0          # nothing else differs
    # the two added lines: a start before the old limit keeps the whole budget, a later one gets the time left to the same end
    for start, budget, want in ((20000.0, 2400.0, 2400.0), (25800.0, 2400.0, 2400.0), (26400.0, 2400.0, 1800.0), (27000.0, 1500.0, 1200.0), (26400.0, 1500.0, 1500.0)):
        g = {"EXP031_AGR": {"cfg": {**c1, "budget_s": budget}}, "_AGR_BUDGET_S": budget, "NB_T0": 0.0, "time": type("T", (), {"time": staticmethod(lambda s=start: s)})}
        exec("if True:\n" + AG.LATE_NEW, g)
        assert abs(g["_AGR_BUDGET_S"] - want) < 1e-6 and g["EXP031_AGR"]["budget_s_used"] == want
    with pytest.raises(RuntimeError):
        g = {"EXP031_AGR": {"cfg": c1}, "_AGR_BUDGET_S": 2400.0, "NB_T0": 0.0, "time": type("T", (), {"time": staticmethod(lambda: 27001.0)})}
        exec("if True:\n" + AG.LATE_NEW, g)
    with pytest.raises(AssertionError):
        AG.cfg_of({"scope": "all", "late": True})


def test_our_own_ranker_changes_the_files_table_two_comment_lines_and_the_dataset_and_lets_an_own_build_carry_the_step():
    rk = "own1"
    if not (AG.RANKERS[rk] / "MANIFEST.json").is_file():
        pytest.skip("our ranker is not trained on this machine")
    import vt_port as VT
    o = {"scope": "all", "v": 2, "parents": 32, "budget_s": 2400.0, "late": True}
    r = {**o, "ranker": rk}
    fo, fp = AG.files_of(r), AG.files_of(o)
    assert fp == AG.FILES and sorted(fo) == sorted(fp) and all(tuple(fo[n]) == tuple(fp[n]) for n in fp if n != AG.RANKER_FILE) and fo[AG.RANKER_FILE][1] != fp[AG.RANKER_FILE][1]
    assert AG.slug_of(r) == "menoobedrosian/exp031-analog-own1" and AG.slug_of(o) == AG.SLUG and AG.ranker_of(o) is None
    d = AG.local_of(r)                                       # the local dataset folder holds exactly these files (the public ranker file is not among them)
    assert sorted(p.name for p in d.iterdir() if p.name != "dataset-metadata.json") == sorted(fo)
    for n, (size, sha) in fo.items():
        raw = (d / n).read_bytes()
        assert len(raw) == size and hashlib.sha256(raw).hexdigest() == sha
    # the text is the plain build's with the configuration, the files table and two comment lines changed
    a, b = AG.body_text(o), AG.body_text(r)
    note = AG.RANKER_NOTE % {"ranker": rk, "ranker_sha": fo[AG.RANKER_FILE][1]}
    tab = lambda f: repr({k: tuple(v) for k, v in sorted(f.items())})
    assert b.count(note) == 1 and b.count(tab(fo)) == a.count(tab(fp)) >= 1 and fp[AG.RANKER_FILE][1] not in b
    assert b.replace(note, "").replace(repr(AG.cfg_of(r)), repr(AG.cfg_of(o))).replace(tab(fo), tab(fp)) == a
    for bad in ({"ranker": "x"}, {**r, "tower": True}, {"ranker": rk}):
        with pytest.raises(AssertionError):
            AG.cfg_of(bad)
    if not (VT.SRC2.is_file() and VT.OWN_FILE.is_file()):
        return
    # an own build may carry the step with our ranker only, and never mounts the public ranker's dataset
    own = {"cell": 2, "lp": "own2", "pid": "pid1", "rule": {"c1": 0.8, "c": 0.3}}
    sp = VT.spec({**own, "agr": r})
    assert sp["datasets"][-2:] == [AG.slug_of(r), AG.LIB_SLUG] and AG.SLUG not in sp["datasets"] and sp["datasets"][:-2] == VT.spec(own)["datasets"]
    assert sp["agr"]["ranker"] == rk and sp["agr"]["files"] == {k: list(v) for k, v in fo.items()} and sp["agr"]["cfg"]["ranker"] == rk
    with pytest.raises(AssertionError):
        VT.spec({**own, "agr": o})
    t0, t1 = VT.cell_text(lambda t: t, own), VT.cell_text(lambda t: t, {**own, "agr": r})
    assert t1.startswith(t0) and t1[len(t0):] == b
