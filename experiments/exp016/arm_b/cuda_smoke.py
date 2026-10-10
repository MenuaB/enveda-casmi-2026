#!/usr/bin/env python
"""One-batch CUDA smoke test for the exact DreaMS Judge code path."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import torch

from experiments.exp016.arm_b.judge import JudgeModel, collate_graphs, load_ssl_backbone, move_graph, spectrum_tensor
from casmi_harness.packed import Packed


def main():
    art = Path(os.environ["EXP016_ART"])
    device = torch.device("cuda:0")
    model = JudgeModel(load_ssl_backbone(art / "models" / "dreams" / "ssl_model.ckpt")).to(device).train()
    packed = Packed()
    precursor = packed.meta.precursor_mz.to_numpy()
    bad_rows = np.flatnonzero(~np.isfinite(precursor) | (precursor <= 0))
    if not len(bad_rows):
        raise RuntimeError("real-data smoke requires a missing-precursor spectrum")
    mz, inten = packed.peaks(int(bad_rows[0]))
    real_spec = spectrum_tensor(mz, inten, precursor[bad_rows[0]])
    if not np.isfinite(real_spec).all():
        raise RuntimeError("spectrum sanitizer left a non-finite value")
    synthetic = spectrum_tensor(np.array([50.0, 75.0]), np.array([1.0, 0.5]), 100.0)
    spectra = torch.from_numpy(np.stack([[real_spec], [synthetic]])).to(device)
    mask = torch.ones((2, 1), dtype=torch.bool, device=device)
    truth = move_graph(collate_graphs(["CCO", "CCN"]), device)
    hard = move_graph(collate_graphs(["COC", "CNC"]), device)
    with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
        loss, metrics = model(spectra, mask, truth, hard)
    loss.backward()
    print({"loss": float(loss.detach()), "acc": float(metrics["acc"]),
           "device": str(next(model.parameters()).device), "cuda": torch.cuda.get_device_name(0)}, flush=True)


if __name__ == "__main__":
    main()
