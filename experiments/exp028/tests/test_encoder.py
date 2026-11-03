"""EXP028 tests for `--encoder {e1,e2,ee}` in gen/gen_lib.py and gen/evaluate.py (DECISIONS 31; CPU only, FRIGID venv, about 2-3 minutes, no GPU, no label use beyond the oracle formula).

    PYTHONPATH=$repo:$repo/experiments/exp028:$repo/experiments/exp028/prep:$repo/experiments/exp028/gen:$F/src LD_LIBRARY_PATH=$D/venv/extra_lib \
        $D/venv/bin/python experiments/exp028/tests/test_encoder.py          (unittest)

Checks: (1) the constructor refuses an unknown encoder and e2 / ee without an E2 checkpoint; (2) with the real E2 `best.pt` (`e2/run1/best.pt`) the e2 mode of `Generator.spectrum_item` /
`predict_fp` returns exactly what `E2` returns, and ignores the formula; (3) the ee mode is the mean of the two probability vectors where both encoders read a spectrum, E2 alone where E1 cannot,
E1 alone where E2 cannot, and None when neither can; the order of the items is kept; (4) the default e1 mode is untouched (`tests/test_fusion.py` holds the bit-exact golden check);
(5) `evaluate.py --encoder e2` end to end on the 3-molecule fixture `_tiny_fusion` (g_hold_m only): the records carry `"encoder": "e2"`, the fingerprint handed to the decoder is E2's binarised
probability, a directory started in one encoder refuses another, `--encoder ee` without `--mist` is refused, and `score.py` reads the output.
"""
from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""          # CPU only, before torch is imported
os.environ.setdefault("OMP_NUM_THREADS", "8")
os.environ.setdefault("MKL_NUM_THREADS", "8")
HERE = Path(__file__).resolve().parent
EXP = HERE.parent
REPO = EXP.parents[1]
for p in (REPO, EXP, EXP / "prep", EXP / "gen", HERE):
    sys.path.insert(0, str(p))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
TINY = "_tiny_fusion"
E2CK = D28 / "e2/run1/best.pt"
MIST = D28 / "assets/frigid_ckpt/mist_msg.pt"
DLM = D28 / "assets/dlm_inference.ckpt"
TOK = D28 / "token_models/ngb_corpus.joblib"
THRESH = 0.187
WORK = D28 / "tests_encoder"                                                                  # outputs live in the data tree, never /tmp


def first_spectra(n=3):
    te = pd.read_parquet(D28 / f"evalsets/{TINY}/test.parquet")
    return [dict(mz=np.asarray(r.ms2_mzs, float), inten=np.asarray(r.ms2_normalized_intensities, float), prec=float(r.precursor_mz), adduct=r.adduct, inst=r.instrument_type)
            for r in te.head(n).itertuples(index=False)]


def bare_generator(mode, e2=None):
    """A Generator without its decoder (the combination logic does not touch it): fields set by hand, E1 replaced by stubs by the caller."""
    import gen_lib as G
    g = G.Generator.__new__(G.Generator)
    g.encoder_mode, g.e2, g.device = mode, e2, "cpu"
    return g


class Constructor(unittest.TestCase):
    def test_refuses_bad_arguments(self):
        import gen_lib as G
        with self.assertRaises(ValueError):
            G.Generator("x", "y", "z", .2, device="cpu", encoder="e3")
        for mode in ("e2", "ee"):
            with self.assertRaises(ValueError):
                G.Generator("x", "y", "z", .2, device="cpu", encoder=mode)      # no e2_ckpt: refused before any file is read


class E2Mode(unittest.TestCase):
    def test_wiring_equals_E2(self):
        from encoder_e2 import E2
        e2 = E2(str(E2CK), device="cpu")
        g = bare_generator("e2", e2)
        sp = first_spectra(3)
        items = [g.spectrum_item("C99H99", s["mz"], s["inten"], s["prec"], s["adduct"], s["inst"]) for s in sp]
        ref = [e2.spectrum_item(None, s["mz"], s["inten"], s["prec"], s["adduct"], s["inst"]) for s in sp]
        self.assertTrue(all(i is not None for i in items))
        for a, b in zip(items, ref):
            np.testing.assert_array_equal(a["spec"], b["spec"])
            self.assertEqual((a["adduct"], a["instr"]), (b["adduct"], b["instr"]))
        pa, pb = g.predict_fp(items), e2.predict_fp(ref)
        np.testing.assert_allclose(pa, pb, rtol=1e-3, atol=1e-5)               # not bit-exact: E2 on CPU varies at 1e-5 between two identical calls (thread-order reductions)
        self.assertEqual(pa.shape, (3, 4096))
        self.assertTrue(np.isfinite(pa).all() and (pa >= 0).all() and (pa <= 1).all())


class EEMode(unittest.TestCase):
    """Stub encoders with a readability rule on the first intensity x: E1 cannot read x >= 5, E2 cannot read x < 0 or x >= 10; E1's probability is x / 2, E2's is x."""
    def setUp(self):
        class StubE2:
            def spectrum_item(self, formula, mz, inten, prec, adduct, inst="unknown"):
                return None if inten[0] < 0 or inten[0] >= 10 else {"v": float(inten[0])}

            def predict_fp(self, items, batch=64):
                return np.stack([np.full(4096, it["v"], np.float32) for it in items]) if items else np.zeros((0, 4096), np.float32)
        self.g = bare_generator("ee", StubE2())
        self.g._e1_item = lambda f, mz, inten, prec, adduct, inst="unknown": None if inten[0] >= 5 else {"w": float(inten[0]) / 2}
        self.g._e1_predict = lambda items, batch=64: np.stack([np.full(4096, it["w"], np.float32) for it in items]) if items else np.zeros((0, 4096), np.float32)

    def item(self, x):
        return self.g.spectrum_item("C1", np.array([100.]), np.array([x]), 200., "[M+H]+", "timsTOF")

    def test_combination_rule(self):
        both, only2, only1, neither = self.item(.4), self.item(6.), self.item(-.2), self.item(11.)
        self.assertEqual(both, ({"w": .2}, {"v": .4}))
        self.assertIsNone(only2[0]); self.assertEqual(only2[1], {"v": 6.})      # E1 cannot, E2 can
        self.assertEqual(only1[0], {"w": -.1}); self.assertIsNone(only1[1])     # E2 cannot, E1 can
        self.assertIsNone(neither)                                              # neither can: the spectrum is unreached
        p = self.g.predict_fp([only2, both, only1])                            # the order of the items is kept
        self.assertEqual(p.shape, (3, 4096)); self.assertEqual(p.dtype, np.float32)
        np.testing.assert_allclose(p[0], 6.)                                    # E2 alone
        np.testing.assert_allclose(p[1], 0.5 * (0.2 + 0.4))                     # mean
        np.testing.assert_allclose(p[2], -0.1)                                  # E1 alone
        self.assertEqual(self.g.predict_fp([]).shape, (0, 4096))


class EvaluateEndToEnd(unittest.TestCase):
    def test_e2_cli(self):
        import shutil
        import torch
        import evaluate as E
        import score as SC
        torch.set_num_threads(int(os.environ["OMP_NUM_THREADS"]))
        out = WORK / "e2_tiny"
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        base = ["evaluate.py", "--set", TINY, "--hyp", "oracle", "--dlm", str(DLM), "--token-model", str(TOK), "--threshold", str(THRESH), "--out", str(out),
                "--max-attempts", "16", "--n-required", "2", "--max-hyps", "1", "--device", "cpu"]
        fps = []
        orig_run = __import__("gen_lib").Generator.run

        def spy(self, fp, form, seed, **kw):
            fps.append(np.array(fp, copy=True))
            return orig_run(self, fp, form, seed, **kw)
        old = sys.argv
        G = __import__("gen_lib")
        G.Generator.run = spy
        try:
            sys.argv = base + ["--encoder", "e2", "--e2", str(E2CK)]
            E.main()
            recs = [json.loads(l) for l in (out / "cands_0.jsonl").read_text().splitlines() if l.strip()]
            self.assertEqual(len(recs), 3)
            self.assertTrue(all(r.get("encoder") == "e2" for r in recs))
            self.assertTrue(all(r["status"] == "ok" for r in recs), [r["status"] for r in recs])
            self.assertEqual(sum(len(r["runs"]) for r in recs), len(fps))
            from encoder_e2 import E2
            e2 = E2(str(E2CK), device="cpu")
            te = pd.read_parquet(D28 / f"evalsets/{TINY}/test.parquet")
            r0 = recs[0]
            sid = r0["runs"][0]["spectrum"]
            row = te[te.spectrum_id.astype(str) == sid].iloc[0]
            ref = e2.predict_fp([e2.spectrum_item(None, np.asarray(row.ms2_mzs, float), np.asarray(row.ms2_normalized_intensities, float), row.precursor_mz, row.adduct, row.instrument_type)])[0]
            np.testing.assert_allclose(fps[0], ref, rtol=1e-3, atol=1e-5)       # the decoder was handed E2's probabilities (binarised inside run()); batch of 2 vs 1 differs at 1e-6
            self.assertLessEqual(abs(r0["runs"][0]["on_bits"] - int((ref >= THRESH).sum())), 1)
            # one encoder per directory
            sys.argv = base + ["--encoder", "e1", "--mist", str(MIST), "--mist-kind", "released"]
            with self.assertRaises(SystemExit):
                E.main()
            # ee without E1 is refused before any model is built
            sys.argv = [a if a != str(out) else str(WORK / "ee_refused") for a in base] + ["--encoder", "ee", "--e2", str(E2CK)]
            with self.assertRaises(SystemExit):
                E.main()
            sys.argv = ["score.py", "--set", TINY, "--cands", str(out), "--name", "test"]
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()):
                SC.main()
            s = json.loads((out / "score_test.json").read_text())
            self.assertEqual(s["molecules"]["n"], 3)
        finally:
            G.Generator.run = orig_run
            sys.argv = old


if __name__ == "__main__":
    unittest.main(verbosity=2)
