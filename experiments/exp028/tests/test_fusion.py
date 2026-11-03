"""EXP028 tests for G-HOLD-M and `gen/evaluate.py --fusion {pool,mean}` (CPU only, FRIGID venv, about 1.5 minutes, no GPU, no label use beyond the oracle formula).

    PYTHONPATH=$repo:$repo/experiments/exp028:$repo/experiments/exp028/prep:$repo/experiments/exp028/gen:$F/src LD_LIBRARY_PATH=$D/venv/extra_lib \
        $D/venv/bin/python experiments/exp028/tests/test_fusion.py          (unittest; also collected by pytest where that exists)
    ... test_fusion.py --make-fixture                                      (re-creates the 3-molecule fixture set, see below)

Uses the released MIST-MSG (`assets/frigid_ckpt/mist_msg.pt`) and FRIGID-base (`assets/dlm_inference.ckpt`, the stripped released DLM) with the A5 NGBoost token model, threshold .187, on a fixture
of 3 molecules of g_hold_m with the smallest formulas (`evalsets/_tiny_fusion`, written from g_hold_m only; never G-ABS / G-NPX / G-MSG).
Checks: (1) g_hold_m exists and its exclusion check, recomputed from the files, is clean; (2) `--fusion pool` (the default) reproduces the pre-fusion output of `evaluate.py` exactly (the golden file
`tests/golden/pool_tiny_before_fusion.jsonl`, written by the unmodified script; only the two wall-clock fields are masked) and has no `fusion` key; (3) `--fusion mean` makes one run per formula
hypothesis from the binarised mean of the per-spectrum probabilities (the fingerprint handed to the decoder is checked against an independent computation), records `fusion: mean`;
(4) with one spectrum per molecule `mean` equals `pool` exactly; (5) a directory started in one mode refuses the other; (6) `score.py` reads both outputs.
The golden comparison is bit-exact only on the CPU family and thread count it was made with (8 threads); on another CPU type a mismatch in (2) is a numerics difference, not a logic one.
"""
from __future__ import annotations

import json
import os
import re
import sys
import unittest
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""          # CPU only, before torch is imported
os.environ.setdefault("OMP_NUM_THREADS", "8")
os.environ.setdefault("MKL_NUM_THREADS", "8")
HERE = Path(__file__).resolve().parent
EXP = HERE.parent
REPO = EXP.parents[1]
for p in (REPO, EXP, EXP / "prep", EXP / "gen"):
    sys.path.insert(0, str(p))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
TINY = "_tiny_fusion"
GOLDEN = HERE / "golden" / "pool_tiny_before_fusion.jsonl"
MIST = D28 / "assets/frigid_ckpt/mist_msg.pt"
DLM = D28 / "assets/dlm_inference.ckpt"
TOK = D28 / "token_models/ngb_corpus.joblib"
THRESH = 0.187
ARGS = ["--max-attempts", "16", "--n-required", "2", "--max-hyps", "1", "--device", "cpu"]   # one decoder batch per run; oracle formula
WORK = D28 / "tests_fusion"                                                                   # outputs live in the data tree, never /tmp


def make_fixture(n_mol: int = 3) -> Path:
    """The n smallest-formula molecules of g_hold_m (>= 2 spectra by construction), copied as an evaluation set `_tiny_fusion`."""
    src, out = D28 / "evalsets/g_hold_m", D28 / "evalsets" / TINY
    lab = pd.read_parquet(src / "labels.parquet")
    lab["nat"] = [sum(int(n) if n else 1 for _, n in re.findall(r"([A-Z][a-z]?)(\d*)", f)) for f in lab.formula]
    keep = lab.sort_values(["nat", "molecule_id"]).head(n_mol).molecule_id.tolist()
    out.mkdir(parents=True, exist_ok=True)
    for f in ("test", "labels", "strata"):
        df = pd.read_parquet(src / f"{f}.parquet")
        df = df[df.molecule_id.isin(keep)].sort_values("molecule_id", kind="mergesort").reset_index(drop=True)
        df.to_parquet(out / f"{f}.parquet", index=False)
    return out


def mask_clock(text: str) -> str:
    """The only fields of a candidate line that are wall-clock: `secs` (per molecule) and `gen_time` (per run)."""
    return re.sub(r', "secs": [0-9.eE+-]+', "", re.sub(r', "gen_time": [0-9.eE+-]+', "", text))


_SHARED = {}


def shared_generator():
    """One CPU Generator for all runs in this process (loading the 1.3 GB decoder twice would eat the time budget)."""
    if "gen" not in _SHARED:
        import torch
        torch.set_num_threads(int(os.environ["OMP_NUM_THREADS"]))
        import gen_lib as G
        _SHARED["gen"] = G.Generator(str(MIST), str(DLM), str(TOK), THRESH, device="cpu", enc_kw=G.RELEASED_ENC_KW)
    return _SHARED["gen"]


def run_evaluate(out: Path, *extra, record_fp=None) -> list:
    """evaluate.py main() in-process with the shared Generator; returns the parsed records. `record_fp` collects (fp_prob, formula, seed) handed to Generator.run."""
    import evaluate as E
    gen = shared_generator()
    orig_gen_cls, orig_run = E.G.Generator, gen.run
    E.G.Generator = lambda *a, **k: gen
    if record_fp is not None:
        def run(fp, form, seed, **kw):
            record_fp.append((np.array(fp, copy=True), form, seed))
            return orig_run(fp, form, seed, **kw)
        gen.run = run
    argv = ["evaluate.py", "--set", TINY, "--hyp", "oracle", "--mist", str(MIST), "--mist-kind", "released", "--dlm", str(DLM), "--token-model", str(TOK),
            "--threshold", str(THRESH), "--out", str(out), *ARGS, *extra]
    old_argv = sys.argv
    sys.argv = argv
    try:
        E.main()
    finally:
        sys.argv = old_argv
        E.G.Generator = orig_gen_cls
        gen.run = orig_run
    return [json.loads(l) for l in (out / "cands_0.jsonl").read_text().splitlines() if l.strip()]


def run_score(out: Path) -> dict:
    """gen/score.py main() unchanged, on a candidates directory (it reads the labels of the fixture set)."""
    import contextlib
    import io
    import score as SC
    old_argv = sys.argv
    sys.argv = ["score.py", "--set", TINY, "--cands", str(out), "--name", "test"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            SC.main()
    finally:
        sys.argv = old_argv
    return json.loads((out / "score_test.json").read_text())


class HoldM(unittest.TestCase):
    def test_hold_m_clean(self):
        import build_hold_m as B
        res = B.verify()
        self.assertTrue(res["all_clean"], res)
        self.assertEqual(res["identities"], res["molecules"])
        self.assertLessEqual(res["identities"], 500)
        self.assertGreater(res["identities"], 0)
        man = json.loads((D28 / "evalsets/g_hold_m/manifest.json").read_text())
        self.assertEqual(man["seed"], 28)
        self.assertEqual(man["spectra"], res["spectra"])
        # a set evaluate.py can load like g_hold: same three files, the competition columns, labels one row per molecule
        te = pd.read_parquet(D28 / "evalsets/g_hold_m/test.parquet")
        gh = pd.read_parquet(D28 / "evalsets/g_hold/test.parquet", columns=None).head(1)
        self.assertEqual(list(te.columns), list(gh.columns))
        lab = pd.read_parquet(D28 / "evalsets/g_hold_m/labels.parquet")
        self.assertEqual(set(lab.molecule_id), set(te.molecule_id))
        self.assertTrue({"molecule_id", "truth_key", "truth_smiles", "formula"} <= set(lab.columns))
        self.assertTrue(te.groupby("molecule_id").size().between(2, 4).all())


class Fusion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (D28 / "evalsets" / TINY / "test.parquet").exists():
            make_fixture()
        WORK.mkdir(parents=True, exist_ok=True)
        cls.root = WORK / "run"
        import shutil
        shutil.rmtree(cls.root, ignore_errors=True)
        cls.root.mkdir(parents=True)

    def test_a_pool_is_unchanged(self):
        out = self.root / "pool"
        recs = run_evaluate(out, "--max-spectra", "2")
        text = mask_clock((out / "cands_0.jsonl").read_text())
        self.assertEqual(text, GOLDEN.read_text(), "--fusion pool (default) no longer reproduces the pre-fusion output")
        for r in recs:
            self.assertNotIn("fusion", r)                                 # pool records are byte-identical to the old format: no new key
            self.assertEqual(len(r["runs"]), r["n_spectra_supported"])     # one run per spectrum x hypothesis
        sc = run_score(out)
        self.assertEqual((sc["molecules"]["n"], sc["molecules"]["reached"]), (3, 3))

    def test_b_mean_semantics(self):
        import evaluate as E
        gen = shared_generator()
        te = pd.read_parquet(D28 / "evalsets" / TINY / "test.parquet")
        lab = pd.read_parquet(D28 / "evalsets" / TINY / "labels.parquet").set_index("molecule_id")
        rec_fp = []
        out = self.root / "mean"
        recs = run_evaluate(out, "--max-spectra", "2", "--fusion", "mean", record_fp=rec_fp)
        self.assertEqual(len(recs), 3)
        self.assertEqual(len(rec_fp), 3)                                   # ONE decoder run per molecule (one hypothesis), not one per spectrum
        for r, (fp, form, seed) in zip(recs, rec_fp):
            self.assertEqual(r["status"], "ok")
            self.assertEqual(r["fusion"], "mean")
            self.assertEqual(len(r["runs"]), 1)
            run = r["runs"][0]
            self.assertEqual((run["hyp"], run["fusion"], run["n_fused"]), (0, "mean", 2))
            self.assertEqual(len(run["spectra"]), 2)
            self.assertTrue(r["cands"])
            # the fingerprint given to the decoder = mean of the per-spectrum probabilities of exactly the selected spectra (adduct priority, then file order)
            rows = te[te.molecule_id == r["mid"]].copy()
            rows["_pri"] = rows.adduct.map(E.G.ADDUCT_PRIORITY).fillna(9)
            rows["_ord"] = np.arange(len(rows))
            rows = rows.sort_values(["_pri", "_ord"], kind="mergesort").head(2)
            self.assertEqual([str(s) for s in rows.spectrum_id], run["spectra"])
            items = [gen.spectrum_item(lab.loc[r["mid"], "formula"], np.asarray(x.ms2_mzs, float), np.asarray(x.ms2_normalized_intensities, float), x.precursor_mz, x.adduct,
                                       x.instrument_type) for x in rows.itertuples(index=False)]
            fps = gen.predict_fp(items)
            np.testing.assert_allclose(fp, fps.mean(0), rtol=1e-5, atol=1e-6)
            self.assertEqual(run["on_bits"], int((fps.mean(0) >= THRESH).sum()))   # binarised AFTER averaging
            self.assertEqual(form, lab.loc[r["mid"], "formula"])
            self.assertTrue(all(c[2] >= 1 for c in r["cands"]))
        sc = run_score(out)                                                # score.py reads the mean output unchanged
        self.assertEqual((sc["molecules"]["n"], sc["molecules"]["reached"]), (3, 3))
        self.assertTrue(all(len(c) == 5 for r in recs for c in r["cands"]))

    def test_c_one_spectrum_mean_equals_pool(self):
        a = run_evaluate(self.root / "pool1", "--max-spectra", "1", "--max-molecules", "1")
        b = run_evaluate(self.root / "mean1", "--max-spectra", "1", "--max-molecules", "1", "--fusion", "mean")
        self.assertEqual(a[0]["cands"], b[0]["cands"])                      # one spectrum: same fingerprint, same seed, same run
        self.assertEqual(b[0]["fusion"], "mean")
        self.assertEqual(b[0]["runs"][0]["n_fused"], 1)

    def test_d_modes_do_not_mix_in_one_directory(self):
        out = self.root / "guard"
        out.mkdir()
        (out / "cands_0.jsonl").write_text(json.dumps({"mid": "x", "cands": [], "status": "ok"}) + "\n")   # an old pool record (no fusion key)
        with self.assertRaises(SystemExit):
            run_evaluate(out, "--fusion", "mean")


if __name__ == "__main__":
    if "--make-fixture" in sys.argv:
        print(make_fixture())
    else:
        unittest.main(argv=[sys.argv[0]] + [x for x in sys.argv[1:] if x != "--make-fixture"], verbosity=2)
