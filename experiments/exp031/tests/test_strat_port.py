"""EXP031 STRAT (strat_port.py): the public weak-group rule at the end of the forward re-rank cell."""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fwd_port as FW  # noqa: E402
import strat_port as ST  # noqa: E402

pd = pytest.importorskip("pandas")
needs_src = pytest.mark.skipif(not ST.SRC.is_file(), reason="the pinned public notebook is not on this machine")


@needs_src
def test_the_helper_is_the_pinned_public_cell_verbatim():
    h = ST.helper_text()
    assert hashlib.sha256(h.encode()).hexdigest() == ST.HELPER_CELL[1] or hashlib.sha256((h.rstrip("\n") + "\n").encode()).hexdigest() == ST.HELPER_CELL[1]
    t = ST.text(True)
    assert t.count(h) == 1 and t.count(ST.MARK) == 1 and t.index(h) < t.index("EXP031_STRAT = ")
    ST.rule_checked()


def test_the_options_are_group_and_snapshot_only():
    assert ST.cfg_of(True) == ST.cfg_of(None) == ST.cfg_of({}) == {**ST.CFG_BASE, "snapshots": ["submission_before_doc.csv", "submission_before_fwd.csv"]}
    assert ST.cfg_of({"snap": "fwd"})["snapshots"] == ["submission_before_fwd.csv"] and ST.cfg_of({"group": "nonweak"})["group"] == "nonweak"
    assert ST.cfg_of({"group": "weakany"})["group"] == "weakany"
    for bad in ({"lib_tau": 0.9}, {"snap": "vt"}, {"group": "all"}):
        with pytest.raises(AssertionError):
            ST.cfg_of(bad)


@needs_src
def test_a_build_without_the_option_keeps_its_cell_and_one_with_it_gets_the_text_at_the_end():
    plain = FW.body_text({})
    assert ST.MARK not in plain and "strat" not in FW.cfg_of({}) and "strat" not in FW.cfg_of({"gl_na": True})
    for opts, st in (({"strat": True}, True), ({"strat": {"snap": "fwd"}}, {"snap": "fwd"}), ({"gl_na": True, "strat": True}, True)):
        base = FW.body_text({k: v for k, v in opts.items() if k != "strat"})
        got = FW.body_text(opts)
        cfg = FW.cfg_of(opts)
        assert cfg["strat"] == ST.cfg_of(st) and got.endswith(ST.text(st)) and got.count(ST.MARK) == 1
        # the re-rank's own text differs only by the configuration it prints (the strat entry)
        head = got[:got.index(ST.MARK)]
        assert head.replace(repr(cfg), repr(FW.cfg_of({k: v for k, v in opts.items() if k != "strat"}))).rstrip("\n") == base.rstrip("\n")
    for bad in ({"strat": True, "deep": 100}, {"strat": True, "mirror_lam": 1.0}, {"strat": True, "probe": {"mode": "rank", "k": 2}}):
        with pytest.raises(AssertionError):
            FW.cfg_of(bad)


def _run(tmp_path, opts, drop=()):
    """Six molecules: a, b weak; c has a library match; d was changed by the external library; e has a negative spectrum; f weak with an untouched list."""
    root = tmp_path / "work"; comp = tmp_path / "comp"; root.mkdir(parents=True); comp.mkdir(parents=True)
    ids = list("abcdef")
    csv = lambda name, lists: pd.DataFrame({"molecule_id": ids, "smiles": [";".join(lists[m]) for m in ids]}).to_csv(root / name, index=False)
    bvt = {m: [f"{m}1", f"{m}2", f"{m}3"] for m in ids}
    pre = dict(bvt); pre["d"] = ["d2", "d1", "d3"]                      # the external library moved d's rank 1
    bdoc = dict(bvt); bdoc["c"] = ["c1", "cX", "c2", "c3"]              # the tier added a row outside the weak group
    bfwd = {m: [l[1], l[0]] + l[2:] for m, l in bdoc.items()}; bfwd["f"] = bdoc["f"]      # the documentation step swapped ranks 1 and 2 (not f)
    fin = {m: l[:1] + l[1:][::-1] for m, l in bfwd.items()}; fin["f"] = bfwd["f"]         # the forward step re-ordered the rest (not f)
    for name, lists in (("submission_before_vt.csv", bvt), ("submission_pre_apex_extlib.csv", pre), ("submission_before_doc.csv", bdoc),
                        ("submission_before_fwd.csv", bfwd), ("submission.csv", fin)):
        if name not in drop:
            csv(name, lists)
    pd.DataFrame({"molecule_id": ids, "library_max": [0.1, 0.5, 0.9, 0.2, 0.3, 0.0]}).to_parquet(root / "frozen_candidate_evidence.parquet", index=False)
    pd.DataFrame({"molecule_id": ids + ["e"], "ionization_mode": ["positive"] * 6 + ["negative"]}).to_parquet(comp / "test.parquet", index=False)
    g = {"ROOT": root, "COMP": comp, "pd": pd, "time": time, "json": json, "os": os, "Path": Path}
    exec(compile(ST.text(opts), "strat", "exec"), g)
    out = dict(pd.read_csv(root / "submission.csv", dtype=str, keep_default_na=False).values)
    rc = json.loads((root / "exp031_strat_receipt.json").read_text())
    j = lambda d: {m: ";".join(l) for m, l in d.items()}
    return out, rc, j(fin), j(bdoc), j(bfwd), root


@needs_src
def test_weak_molecules_get_the_list_from_before_the_late_steps_and_the_others_keep_theirs(tmp_path):
    out, rc, fin, bdoc, bfwd, root = _run(tmp_path, True)
    assert rc["status"] == "applied" and rc["snapshot"] == "submission_before_doc.csv" and rc["weak"] == 3 and rc["molecules"] == 6
    assert rc["lists"] == {"picked": 3, "changed": 2, "rank1": 2, "rank2": 2, "rank3": 2, "missing": 0} and rc["weak_snapshot_differs_from_tier_input"] == 0
    assert all(out[m] == bdoc[m] for m in "abf") and all(out[m] == fin[m] for m in "cde")
    assert dict(pd.read_csv(root / "submission_before_strat.csv", dtype=str, keep_default_na=False).values) == fin


@needs_src
def test_the_other_snapshot_and_the_mirror_group(tmp_path):
    out, rc, fin, bdoc, bfwd, _ = _run(tmp_path / "a", {"snap": "fwd"})
    assert rc["snapshot"] == "submission_before_fwd.csv" and all(out[m] == bfwd[m] for m in "abf") and all(out[m] == fin[m] for m in "cde") and rc["lists"]["rank1"] == 0
    out, rc, fin, bdoc, bfwd, _ = _run(tmp_path / "b", {"group": "nonweak"})
    assert rc["lists"]["picked"] == 3 and all(out[m] == bdoc[m] for m in "cde") and all(out[m] == fin[m] for m in "abf")


@needs_src
def test_fallbacks_fail_closed(tmp_path):
    # the documentation step left no backup: the list from before the forward re-rank is the list from before both
    out, rc, fin, bdoc, bfwd, _ = _run(tmp_path / "a", True, drop=("submission_before_doc.csv",))
    assert rc["status"] == "applied" and rc["snapshot"] == "submission_before_fwd.csv" and all(out[m] == bfwd[m] for m in "abf")
    # no backup at all: nothing to undo, the list stays
    out, rc, fin, *_ = _run(tmp_path / "b", True, drop=("submission_before_doc.csv", "submission_before_fwd.csv"))
    assert rc["status"].startswith("applied: no late step") and out == fin
    # no list from before the tier: the stratum cannot be rebuilt, the list stays
    out, rc, fin, *_ = _run(tmp_path / "c", True, drop=("submission_before_vt.csv",))
    assert rc["status"].startswith("not applied") and out == fin


@needs_src
def test_the_wider_group_adds_the_molecules_with_a_negative_spectrum_and_leaves_every_other_build_text_alone(tmp_path):
    # e has no library match, its rank 1 was left alone by the external library, and one of its spectra is negative: outside 'weak', inside 'weakany'
    out, rc, fin, bdoc, bfwd, _ = _run(tmp_path, {"group": "weakany"})
    assert rc["status"] == "applied" and rc["weak"] == 3 and rc["lists"]["picked"] == 4 and rc["weakany"] == {"picked": 4, "not_all_positive": 1}
    assert all(out[m] == bdoc[m] for m in "abfe") and all(out[m] == fin[m] for m in "cd")
    assert ST.text({"group": "weakany"}).count(ST.PICK_OLD) == 0 and "_st_any" in ST.text({"group": "weakany"})
    for o in (True, {"snap": "fwd"}, {"group": "nonweak"}):
        assert ST.text(o).count(ST.PICK_OLD) == 1 and "_st_any" not in ST.text(o) and "weakany" not in ST.text(o).split(ST.MARK)[1].replace("'weakany'", "")
