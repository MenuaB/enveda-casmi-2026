"""EXP027 Part M: inference wrapper around a trained Matcher checkpoint (used by the proxy evaluation, the harness reranker and the Kaggle stage).

    sc = Scorer(ckpt_path, device)
    scores = sc.score(spectra, smiles_list)     # spectra: list of dicts(mz, it, prec, adduct, positive, instrument, ce_ev); returns float32 array, -inf for unparseable SMILES
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as DT  # noqa: E402
import features as FT  # noqa: E402
from model import Matcher  # noqa: E402

CORE = ("[M+H]+", "[M-H]-")


def pick_spectra(spectra, max_spec=FT.MAX_SPEC, reorder=True):
    """Deterministic: core adducts first (input order), then the others, at most max_spec. reorder=False keeps the input order (the validity check of DECISIONS 32 feeds the training order)."""
    if not reorder:
        return list(spectra)[:max_spec]
    core = [s for s in spectra if s["adduct"] in CORE]
    rest = [s for s in spectra if s["adduct"] not in CORE]
    return (core + rest)[:max_spec]


class Scorer:
    def __init__(self, ckpt: str | Path, device="cuda", dreams_ckpt=None, head_mode="bf16"):
        ck = torch.load(ckpt, map_location="cpu", weights_only=False)
        a = ck["args"]
        backbone = None
        if a.get("spec_init") == "dreams":
            sys.path.insert(0, str(DT.REPO))
            from experiments.exp016.arm_b.judge import load_ssl_backbone
            backbone = load_ssl_backbone(dreams_ckpt or "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/dreams/ssl_model.ckpt")
        self.model = Matcher(spec_layers=a.get("spec_layers", 4), backbone=backbone).to(device).eval()
        self.dreams = backbone is not None
        self.model.load_state_dict(ck["model"])
        self.model.head_mode = head_mode
        self.device, self.step = torch.device(device), ck.get("step")

    @torch.no_grad()
    def score(self, spectra, smiles, chunk=256, reorder=True):
        sp = []
        for s in pick_spectra(spectra, reorder=reorder):
            r = FT.spectrum_arrays(s["mz"], s["it"], s["prec"], s["adduct"], 1 if s["positive"] else -1, s.get("instrument", "other"), s.get("ce_ev"))
            if r is not None:
                sp.append((r[0], r[1], FT.dreams_tensor(s["mz"], s["it"], s["prec"]) if self.dreams else None))
        out = np.full(len(smiles), -np.inf, np.float32)
        if not sp:
            return out
        peaks = np.zeros((1, len(sp), FT.MAX_PEAKS, 4), np.float32)
        meta = np.zeros((1, len(sp), 8), np.float32)
        for i, (pk, mt, _d) in enumerate(sp):
            peaks[0, i], meta[0, i] = pk, mt
        base = {"peaks": peaks, "meta": meta, "smask": np.ones((1, len(sp)), bool), "dspec": np.stack([x[2] for x in sp])[None] if self.dreams else None}
        first = True
        for lo in range(0, len(smiles), chunk):
            items = [DT.cand_arrays(x) for x in smiles[lo:lo + chunk]]
            ok = np.array([i is not None for i in items])
            if not ok.any():
                continue
            cand = FT.collate_candidates(items)
            b = DT.to_device({**base, "cand": cand, "valid": cand["valid"][None, :]}, self.device)
            with torch.autocast(self.device.type, dtype=torch.bfloat16, enabled=self.device.type == "cuda"):
                if first:
                    self._mem = self.model.encode_spec(b)
                    first = False
                s = self.model.score_with_mem(b, *self._mem)
            out[lo:lo + chunk] = s[0].float().cpu().numpy()
        return out
