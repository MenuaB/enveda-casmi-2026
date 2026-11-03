"""EXP028 E(e) tests for gen/rerank_mirror.py (CPU; no quality claim: the fixture is the truth of a handful of G-HOLD molecules plus random same-formula decoys).

    test_rerank_mirror.py --unit                                    `combine` / `rerank_record` (numpy only, a second) and, when `mist` is importable, the adduct-selection cross-check
    test_rerank_mirror.py --fixture --label NAME [--runner-python PY] [--site SITE|none] [--wheels DIR] [--score-python PY]
                                                                    build the fixture (needs rdkit; training-side G-HOLD data only), run the CLI on CPU through the Mirror runner in the given
                                                                    environment, check the code path, combine for w in {0,.5,1,2}, optionally run gen/score.py on one re-ranked directory
    test_rerank_mirror.py --compare LABEL_A LABEL_B                 Mirror scores of two environments on the same fixture (max |diff|, rank agreement)
Outputs under CASMI_Experiment_028/mirror/test_fixture (inputs) and test_run/<label> (outputs). Never touches G-ABS / G-NPX / G-MSG.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rerank_mirror as R  # noqa: E402

D28 = R.D28
FIX = D28 / "mirror/test_fixture"
RUN = D28 / "mirror/test_run"
UNIVERSE = R.DATA / "CASMI_Experiment_020/kaggle/exp020-universe-v1"


def row(smi, key, freq, pos):
    return [smi, key, freq, 0, pos]


# ------------------------------------------------------------------------------------------------------------------------------------ unit tests
def test_combine_hand_computed():
    c = [row("A", "kA", 3, 0), row("B", "kB", 2, 1), row("C", "kC", 2, 2), row("D", "kD", 1, 3)]
    m = [0.1, 0.9, 0.5, None]
    order = lambda w: [r[0] for r in R.combine(c, w, mirror=m)]  # noqa: E731
    assert order(0) == ["A", "B", "C", "D"], order(0)          # w = 0: pooled order, B / C tie keeps the original order
    assert order(1) == ["B", "A", "C", "D"], order(1)          # z(f) = [1.414, 0, 0, -1.414], z(m) over the 3 scored = [-1.225, 1.225, 0, missing -> 0]
    assert order(3) == ["B", "C", "D", "A"], order(3)
    z = R._z([3, 2, 2, 1])
    assert abs(z[0] - np.sqrt(2)) < 1e-12 and abs(z[3] + np.sqrt(2)) < 1e-12 and z[1] == 0
    zm = R._z([0.1, 0.9, 0.5, None])
    assert abs(zm[1] - np.sqrt(1.5)) < 1e-12 and zm[3] == 0           # a missing score contributes exactly 0


def test_combine_formats_and_ties():
    c = [row("A", "kA", 3, 0) + [0.2], row("B", "kB", 3, 1) + [0.2], row("C", "kC", 3, 2) + [0.2]]
    out = R.combine(c, 1.0)                                              # everything tied: original order
    assert [r[0] for r in out] == ["A", "B", "C"] and all(len(r) == 5 for r in out)
    assert all(len(r) == 6 for r in R.combine(c, 1.0, keep_mirror=True))
    assert R.combine([], 1.0) == [] and R.combine([row("A", "kA", 1, 0)], 2.0) == [row("A", "kA", 1, 0)]


def test_all_missing_is_pooled_order():
    c = [row(s, "k" + s, f, i) for i, (s, f) in enumerate(zip("ABCDE", [5, 4, 4, 2, 1]))]
    for w in (0.0, 0.5, 1.0, 2.0, 50.0):
        assert R.combine(c, w) == c                                      # no sixth element at all
        assert R.combine(c, w, mirror=[None] * 5) == c
        assert R.combine(c, w, mirror=[float("nan")] * 5) == c
    one = R.combine(c, 2.0, mirror=[0.3, None, None, None, None])        # a single scored candidate: z(m) = 0, order unchanged
    assert one == c


def test_top_n_tail_untouched():
    c = [row(s, "k" + s, f, i) for i, (s, f) in enumerate(zip("ABCDEF", [6, 5, 4, 3, 2, 1]))]
    m = [0.0, 0.1, 0.2, 0.9, 0.99, 1.0]
    out = [r[0] for r in R.combine(c, 5.0, mirror=m, top_n=4)]
    assert out[4:] == ["E", "F"], out                                    # rows beyond top_n keep their place, and their scores are ignored
    assert sorted(out[:4]) == ["A", "B", "C", "D"] and out[0] == "D", out
    m2 = [0.0, 0.1, 0.2, 0.3, 0.4, 1.0]
    assert [r[0] for r in R.combine(c, 5.0, mirror=m2, top_n=0)][0] == "F"   # top_n 0 = all rows (z(m)_F = 2.06, z(f)_F = -1.46)


def test_constant_frequency_orders_by_mirror():
    c = [row(s, "k" + s, 2, i) for i, s in enumerate("ABC")]
    assert [r[0] for r in R.combine(c, 1.0, mirror=[0.1, 0.5, 0.3])] == ["B", "C", "A"]
    assert [r[0] for r in R.combine(c, 0.0, mirror=[0.1, 0.5, 0.3])] == ["A", "B", "C"]


def test_rerank_record_keeps_fields():
    rec = {"mid": "m", "status": "ok", "formulas": ["C1"], "runs": [], "secs": 1.0, "cands": [row("A", "kA", 3, 0) + [0.1], row("B", "kB", 2, 1) + [0.9]],
           "mirror": {"status": "ok"}}
    out = R.rerank_record(rec, 5.0)
    assert [r[0] for r in out["cands"]] == ["B", "A"] and "mirror" not in out and out["status"] == "ok" and out["rerank"]["w"] == 5.0
    json.dumps(out, allow_nan=False)


def test_forbidden_sets_refused():
    for bad in (["--set", "g_abs"], ["--test", "/x/g_npx/test.parquet"], ["--set", "G_MSG"]):
        try:
            R.main(["--cands", "/nonexistent/cands_0.jsonl"] + bad)
        except SystemExit as e:
            assert "refused" in str(e), e
        else:
            raise AssertionError("not refused: " + " ".join(bad))


def test_adduct_selection_matches_mist():
    try:
        from mist import utils as mu
    except Exception:
        print("  (skip: mist not importable; run in the FRIGID venv with PYTHONPATH=.../FRIGID/src)")
        return
    import pandas as pd
    ads = set(pd.read_parquet(D28 / "evalsets/g_hold/test.parquet", columns=["adduct"]).adduct) | {"[M-H]-", "[M+Cl]-", "[M+K]+", "[M-2H2O+H]+", "[M+H3N+H]+", "[M+NH4]+", "M+H", "foo", "[M+H-H2O]+"}
    for a in sorted(ads):
        try:
            mu.standardize_adduct(a.replace(" ", ""))
            ok = True
        except ValueError:
            ok = False
        assert ok == (a.replace(" ", "") in R.MIST_ADDUCT_NAMES), a
    print("  adduct selection equals mist.utils.standardize_adduct on", len(ads), "names")


def run_unit():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print("ok  ", t.__name__)
    print(f"{len(tests)} unit tests passed")


# ------------------------------------------------------------------------------------------------------------------------------------ fixture
def build_fixture(n_supported=5, n_decoys=7, seed=28):
    """FIX/test.parquet (the chosen G-HOLD spectra; one molecule's adduct rewritten to the Mirror-unsupported [M-2H2O+H]+), FIX/cands_0.jsonl (truth + decoys, pooled format), FIX/truth.json."""
    import pandas as pd
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    rng = np.random.default_rng(seed)
    lab = pd.read_parquet(D28 / "evalsets/g_hold/labels.parquet")
    te = pd.read_parquet(D28 / "evalsets/g_hold/test.parquet")
    te = te.merge(lab[["molecule_id", "truth_key", "truth_smiles"]], on="molecule_id")
    te = te[[Chem.MolFromSmiles(s) is not None and Chem.MolFromSmiles(s).GetNumHeavyAtoms() <= 32 for s in te.truth_smiles]]
    pick = list(rng.permutation(te[te.adduct == "[M+H]+"].molecule_id.unique())[:n_supported - 1]) + list(rng.permutation(te[te.adduct == "[M+Na]+"].molecule_id.unique())[:1])
    pick += list(rng.permutation([m for m in te[te.adduct == "[M+H]+"].molecule_id.unique() if m not in pick])[:1])          # the one whose adduct we rewrite
    sub = te[te.molecule_id.isin(pick)].drop_duplicates("molecule_id").set_index("molecule_id").loc[pick].reset_index()
    unsupported_mid = pick[-1]
    sub.loc[sub.molecule_id == unsupported_mid, "adduct"] = "[M-2H2O+H]+"        # MIST-supported (selected) but not Mirror-encodable: its scores must all be None
    f = json.loads((UNIVERSE / "formulas.json").read_text())
    fid_of = {s: i for i, s in enumerate(f)}
    mass = np.load(UNIVERSE / "mass.npy", mmap_mode="r")
    fid = np.load(UNIVERSE / "fid.npy", mmap_mode="r")
    flags = np.load(UNIVERSE / "flags.npy", mmap_mode="r")
    off = np.load(UNIVERSE / "smiles_off.npy", mmap_mode="r")
    sb = np.memmap(UNIVERSE / "smiles.bin", dtype="u1", mode="r")
    recs, truth = [], {}
    for k, r in enumerate(sub.itertuples(index=False)):
        m = Chem.MolFromSmiles(r.truth_smiles)
        formula = CalcMolFormula(m)
        mw = ExactMolWt(m)
        a, b = int(np.searchsorted(mass, mw - 5e-4)), int(np.searchsorted(mass, mw + 5e-4, "right"))
        sel = a + np.flatnonzero((np.asarray(fid[a:b]) == fid_of[formula]) & ((np.asarray(flags[a:b]) & 64) > 0))
        tk = Chem.MolToInchiKey(m)[:14]
        decoys = []
        for row_i in rng.permutation(sel):
            s = bytes(sb[off[row_i]:off[row_i + 1]]).decode("ascii")
            dm = Chem.MolFromSmiles(s)
            if dm is not None and Chem.MolToInchiKey(dm)[:14] != tk and s not in decoys:
                decoys.append(s)
            if len(decoys) >= n_decoys:
                break
        cand = [(r.truth_smiles, r.truth_key)] + [(s, Chem.MolToInchiKey(Chem.MolFromSmiles(s))[:14]) for s in decoys]
        freqs = sorted(rng.integers(1, 7, len(cand)), reverse=True)
        perm = rng.permutation(len(cand))
        rows = [[cand[j][0], cand[j][1], int(fr), 0, p] for p, (j, fr) in enumerate(zip(perm, freqs))]       # truth gets a random pooled frequency and place
        rows.sort(key=lambda x: (-x[2], x[3], x[4], x[0]))
        if k == 1:
            rows.append(["this is not a smiles", "XXXXXXXXXXXXXX", 1, 0, 99])        # a candidate the Mirror cannot featurise: missing score
        recs.append({"mid": r.molecule_id, "n_spectra_supported": 1, "formulas": [formula], "runs": [{"hyp": 0, "formula": formula, "spectrum": str(r.spectrum_id)}], "cands": rows, "status": "ok", "secs": 0.0})
        truth[r.molecule_id] = r.truth_key
    FIX.mkdir(parents=True, exist_ok=True)
    sub.drop(columns=["truth_key", "truth_smiles"]).to_parquet(FIX / "test.parquet", index=False)
    (FIX / "cands_0.jsonl").write_text("".join(json.dumps(x) + "\n" for x in recs))
    (FIX / "truth.json").write_text(json.dumps({"truth": truth, "unsupported_mid": unsupported_mid, "invalid_smiles_mid": recs[1]["mid"]}, indent=1))
    print("fixture:", len(recs), "molecules, candidates per molecule", [len(r["cands"]) for r in recs], "->", FIX)


# ------------------------------------------------------------------------------------------------------------------------------------ code path
def run_fixture(a):
    import shutil
    out = RUN / a.label
    shutil.rmtree(out, ignore_errors=True)               # a resumed run would trust an earlier output
    out.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(HERE / "rerank_mirror.py"), "--cands", str(FIX / "cands_0.jsonl"), "--test", str(FIX / "test.parquet"), "--out", str(out / "mirror"), "--device", "cpu",
           "--workers", "2", "--threads", "4", "--python", a.runner_python, "--site", a.site, "--wheels", a.wheels, "--max-spectra", "4"]
    print("$", " ".join(cmd))
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(r.stdout[-3000:])
    assert r.returncode == 0, f"rerank_mirror exited {r.returncode}"
    tr = json.loads((FIX / "truth.json").read_text())
    recs = [json.loads(l) for l in (out / "mirror/cands_mirror_0.jsonl").read_text().splitlines()]
    rc = json.loads((out / "mirror/mirror_receipt_0.json").read_text())
    g = rc["groups"][0]
    print(f"runner: status {g['status']} device {g['device']} rdkit {g['rdkit']} torch {g['torch']} n_pred {g['n_pred']} pred/s {g['pred_per_s']} wall {rc['seconds']} s  unsupported {g['unsupported_adducts']}")
    by = {r["mid"]: r for r in recs}
    print("\nper molecule (truth rank in the pooled order -> after combine, w in 0 / .5 / 1 / 2; Mirror score of the truth vs the best decoy):")
    for r in recs:
        mir = [x[5] for x in r["cands"]]
        fin = [x for x in mir if x is not None]
        tk = tr["truth"][r["mid"]]
        ranks = []
        for w in (0, 0.5, 1, 2):
            out_rows = R.combine(r["cands"], w)
            ranks.append(next(i + 1 for i, x in enumerate(out_rows) if x[1] == tk))
        tm = next((x[5] for x in r["cands"] if x[1] == tk), None)
        best_decoy = max([x[5] for x in r["cands"] if x[1] != tk and x[5] is not None], default=None)
        print(f"  {r['mid']}  status {r['mirror']['status']:<22} cands {len(r['cands']):2d} scored {r['mirror']['n_scored']:2d} cov {r['mirror']['coverage']:.2f}  truth rank {ranks}  "
              f"Mirror(truth) {None if tm is None else round(tm, 3)}  best decoy {None if best_decoy is None else round(best_decoy, 3)}  spectra {r['mirror']['spectra']}")
    # ------------------------------------------------------------------ checks
    for mid, r in by.items():
        pooled = [x[:5] for x in r["cands"]]
        assert R.combine(r["cands"], 0.0) == pooled, f"{mid}: w = 0 must give the pooled order"
        for w in (0.5, 1, 2):
            assert sorted(x[1] for x in R.combine(r["cands"], w)) == sorted(x[1] for x in pooled), f"{mid}: combine must permute rows"
        s = [x[5] for x in r["cands"] if x[5] is not None]
        assert all(0.0 <= v <= 1.0 for v in s), f"{mid}: entropy similarities outside [0, 1]"
    um = by[tr["unsupported_mid"]]
    assert um["mirror"]["status"] == "all_null" and all(x[5] is None for x in um["cands"]), "unsupported adduct: every score must be None"
    for w in (0.5, 1, 2):
        assert R.combine(um["cands"], w) == [x[:5] for x in um["cands"]], "no Mirror score: order unchanged for any w"
    iv = by[tr["invalid_smiles_mid"]]
    assert iv["cands"][-1][5] is None and iv["mirror"]["n_scored"] == len(iv["cands"]) - 1, "invalid SMILES must be the only unscored candidate"
    ok = [r for r in recs if r["mid"] != tr["unsupported_mid"]]
    assert all(r["mirror"]["status"] == "ok" for r in ok), "every supported molecule must be scored"
    # ------------------------------------------------------------------ combine CLI + score.py readability
    cmd2 = [sys.executable, str(HERE / "rerank_mirror.py"), "--combine", "0", "0.5", "1", "2", "--mirror-in", str(out / "mirror"), "--out", str(out / "rerank")]
    r2 = subprocess.run(cmd2, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(r2.stdout[-800:])
    assert r2.returncode == 0
    w0 = [json.loads(l) for l in (out / "rerank/w0/cands_0.jsonl").read_text().splitlines()]
    orig = [json.loads(l) for l in (FIX / "cands_0.jsonl").read_text().splitlines()]
    assert [x["cands"] for x in w0] == [x["cands"] for x in orig], "w = 0 must reproduce evaluate.py's candidate lists exactly"
    if a.score_python:
        r3 = subprocess.run([a.score_python, str(HERE / "score.py"), "--set", "g_hold", "--cands", str(out / "rerank/w1"), "--name", "test"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert r3.returncode == 0, r3.stdout[-1500:]
        sc = json.loads((out / "rerank/w1/score_test.json").read_text())
        print("score.py reads the re-ranked directory: molecules", sc["molecules"]["n"], "reached", sc["molecules"]["reached"], "top1/10/25", sc["molecules"]["top1"], sc["molecules"]["top10"], sc["molecules"]["top25"],
              "(denominator is all 2,000 G-HOLD molecules; only the fixture's have candidates)")
        assert sc["molecules"]["reached"] == len(recs)
    print("\nfixture code path OK:", a.label)


def compare(la, lb):
    A = {json.loads(l)["mid"]: json.loads(l) for l in (RUN / la / "mirror/cands_mirror_0.jsonl").read_text().splitlines()}
    B = {json.loads(l)["mid"]: json.loads(l) for l in (RUN / lb / "mirror/cands_mirror_0.jsonl").read_text().splitlines()}
    d, same_top = [], 0
    for mid in A:
        sa = [x[5] for x in A[mid]["cands"]]
        sb = [x[5] for x in B[mid]["cands"]]
        assert [x is None for x in sa] == [x is None for x in sb], f"{mid}: the sets of scored candidates differ"
        v = [(x, y) for x, y in zip(sa, sb) if x is not None]
        d += [abs(x - y) for x, y in v]
        if v:
            same_top += int(int(np.argmax([x for x, _ in v])) == int(np.argmax([y for _, y in v])))
    print(f"{la} vs {lb}: {len(d)} candidate scores, max |diff| {max(d):.2e}, mean |diff| {np.mean(d):.2e}; Mirror-best candidate identical in {same_top} of {sum(1 for m in A if any(x[5] is not None for x in A[m]['cands']))} molecules")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unit", action="store_true")
    ap.add_argument("--fixture", action="store_true")
    ap.add_argument("--rebuild", action="store_true", help="rebuild the fixture even if it exists")
    ap.add_argument("--label", default="default")
    ap.add_argument("--runner-python", default=R.REFERENCE_PYTHON, help="interpreter of the Mirror runner (default: the reference environment)")
    ap.add_argument("--site", default=str(R.SITE))
    ap.add_argument("--wheels", default=str(R.WHEELS))
    ap.add_argument("--score-python", default=None, help="interpreter with rdkit + pandas to run gen/score.py on one re-ranked directory")
    ap.add_argument("--compare", nargs=2)
    a = ap.parse_args()
    if a.unit:
        run_unit()
    if a.fixture:
        if a.rebuild or not (FIX / "cands_0.jsonl").exists():
            build_fixture()
        run_fixture(a)
    if a.compare:
        compare(*a.compare)
    if not (a.unit or a.fixture or a.compare):
        ap.error("nothing to do")


if __name__ == "__main__":
    main()
