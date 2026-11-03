"""EXP028 tests for gen/decide_variants.py (harness venv, seconds, synthetic inputs only; no evaluation set is read).

    PYTHONPATH=$repo/experiments/exp028/gen CASMI_Experiment_015/venv/bin/python -I experiments/exp028/tests/test_decide_variants.py
"""
import json
import shutil
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import decide_variants as V  # noqa: E402

WORK = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/tests_decide")     # outputs live in the data tree, never /tmp


def sc(top25, n=500):
    return {"identities": {"n": n, "top25": top25}}


class Fusion(unittest.TestCase):
    def test_rule(self):
        self.assertEqual(V.decide_fusion(sc(100), sc(101))["chosen_fusion"], "mean")
        self.assertEqual(V.decide_fusion(sc(100), sc(100))["chosen_fusion"], "pool")      # a tie keeps pool
        self.assertEqual(V.decide_fusion(sc(101), sc(100))["chosen_fusion"], "pool")
        with self.assertRaises(SystemExit):
            V.decide_fusion(sc(1, 500), sc(1, 499))


class Weight(unittest.TestCase):
    def test_mrr(self):
        self.assertAlmostEqual(V.mrr25([1, 2, 0, 26, 4]), (1 + .5 + .25) / 5)            # rank 0 and ranks above 25 count 0
        self.assertEqual(V.mrr25([]), 0.0)

    def test_choice_and_ties(self):
        ids = {f"m{i}": i for i in range(4)}
        r = {0.0: {"m0": 1, "m1": 0, "m2": 0, "m3": 0}, 0.5: {"m0": 1, "m1": 0, "m2": 0, "m3": 0}, 1.0: {"m0": 1, "m1": 2, "m2": 0, "m3": 0}, 2.0: {"m0": 1, "m1": 2, "m2": 0, "m3": 0}}
        d = V.decide_weight(r, set(ids))
        self.assertEqual(d["chosen_w"], 1.0)                                              # best MRR; the smaller of the tied non-zero weights
        r[1.0] = dict(r[0.0]); r[2.0] = dict(r[0.0])
        self.assertEqual(V.decide_weight(r, set(ids))["chosen_w"], 0.0)                   # all tied: w = 0

    def test_only_clean_molecules_count(self):
        # m1 is the only molecule on which w = 2 beats w = 0, and it is not Mirror-clean: the choice must stay 0
        r = {0.0: {"m0": 1, "m1": 0}, 2.0: {"m0": 1, "m1": 1}}
        self.assertEqual(V.decide_weight(r, {"m0"})["chosen_w"], 0.0)
        self.assertEqual(V.decide_weight(r, {"m0", "m1"})["chosen_w"], 2.0)
        self.assertEqual(V.decide_weight(r, {"m0", "m1"})["molecules_clean"], 2)

    def test_errors(self):
        with self.assertRaises(SystemExit):
            V.decide_weight({0.0: {"a": 1}, 1.0: {"b": 1}}, {"a", "b"})                   # different molecule sets
        with self.assertRaises(SystemExit):
            V.decide_weight({0.0: {"a": 1}}, {"zzz"})                                       # no clean molecule scored


class Cli(unittest.TestCase):
    def test_mirror_w_cli_and_missing_weight(self):
        import pandas as pd
        shutil.rmtree(WORK, ignore_errors=True)
        for w, ranks in ((0, [1, 0, 3]), (0.5, [1, 2, 3]), (1, [1, 2, 3]), (2, [0, 2, 3])):
            d = WORK / "rerank" / f"w{w:g}"
            d.mkdir(parents=True)
            pd.DataFrame({"molecule_id": ["a", "b", "c"], "rank": ranks}).to_csv(d / "per_molecule_main.csv", index=False)
        flags = WORK / "flags.parquet"
        pd.DataFrame({"molecule_id": ["a", "b", "c"], "truth_key": ["x", "y", "z"], "subset_seen": [False] * 3, "msg_seen": [False, False, True], "mirror_clean": [True, True, False]}).to_parquet(flags)
        out = WORK / "sel.json"
        self.assertEqual(V.main(["mirror-w", "--rerank", str(WORK / "rerank"), "--flags", str(flags), "--out", str(out)]), 0)
        res = json.loads(out.read_text())
        self.assertEqual(res["molecules_clean"], 2)                                         # c is not clean
        self.assertEqual(res["chosen_w"], 0.5)                                              # clean MRR: w0 1/1 + 0 = .5, w.5 (1 + .5)/2 = .75, w1 .75, w2 .25
        shutil.rmtree(WORK / "rerank" / "w2")
        with self.assertRaises(SystemExit):
            V.main(["mirror-w", "--rerank", str(WORK / "rerank"), "--flags", str(flags)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
