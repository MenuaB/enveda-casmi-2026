"""EXP026 nc_rows tests: A1 set, row construction (dedup, <= 25 distinct, A0's top 5, fill), arms, byte-unchanged rows, fail open."""
import hashlib
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp026/stage"))
import nc_rows as R  # noqa: E402

key = lambda s: s.upper().replace("-", "")     # a toy identity: case / hyphen insensitive


def test_nc_set():
    ad = {"a": {"[M+H]+"}, "b": {"[M-H]-"}, "c": {"[M+NH4]+", "[M-H2O+H]+"}, "d": {"[M+Na]+"}, "e": {"[M-H2O-H]-"}}
    nm = {"a": [300.0], "b": [300.0], "c": [400.0, 400.001, 400.0], "d": [500.0, 500.1], "e": [250.0]}
    nc, bad = R.nc_molecules(ad, nm)
    assert nc == ["c", "e"] and bad == ["d"]


def test_new_row():
    a0 = [f"a{i}" for i in range(25)]
    nc = [f"n{i}" for i in range(30)]
    r = R.new_row(a0, nc, key)
    assert r[:20] == nc[:20] and r[20:25] == a0[:5] and len(r) == 25
    r2 = R.new_row(a0, ["x-1", "X1", "n2"], key)                       # X1 duplicates x-1 by key
    assert r2[:2] == ["x-1", "n2"] and len(r2) == 25 and len(set(map(key, r2))) == 25
    r3 = R.new_row(["a0", "n0"], ["N-0", "n1"], key)                   # A0's n0 duplicates the NC N-0
    assert r3 == ["N-0", "n1", "a0"]
    r4 = R.new_row(a0, [], key)
    assert r4 == a0


def test_arms():
    frame = pd.DataFrame(dict(molecule_id=["m1", "m2", "m3"], smiles=["p;q", "r;s;t", "u"]))
    lists = {"m2": dict(smiles=["n1", "n2"])}
    out, rep = R.apply_arm(frame, lists, ["m2", "m3"], key, "FULL")
    assert out.smiles.tolist()[0] == "p;q" and out.smiles.tolist()[1] == "n1;n2;r;s;t" and out.smiles.tolist()[2] == "u"
    assert rep["replaced"] == 1 and rep["fallback_no_entry"] == 1 and rep["unchanged"] == 1
    assert rep["non_nc_rows_sha256"] == hashlib.sha256(b"m1\tp;q\n").hexdigest()
    o2, r2 = R.apply_arm(frame, lists, ["m2", "m3"], key, "PROBE_A0")
    assert o2.smiles.tolist() == ["C", "r;s;t", "u"] and r2["masked"] == 1
    o3, r3 = R.apply_arm(frame, lists, ["m2", "m3"], key, "PROBE_NC")
    assert o3.smiles.tolist() == ["C", "n1;n2;r;s;t", "u"] and r3["replaced"] == 1


if __name__ == "__main__":
    for f in (test_nc_set, test_new_row, test_arms):
        f(); print("ok", f.__name__)
