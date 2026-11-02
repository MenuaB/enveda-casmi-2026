import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch

M = Path(__file__).resolve().parents[1] / "matcher"
sys.path.insert(0, str(M))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import features as FT  # noqa: E402
import model as MD  # noqa: E402
import proxy_lib as PL  # noqa: E402
from eval_proxy import fuse, ranked  # noqa: E402


def test_candidate_arrays_ethanol():
    c = FT.candidate_arrays("CCO")
    assert c["atom"].shape == (3, 6) and c["edge"].shape == (4, 2)
    assert abs(c["mass"] - 46.041865) < 1e-4                      # C2H6O monoisotopic
    assert c["formula"][FT.E_ID["C"]] == 2 and c["formula"][FT.E_ID["H"]] == 6 and c["formula"][FT.E_ID["O"]] == 1
    assert FT.candidate_arrays("not a smiles") is None
    assert FT.candidate_arrays("C" * 120) is None                   # more than MAX_ATOMS heavy atoms


def test_spectrum_arrays_neutral_mass():
    pk, meta = FT.spectrum_arrays([100.0, 150.0, 200.0], [1.0, 0.5, 0.2], 301.0, "[M+H]+", 1, "timsTOF", 30.0)
    assert pk.shape == (FT.MAX_PEAKS, 4) and pk[:3, 3].tolist() == [1, 1, 1] and pk[3:, 3].sum() == 0
    assert abs(meta[6] * 1000 - (301.0 - 1.007276)) < 1e-3 and meta[7] == 1
    assert FT.spectrum_arrays([], [], 301.0, "[M+H]+", 1, "x", None) is None


def test_ppm_features_zero_error_for_exact_mass():
    neutral = torch.tensor([[300.0, 0.0]], dtype=torch.float32) / 1000.0 * 1000.0
    f = MD.ppm_features(torch.tensor([[300.0, 300.003]], dtype=torch.float64), neutral, torch.tensor([[True, False]]))
    assert f.shape == (2, 18)
    assert f[0, 0].abs() < 1e-3 and f[0, 8] == 1 and f[0, 9] == 0       # slot 0 valid, slot 1 invalid
    assert f[1, 0] > 0 and f[1, 17] == 1.0                              # +10 ppm is within 10 ppm


def test_fuse_endpoints():
    rows = list("abcde")
    sc = np.array([0.1, 0.2, 0.9, 0.3, 0.0])                          # matcher order: c d b a e
    assert fuse(rows, sc, 0.0) == rows                                # weight 0 keeps A0's order
    assert fuse(rows, sc, 1e6)[:3] == ["c", "d", "b"]
    assert sorted(fuse(rows, sc, 1.0)) == rows                        # reorder only
    assert ranked(rows, np.array([0, 1, -np.inf, 3, 2.0])) == ["d", "e", "b", "a"]


def test_cluster_bootstrap_resamples_clusters():
    v = pd.Series([1.0, 1.0, 0.0, 0.0], index=list("abcd"))
    c = pd.Series(["x", "x", "y", "y"], index=list("abcd"))           # two clusters: all-ones and all-zeros
    m, lo, hi = PL.cluster_bootstrap(v, c, n=2000, seed=1)
    assert m == 0.5 and lo == 0.0 and hi == 1.0                       # resampling clusters can give 0 or 1; resampling rows could not


def test_model_forward_backward_tiny():
    torch.manual_seed(0)
    model = MD.Matcher(d=48, heads=3, spec_layers=1, blocks=1, gnn_layers=2)
    B, C, S = 2, 5, 2
    sp = [FT.spectrum_arrays([100.0, 150.0], [1.0, 0.4], 301.0, "[M+H]+", 1, "timsTOF", 20.0)] * S
    peaks = torch.tensor(np.stack([[s[0] for s in sp]] * B))
    meta = torch.tensor(np.stack([[s[1] for s in sp]] * B))
    items = [FT.candidate_arrays(s) for s in ["CCO", "CCN", "c1ccccc1", "CC(=O)O", "CCCC"] * B]
    cand = FT.collate_candidates(items)
    t = lambda x, dt=None: (torch.from_numpy(x).to(dt) if dt else torch.from_numpy(x))
    batch = {"peaks": peaks, "meta": meta, "smask": torch.ones(B, S, dtype=torch.bool), "valid": t(cand["valid"]).view(B, C),
             "cand": {"atom": t(cand["atom"]), "amask": t(cand["amask"]), "src": t(cand["src"]), "dst": t(cand["dst"]), "bond": t(cand["bond"]), "formula": t(cand["formula"]),
                      "mass": t(cand["mass"], torch.float64), "fp": t(cand["fp"])}}
    s = model(batch)
    assert s.shape == (B, C) and torch.isfinite(s).all()
    loss, mrr, top1 = MD.listwise_loss(s)
    loss.backward()
    assert all(torch.isfinite(p.grad).all() for p in model.parameters() if p.grad is not None)
    batch["valid"][0, 3] = False
    assert torch.isinf(model(batch)[0, 3])


def test_dreams_tensor_format():
    t = FT.dreams_tensor([100.0, 150.0, 1200.0], [1.0, 0.5, 0.9], 301.0)
    assert t.shape == (61, 2) and t[0, 0] == 301.0 and abs(t[0, 1] - 1.1) < 1e-6
    assert t[1, 0] == 100.0 and t[2, 0] == 150.0 and t[3, 0] == 0.0        # the 1200 peak is dropped, as in the Judge's tensor
    assert abs(t[1, 1] - 1.0) < 1e-6 and abs(t[2, 1] - 0.5) < 1e-6


def test_listwise_loss_fails_closed_on_nan():
    s = torch.tensor([[0.5, 0.1, -0.2], [float("nan"), 0.1, 0.0], [1.0, float("nan"), -float("inf")]])
    _, mrr, top1 = MD.listwise_loss(s)
    # row 0: rank 1; row 1: NaN truth -> worse than every column; row 2: a NaN column outranks the truth -> rank 2
    assert abs(float(mrr) - (1.0 + 1.0 / 4 + 1.0 / 2) / 3) < 1e-6
    assert abs(float(top1) - 1.0 / 3) < 1e-6
    allnan = torch.full((4, 5), float("nan"))
    assert float(MD.listwise_loss(allnan)[2]) == 0.0
