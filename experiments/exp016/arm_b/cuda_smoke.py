#!/usr/bin/env python
"""One-batch CUDA smoke test for the exact DreaMS Judge code path."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import torch

from experiments.exp016.arm_b.judge import JudgeModel, collate_graphs, load_ssl_backbone, move_graph, spectrum_tensor


def main():
    art = Path(os.environ["EXP016_ART"])
    device = torch.device("cuda:0")
    model = JudgeModel(load_ssl_backbone(art / "models" / "dreams" / "ssl_model.ckpt")).to(device).train()
    spec = spectrum_tensor(np.array([50.0, 75.0]), np.array([1.0, 0.5]), 100.0)
    spectra = torch.from_numpy(np.stack([[spec], [spec]])).to(device)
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
