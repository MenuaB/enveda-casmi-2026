"""EXP027 Part M: diagnosis for DECISIONS 28 (no proxy set is touched).

    batch_dependence.py --ckpt best.pt --out result.json [--n 1500] [--sub 300] [--device cuda]

Runs `train.evaluate` itself (the function that produced the logged validation scores) on the fold-0 validation sets of the checkpoint's own run:
  (1) all `n` instances at batch 16: must reproduce the logged clean / hypothesis MRR, else the checkpoint is not the logged one;
  (2) the first `sub` instances at batches 1, 4 and 16, and again with the validation instances sorted by spectrum count: a score that depends on the batch is a train / inference mismatch.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as DT  # noqa: E402
from score import Scorer  # noqa: E402
from train import evaluate  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=1500)
    ap.add_argument("--sub", type=int, default=300)
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    sc = Scorer(a.ckpt, a.device)
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)["args"]
    seed = int(ck["seed"])
    store = DT.Store(Path(ck["pools"]), None if str(ck.get("no_twins")) == "True" else Path(ck["twins"]), Path(ck["cat"]), seed, dreams=ck.get("spec_init") == "dreams")
    val = {"val_clean": DT.validation_set(store, a.n, hyp=False, seed=seed), "val_hyp": DT.validation_set(store, a.n, hyp=True, seed=seed)}
    dev = torch.device(a.device)
    res = {"ckpt": str(a.ckpt), "step": sc.step, "logged": {"val_clean": 0.5224829285939534, "val_hyp": 0.5744907595316568} if int(sc.step or 0) == 108000 else None,
           "n_instances": {k: len(v) for k, v in val.items()}}
    res["full_bs16"] = {k: v["mrr"] for k, v in evaluate(sc.model, store, dev, val, bs=16).items()}
    sub = {k: v[: a.sub] for k, v in val.items()}
    for bs in (1, 4, 16):
        res[f"sub{a.sub}_bs{bs}"] = {k: v["mrr"] for k, v in evaluate(sc.model, store, dev, sub, bs=bs).items()}
    # same instances, batches of one spectrum-count: separates "a different number of spectra in the batch (padding)" from "a different number of instances"
    for n_sp in (1, 2, 3, 4):
        grp = {k: [i for i in v if len(i["specs"]) == n_sp] for k, v in val.items()}
        res[f"spectra_{n_sp}"] = {k: {"n": len(g)} | ({"bs1": evaluate(sc.model, store, dev, {k: g}, bs=1)[k]["mrr"], "bs16": evaluate(sc.model, store, dev, {k: g}, bs=16)[k]["mrr"]} if g else {}) for k, g in grp.items()}
    res["spectrum_count_histogram"] = {k: {str(n): sum(1 for i in v if len(i["specs"]) == n) for n in range(1, 9)} for k, v in val.items()}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
