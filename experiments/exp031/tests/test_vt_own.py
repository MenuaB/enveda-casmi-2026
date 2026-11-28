"""build_vt_own: the merge rules and the tier layout, on hand-made records (no RDKit, no data files)."""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_vt_own as B  # noqa: E402


def code(p, t, j):
    return (p << B.P_SHIFT) | (t << B.T_SHIFT) | j


def records():
    # (identity, parent, transform, match, mass, SMILES)
    rows = [("BBBBBBBBBBBBBB", 7, 3, 0, 60.0, "CCO"),      # second parent of B: later code, its SMILES and mass must lose
            ("BBBBBBBBBBBBBB", 2, 5, 1, 60.0000001, "OCC"),  # first product of B
            ("AAAAAAAAAAAAAA", 9, 0, 0, 30.0, "CO"),
            ("CCCCCCCCCCCCCC", 4, 1, 0, 60.0000001, "CCN"),  # same mass as B: after B (parent 4 > parent 2)
            ("PPPPPPPPPPPPPP", 5, 2, 0, 10.0, "C"),          # a pool structure: removed, kept as a hit
            ("PPPPPPPPPPPPPP", 6, 2, 0, 10.0, "C"),
            ("DDDDDDDDDDDDDD", 1, 44, 63, 5.0, "N")]
    key = np.array([r[0] for r in rows], "S14"); cd = np.array([code(*r[1:4]) for r in rows], np.uint64); mass = np.array([r[4] for r in rows])
    tfm = np.array([1 << r[2] for r in rows], np.uint64); smi = [r[5].encode() for r in rows]
    nocc = np.array([1, 2, 1, 1, 1, 3, 1], np.uint16)       # B's first parent gives it twice, the second P parent three times
    return key, cd, mass, tfm, np.array([len(s) for s in smi], np.uint32), np.frombuffer(b"".join(smi), np.uint8), nocc


def test_merge_rules():
    key, cd, mass, tfm, slen, blob, nocc = records()
    pool = np.array([b"ZZZZZZZZZZZZZZ", b"", b"PPPPPPPPPPPPPP", b"PPPPPPPPPPPPPP"], "S14")
    g = B.merge_arrays(key, cd, mass, tfm, nocc, pool); rep, o = g["rep"], g["order"]
    assert [key[r].decode()[0] for r in rep[o]] == ["D", "A", "B", "C"]                      # mass order, tie B/C by first product
    assert g["nparents"][o].tolist() == [1, 1, 2, 1] and g["npar"][o].tolist() == [1, 1, 3, 1]      # npar counts products, not parents
    assert g["tfmask"][o].tolist() == [1 << 44, 1, (1 << 3) | (1 << 5), 1 << 1]
    assert mass[rep[o]].tolist() == [5.0, 30.0, 60.0000001, 60.0000001]                      # B keeps its first product's mass
    assert int(g["in_pool"].sum()) == 1 and g["pool_row"][g["in_pool"]].tolist() == [2]       # lowest pool row of the identity
    assert int((g["mass_spread"] > 1e-9).sum()) == 1


def test_layout_round_trip(tmp_path):
    key, cd, mass, tfm, slen, blob, nocc = records()
    g = B.merge_arrays(key, cd, mass, tfm, nocc, np.array([b"PPPPPPPPPPPPPP"], "S14")); rep, o = g["rep"], g["order"]
    start = np.cumsum(slen.astype(np.int64)) - slen
    B.write_tier(tmp_path, ["t%d" % i for i in range(45)], mass[rep[o]], start[rep[o]], slen[rep[o]], blob, g["npar"][o] + 70000, g["tfmask"][o])
    t = B.read_tier(tmp_path)
    assert {k: str(v.dtype) for k, v in t.items()} == dict(mass="float64", off="uint64", smiles="uint8", pc="uint8", npar="uint16", tfmask="uint64")
    assert B.tier_rows(t, 0, 4) == ["N", "CO", "OCC", "CCN"] and B.tier_rows(t, 2, 3) == ["OCC"]
    assert len(t["off"]) == 5 and int(t["off"][-1]) == len(t["smiles"]) == 9
    assert t["npar"].tolist() == [65535] * 4 and t["pc"].tolist() == [0] * 4                  # npar is clipped, not wrapped
    assert json.loads((tmp_path / "vt_tf_names.json").read_text())[44] == "t44"


def test_key_words_order():
    k = np.array([b"ABCDEFGHIJKLMN", b"ABCDEFGHIJKLMM", b"ABCDEFGHAAAAAA", b"ZAAAAAAAAAAAAA", b"AAAAAAAAAAAAAZ"], "S14")
    hi, lo = B.key_words(k)
    assert np.lexsort((lo, hi)).tolist() == np.argsort(k, kind="stable").tolist()


def test_input_root_is_refused():
    try:
        B.load_table(B.CODE_SRC)
    except AssertionError as e:
        assert "input root" in str(e)
    else:
        raise AssertionError("an input root was accepted as code dir")
