"""EXP027 probe_rows tests: filler set, molecule filter, P-TOP1 and P-CAT-FWD rows (no A0 row ever kept, mask counts, fall-back = placeholder), constants tied to EXP021 / EXP026."""
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp027/stage"))
sys.path.insert(0, str(REPO / "experiments/exp026/stage"))
sys.path.insert(0, str(REPO / "experiments"))
import probe_rows as R  # noqa: E402

key = lambda s: s.upper().replace("-", "")     # a toy identity: case / hyphen insensitive


def test_constants_tied_to_upstream():
    import importlib.util
    spec = importlib.util.spec_from_file_location("exp021_probe", REPO / "experiments/exp021/exp021_probe.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert tuple(m.PLACEHOLDERS) == R.FILLERS and len(R.FILLERS) == 24 and len(set(R.FILLERS)) == 24
    import nc_stage
    assert set(nc_stage.MIRROR_ADDUCTS) == set(R.MIRROR_ADDUCTS) and len(R.MIRROR_ADDUCTS) == 8


def test_molecule_filter():
    ad = {"a": {"[M+H]+"}, "b": {"[M-2H2O+H]+"}, "c": {"[M+CH2O2-H]-", "[M+Cl]-"}, "d": {"[M-H2O-H]-"}, "e": {"[M]+", "[M-2H2O+H]+"}}
    assert R.mirror_scorable(ad) == ["a", "c", "e"]
    assert R.numeric_inconsistent({"a": [300.0, 300.001], "b": [300.0, 300.1], "c": [float("nan")]}) == ["b", "c"]


def test_top1_row():
    a0 = [f"a{i}" for i in range(25)]
    r = R.top1_row(a0, key)
    assert r[0] == "a0" and r[1:] == list(R.FILLERS) and len(r) == 25
    r2 = R.top1_row(["cco", "x"], key)                              # rank 1 collides with the filler CCO by key: that filler is dropped
    assert r2[0] == "cco" and "CCO" not in r2[1:] and len(r2) == 24 and len({key(x) for x in r2}) == len(r2)
    assert R.top1_row([], key) == ["C"]
    assert "a1" not in R.top1_row(a0, key)


def test_catfwd_row_never_keeps_a0():
    a0 = [f"a{i}" for i in range(25)]
    stage = ["A-0", "n1", "a3", "N1", "n2"] + [f"n{i}" for i in range(3, 40)]       # A-0 and a3 are A0's by key; N1 duplicates n1
    r = R.catfwd_row(a0, stage, key)
    assert len(r) == 25 and r[:4] == ["n1", "n2", "n3", "n4"] and not ({key(x) for x in r} & {key(x) for x in a0})
    assert len({key(x) for x in r}) == 25
    r2 = R.catfwd_row(a0, ["n1", "a0", "n2"], key)                   # fewer than 25 new: padded with fillers
    assert r2[:2] == ["n1", "n2"] and r2[2:] == list(R.FILLERS)[:23] and len(r2) == 25
    assert R.catfwd_row(a0, ["a0", "A-1"], key) == ["C"]            # nothing new -> placeholder
    assert R.catfwd_row(a0, [], key) == ["C"]
    r3 = R.catfwd_row(a0[:3], ["cco"], key)                          # a filler never repeats an identity already in the row (stage structure cco == filler CCO by key)
    assert r3[0] == "cco" and "CCO" not in r3[1:] and len(r3) == 24 and len({key(x) for x in r3}) == len(r3)


def test_apply_probe():
    frame = pd.DataFrame(dict(molecule_id=["m1", "m2", "m3", "m4"], smiles=["p;q;r", "s;t", "u", "v;w"]))
    lists = {"m1": dict(smiles=["P", "n1", "n2"]), "m2": dict(smiles=["S", "T"]), "m3": dict(smiles=[])}
    o, rep = R.apply_probe(frame, "CATFWD", lists, key)
    rows = [s.split(";") for s in o.smiles]
    assert rows[0][:2] == ["n1", "n2"] and rows[0][2:] == list(R.FILLERS)[:23]
    assert rows[1] == ["C"] and rows[2] == ["C"] and rows[3] == ["C"]
    assert rep["no_stage_entry"] == 2 and rep["rows_fewer_new"] == 1 and rep["rows_no_new"] == 1 and rep["rows_with_real"] == 1 and rep["rows_placeholder_only"] == 3
    assert rep["a0_keys_in_output"] == 0 and rep["rows_25_new"] == 0
    o1, rep1 = R.apply_probe(frame, "TOP1", {}, key)
    assert [s.split(";")[0] for s in o1.smiles] == ["p", "s", "u", "v"] and all(len(s.split(";")) == 25 for s in o1.smiles)
    assert rep1["rows_with_real"] == 4 and o1.molecule_id.tolist() == frame.molecule_id.tolist()
    for s in o1.smiles:                                              # only rank 1 can be real
        assert all(x in R.FILLERS for x in s.split(";")[1:])


if __name__ == "__main__":
    for f in (test_constants_tied_to_upstream, test_molecule_filter, test_top1_row, test_catfwd_row_never_keeps_a0, test_apply_probe):
        f(); print("ok", f.__name__)
