"""EXP028 E1 / E2 / EE fingerprint comparison on ALL G-HOLD spectra (DECISIONS 27b). FRIGID venv, one GPU (or CPU for a smoke test).

    fp_metrics.py --e1 CASMI_Experiment_028/mist/run1/best.pt --e2 CASMI_Experiment_028/e2/run1/best.pt --out CASMI_Experiment_028/e2/fp_metrics.json [--e1-kind ours|released]

E1 = MIST-ours (gen_lib.Generator.spectrum_item + predict_fp, the pipeline's own encoder path; only the encoder half of Generator is built, the decoder is not loaded), E2 = encoder_e2.E2,
EE = the mean of the two probability vectors. Per encoder and for the overall set, each adduct and each instrument class: the mean cosine between the predicted probabilities and the true
Morgan fingerprint, the mean BCE, and the mean Tanimoto of the thresholded prediction to the true fingerprint on the threshold grid of gen/train_mist.py (asserted equal to train_mist.THRESH),
plus the threshold chosen by gen/pick_threshold.py's rule (highest mean Tanimoto, ties to the lower value). `selection` applies the DECISIONS 27b rule to the three overall numbers: the highest
mean Tanimoto at each encoder's own threshold wins, but a difference under .005 keeps the simpler one (E1 < E2 < EE).
Coverage: E1 cannot read a spectrum whose adduct has no MIST ion type or whose peaks give no subformula; such a spectrum counts as a ZERO prediction for E1 in `encoders` (cosine 0, Tanimoto 0;
the BCE averages over the spectra a model could read), EE falls back to E2 alone there, and E2 reads every spectrum with at least one peak. `common_subset` repeats the numbers on the spectra
E1 can read, where the three encoders see exactly the same rows.
Labels: read ONLY to score (the SMILES -> fingerprint target) and, for E1 alone, the true formula that the MIST encoder takes as input (as in train_mist.py's G-HOLD evaluation and the oracle
reads of PLAN B4); E2 never receives it. The only evaluation set this script opens is the hard-coded g_hold directory: G-ABS, G-NPX and G-MSG are not reachable from any argument.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "prep"))
import encoder_e2 as EM  # noqa: E402

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
HOLD_DIR = D28 / "evalsets/g_hold"      # the only evaluation set this script opens
MARGIN = 0.005


def train_mist_grid() -> list[float]:
    """THRESH as written in gen/train_mist.py (read from the source, so that nothing has to be imported or run)."""
    for node in ast.parse((HERE / "train_mist.py").read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "THRESH" for t in node.targets):
            return [float(x) for x in ast.literal_eval(node.value)]
    raise RuntimeError("THRESH not found in train_mist.py")


def sha256(path, block=1 << 24) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(block), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------------------------------------------- encoders
def load_e1(ckpt, kind, device):
    """The encoder half of gen_lib.Generator: same __init__ lines for the encoder, the inherited spectrum_item and predict_fp; no decoder / token model."""
    import gen_lib as G

    class _E1(G.Generator):
        def __init__(self, ckpt, enc_kw, device):
            self.device = torch.device(device)
            self.precision = "fp32"
            self.enc_kw = enc_kw
            self.embed_instrument = bool(enc_kw.get("embed_instrument"))
            enc = G.SpectraEncoderGrowing(**enc_kw)
            ck = torch.load(ckpt, map_location="cpu", weights_only=False)
            sd = ck["state_dict"] if isinstance(ck, dict) and "state_dict" in ck else ck
            sd = {k.replace("encoder.", "", 1) if k.startswith("encoder.") else k: v for k, v in sd.items()}
            missing, _ = enc.load_state_dict(sd, strict=False)
            assert not [k for k in missing if "instrument_embedder" not in k], missing
            self.encoder = enc.to(self.device).eval()

    return _E1(ckpt, G.OURS_ENC_KW if kind == "ours" else G.RELEASED_ENC_KW, device), G


def predict_all(encoder, items_or_none, n):
    """Run predict_fp on the readable items; unreadable ones stay zero. Returns (probs [n, 4096] float32, readable mask)."""
    ok = np.array([it is not None for it in items_or_none])
    out = np.zeros((n, EM.N_BITS), np.float32)
    if ok.any():
        out[ok] = encoder.predict_fp([it for it in items_or_none if it is not None])
    return out, ok


# ------------------------------------------------------------------------------------------------------------------------------------------- metrics
def per_row(P: torch.Tensor, T: torch.Tensor, ok: np.ndarray, grid) -> dict:
    cos = F.cosine_similarity(P, T, dim=-1).numpy()                     # an all-zero prediction (unreadable spectrum) scores 0
    p = P.clamp(1e-7, 1 - 1e-7)
    bce = (-(T * torch.log(p) + (1 - T) * torch.log(1 - p))).mean(-1).numpy()
    bce = np.where(ok, bce, np.nan)
    tan = {}
    for th in grid:
        pb = (P >= th).float()
        inter = (pb * T).sum(-1)
        uni = (pb + T - pb * T).sum(-1)
        tan[str(th)] = (inter / uni.clamp(min=1)).numpy()
    return {"cos": cos, "bce": bce, "tan": tan}


def block(r: dict, mask: np.ndarray) -> dict | None:
    if not mask.any():
        return None
    return {"n": int(mask.sum()), "cos": float(r["cos"][mask].mean()), "bce": float(np.nanmean(r["bce"][mask])) if np.isfinite(r["bce"][mask]).any() else None,
            "tanimoto": {k: float(v[mask].mean()) for k, v in r["tan"].items()}}


def best_threshold(b: dict) -> dict:
    t = b["tanimoto"]
    tau = min((k for k in t if t[k] == max(t.values())), key=float)      # gen/pick_threshold.py: highest mean Tanimoto, ties to the lower value
    return {"threshold": float(tau), "tanimoto": t[tau]}


def groups(adduct: pd.Series, instrument: pd.Series) -> tuple[dict, dict]:
    by_a = {a: (adduct == a).to_numpy() for a in sorted(adduct.unique())}
    by_a["non_[M+H]+"] = (adduct != "[M+H]+").to_numpy()
    by_i = {c: (instrument == c).to_numpy() for c in sorted(instrument.unique())}
    return by_a, by_i


def summarise(r: dict, mask: np.ndarray, by_a: dict, by_i: dict) -> dict:
    allb = block(r, mask)
    if allb is None:
        return {"all": None}
    out = {"all": allb, "by_adduct": {k: block(r, mask & m) for k, m in by_a.items()}, "by_instrument": {k: block(r, mask & m) for k, m in by_i.items()}}
    out["by_adduct"] = {k: v for k, v in out["by_adduct"].items() if v}
    out["by_instrument"] = {k: v for k, v in out["by_instrument"].items() if v}
    out["best_threshold"] = best_threshold(allb)
    return out


def select(enc: dict) -> dict:
    """DECISIONS 27b: highest mean Tanimoto (each at its own threshold); a difference under .005 keeps the simpler encoder (E1 < E2 < EE)."""
    order = [n for n in ("E1", "E2", "EE") if n in enc and enc[n]["all"]]
    if not order:
        return {"winner": None}
    tan = {n: enc[n]["best_threshold"]["tanimoto"] for n in order}
    best = max(tan.values())
    winner = next(n for n in order if best - tan[n] < MARGIN)
    return {"rule": f"highest mean Tanimoto at each encoder's own threshold; a difference under {MARGIN} keeps the simpler one (E1 < E2 < EE)", "tanimoto": tan,
            "threshold": {n: enc[n]["best_threshold"]["threshold"] for n in order}, "highest": max(tan, key=tan.get), "winner": winner}


# ------------------------------------------------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e1", default=None, help="MIST-ours (or released) encoder checkpoint, e.g. CASMI_Experiment_028/mist/run1/best.pt")
    ap.add_argument("--e1-kind", default="ours", choices=["ours", "released"])
    ap.add_argument("--e2", default=None, help="best.pt of train_fp_dreams.py")
    ap.add_argument("--out", default=str(D28 / "e2/fp_metrics.json"))
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--e2-precision", default="bf16", choices=["bf16", "fp32"])
    ap.add_argument("--limit", type=int, default=0, help="smoke tests only: score the first N G-HOLD spectra instead of all of them")
    args = ap.parse_args()
    if not (args.e1 or args.e2):
        ap.error("give --e1 and / or --e2")
    grid = train_mist_grid()
    assert grid == EM.THRESH_GRID, f"threshold grid of train_mist.py {grid} != encoder_e2.THRESH_GRID {EM.THRESH_GRID}"
    device = torch.device(args.device)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but not available (fail closed, no CPU fallback)")

    # ---- G-HOLD (all spectra); labels only to score
    t = pd.read_parquet(HOLD_DIR / "test.parquet")
    lab = pd.read_parquet(HOLD_DIR / "labels.parquet")
    strata = pd.read_parquet(HOLD_DIR / "strata.parquet")
    assert (t.molecule_id.values == lab.molecule_id.values).all() and (t.molecule_id.values == strata.molecule_id.values).all()
    if args.limit:
        t, lab, strata = t.iloc[:args.limit], lab.iloc[:args.limit], strata.iloc[:args.limit]
    import mist_data as MD
    fps = [MD.morgan_bits(s) for s in lab.truth_smiles]
    has_fp = np.array([f is not None for f in fps])
    t, lab, strata = t[has_fp].reset_index(drop=True), lab[has_fp].reset_index(drop=True), strata[has_fp].reset_index(drop=True)
    T = torch.from_numpy(np.stack([f for f in fps if f is not None])).float()
    n = len(t)
    print(f"G-HOLD spectra {n} (target not parsable: {int((~has_fp).sum())})", flush=True)
    mzs, its = [np.asarray(x, float) for x in t.ms2_mzs], [np.asarray(x, float) for x in t.ms2_normalized_intensities]
    prov = {"set": "g_hold", "n_spectra": n, "n_target_not_parsable": int((~has_fp).sum()), "grid": grid, "device": str(device), "limit": args.limit,
            "instrument_map_vs_strata_mismatches": int((np.array([EM.instrument_class(x) for x in t.instrument_type]) != strata.instrument_class.to_numpy()).sum())}

    probs, readable = {}, {}
    t0 = time.time()
    if args.e1:
        e1, G = load_e1(args.e1, args.e1_kind, device)
        for x in t.instrument_type.unique():
            assert EM.instrument_class(x) == G.instrument_class(x), f"instrument_class copy disagrees with gen_lib on {x!r}"
        items = [e1.spectrum_item(f, m, i, p, a, ins) for f, m, i, p, a, ins in zip(lab.formula, mzs, its, t.precursor_mz, t.adduct, t.instrument_type)]
        probs["E1"], readable["E1"] = predict_all(e1, items, n)
        prov["E1"] = {"ckpt": str(args.e1), "sha256": sha256(args.e1), "kind": args.e1_kind}
        del e1
        print(f"E1 done ({readable['E1'].sum()}/{n} readable, {time.time() - t0:.0f}s)", flush=True)
    if args.e2:
        e2 = EM.E2(args.e2, device=device, precision=args.e2_precision)
        items = [e2.spectrum_item(None, m, i, p, a, ins) for m, i, p, a, ins in zip(mzs, its, t.precursor_mz, t.adduct, t.instrument_type)]
        probs["E2"], readable["E2"] = predict_all(e2, items, n)
        prov["E2"] = {"ckpt": str(args.e2), "sha256": sha256(args.e2), "precision": e2.precision, **e2.meta}
        del e2
        print(f"E2 done ({readable['E2'].sum()}/{n} readable, {time.time() - t0:.0f}s)", flush=True)
    if "E1" in probs and "E2" in probs:
        both = readable["E1"] & readable["E2"]
        ee = np.where(both[:, None], 0.5 * (probs["E1"] + probs["E2"]), np.where(readable["E2"][:, None], probs["E2"], probs["E1"]))
        probs["EE"], readable["EE"] = ee.astype(np.float32), readable["E1"] | readable["E2"]
    for k, p in probs.items():
        assert np.isfinite(p).all(), f"{k}: non-finite probabilities"

    by_a, by_i = groups(t.adduct, strata.instrument_class)
    rows = {k: per_row(torch.from_numpy(p), T, readable[k], grid) for k, p in probs.items()}
    everyone = np.ones(n, bool)
    res = {"provenance": prov, "coverage": {k: int(v.sum()) for k, v in readable.items()}, "n_spectra": n, "grid": grid,
           "encoders": {k: summarise(r, everyone, by_a, by_i) for k, r in rows.items()}}
    res["selection"] = select(res["encoders"])
    if "E1" in readable:
        common = readable["E1"] & (readable["E2"] if "E2" in readable else readable["E1"])
        res["common_subset"] = {"definition": "spectra that every evaluated encoder can read (E1 and E2)", "n": int(common.sum()),
                                "encoders": {k: summarise(r, common, by_a, by_i) for k, r in rows.items()}}
        res["common_subset"]["selection"] = select(res["common_subset"]["encoders"])
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(res, indent=1))
    print(f"{'encoder':8s} {'n':>5s} {'cos':>7s} " + " ".join(f"T@{g:<5g}" for g in grid) + "  best")
    for k, e in res["encoders"].items():
        a = e["all"]
        print(f"{k:8s} {a['n']:5d} {a['cos']:7.4f} " + " ".join(f"{a['tanimoto'][str(g)]:7.4f}" for g in grid) + f"  {e['best_threshold']['threshold']} -> {e['best_threshold']['tanimoto']:.4f}")
    print("selection", json.dumps(res["selection"]), flush=True)
    print("wrote", args.out, flush=True)


if __name__ == "__main__":
    main()
