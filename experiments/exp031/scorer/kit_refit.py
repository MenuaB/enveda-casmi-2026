"""EXP031 scorer: the public kit's own refit stage, verbatim, on our cache.

The public 16-epoch model (sanpier/casmi-spectrum-model-v1, final_model.pt, sha 44436b2d...) is the product of kit/train.py's refit stage: a fresh model, seed + 1,
all 273,833 molecules, `best_epoch` (16) x `steps_per_epoch` (500) steps at a constant rate, AMP on the GPU. This driver calls that function unchanged
(`kit.train_stage(data, cfg, out, device, refit=True, epochs=16)`) with the PUBLIC config.json (hash pinned) on our cache, whose molecule table and spectrum order
equal the public bundle's row for row (checked here on every run). Only `seed`, `work`, `output` and `require_gpu` are set by this file.

Why (2026-11-22): alone in the chain the public model reads .487, the chain without any neural score .475, and every model of our own trainer .469 - .471
(s4, s8: the same recipe through train_x.py on CPU). This asks whether the public model's value belongs to the recipe as its author ran it or to that one draw.

    kit_refit.py --run k16s --seed 20261023           the public seed: the same sampling sequence as the public run (GPU arithmetic is not bit-reproducible)
    kit_refit.py --run k16a --seed 20261122           a new seed: the recipe's own twin
    kit_refit.py --run smoke_k16 --seed 1 --smoke     CPU preflight: 2 epochs x 5 steps, same checks
    kit_refit.py --run k52a --seed 20262122 --epochs 52   the public LONG model's recipe (2026-11-23): the chain's second scorer ("v80", popwenman's public run of this
                                                      kit, sha c08d2101...) is this same function with 52 epochs and the public seed; its config equals the 16-epoch
                                                      one except `epochs` (80; stopped at 56, best 52). Public refit loss at epoch 1 / 16 / 32 / 52: 4.269 / 2.463 / 2.124 / 1.865.
    kit_refit.py --run x16a --seed 20261122 --cache ext1  the same function on the wider cache (2026-11-23, prep_ext.py): train.parquet's rows unchanged, plus the
                                                      spectra of molecules train.parquet does not hold, from the reference libraries we already have. The data is the
                                                      only change; the public loss curve is no check for these runs (other molecules in the batches).

Writes runs/<run>/{final_model.pt, config_used.json, history.json, training_result.json, DONE} in the layout pack.py reads.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

KIT = Path(__file__).resolve().parent / "kit"
sys.path.insert(0, str(KIT))
import train as kit                              # noqa: E402  (kit/train.py, unchanged)
from model import SpectrumCandidateModel         # noqa: E402

D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
ROOT = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer")
PUBLIC = D30 / "inputs/n1b_mini/casmi-spectrum-model-v1"
PIN = {"config.json": "563fb2a2a81ca48ea094f9ab78c157a48a6e9a5503e85e6ce8f0fb3615c1cc03",
       "molecules.parquet": "f566b7344cae9299e187f1de4b7a783098e92bbf6b970f5cd5b2f5fe35e53276",
       "spectrum_split_manifest.parquet": "84c5e37e1a468fedd0c3e508516c93e81e39c38efc618101d081e77447bf7c70"}
KIT_TRAIN_SHA = "6204c62462be4f686fa2e1d46d7d42b994c0087ee8e51fc84208e299d72081d2"
PUBLIC_REFIT_LOSS = {1: 4.269, 8: 2.821, 16: 2.463, 32: 2.124, 52: 1.865}      # the public runs' own refit_history.json (mean loss of the epoch; 32 and 52: the v80 run)


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""):
            h.update(b)
    return h.hexdigest()


def work_dir(cache: str = "full") -> Path:
    """The kit's `work` folder: our cache's arrays (links) + the public bundle's molecule table, which carries the `split` column kit.Data asserts on.
    A wider cache (prep_ext.py) is used as it is: its molecule table holds the public rows (same split) and the external-only molecules (split train)."""
    if cache != "full":
        w = ROOT / "cache" / cache
        assert (w / "data_audit.json").is_file() and (w / "spectra.parquet").is_file(), f"no finished cache {w}"
        return w
    w = ROOT / "cache/kit16"
    full = ROOT / "cache/full"
    if not (w / "READY").exists():
        w.mkdir(parents=True, exist_ok=True)
        for n in ("peaks.bin", "metadata.bin", "fingerprints.npy", "spectra.parquet"):
            if not (w / n).exists():
                os.symlink(full / n, w / n)
        a, b = pd.read_parquet(PUBLIC / "molecules.parquet"), pd.read_parquet(full / "molecules.parquet")
        assert len(a) == len(b) and all((a[c].values == b[c].values).all() for c in ("key", "smiles", "formula", "mass")), "our molecule table differs from the public one"
        shutil.copy2(PUBLIC / "molecules.parquet", w / "molecules.parquet")
        (w / "READY").write_text("molecules.parquet = the public bundle's; arrays = cache/full\n")
    assert sha(w / "molecules.parquet") == PIN["molecules.parquet"]
    return w


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--seed", type=int, required=True, help="the config's seed; the refit stage itself seeds with seed + 1, as in the kit")
    ap.add_argument("--epochs", type=int, default=16, choices=(16, 52), help="16 = the public 16-epoch model's refit, 52 = the public long model's (v80)")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--cpu", action="store_true", help="the full run on CPU (float32, no AMP; about 1 s per step): a hedge when no H100 is free; the 3-hour refit budget "
                                                       "of the config is lifted to 14 hours, nothing else changes")
    ap.add_argument("--cache", default="full", help="full = train.parquet only (the public data); ext1 = prep_ext.py's wider cache")
    a = ap.parse_args()
    for n, want in PIN.items():
        assert sha(PUBLIC / n) == want, f"public bundle file changed: {n}"
    assert sha(KIT / "train.py") == KIT_TRAIN_SHA == sha(PUBLIC / "train.py"), "kit/train.py is not the public bundle's"
    out = ROOT / "runs" / a.run
    if a.smoke and out.exists():
        shutil.rmtree(out)
    assert not (out / "DONE").exists() and not list(out.glob("*.pt")), f"{out} holds a run already"
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((PUBLIC / "config.json").read_text())
    public_seed = cfg["seed"]
    cfg.update({"seed": a.seed, "work": str(work_dir(a.cache)), "output": str(out), "require_gpu": not (a.smoke or a.cpu)})
    epochs = a.epochs
    if a.smoke:
        cfg["steps_per_epoch"], epochs = 5, 2
    device = torch.device("cuda" if torch.cuda.is_available() and not a.cpu else "cpu")
    if cfg["require_gpu"] and device.type != "cuda":
        raise RuntimeError("the refit runs on a GPU (AMP), as the public run did")
    torch.set_num_threads(int(os.environ.get("SLURM_CPUS_PER_TASK", 8)) if a.cpu else min(4, os.cpu_count() or 1))        # GPU runs: as kit.run
    t0 = time.time()
    data = kit.Data(cfg)
    man = pd.read_parquet(PUBLIC / "spectrum_split_manifest.parquet", columns=["key", "source"])
    n0 = len(man)                                    # the competition rows: the whole cache (full) or its prefix (a wider cache)
    same_order = bool(len(data.spec) >= n0 and (man.key.values == data.spec.key.values[:n0]).all() and (man.source.values == data.spec.source.values[:n0]).all())
    assert same_order, "our spectrum order differs from the public manifest"
    external = int(len(data.spec) - n0)
    assert (external == 0) == (a.cache == "full") and (data.spec.source.values[n0:] > 0).all(), "rows after the competition's must be external rows of a wider cache"
    pub = pd.read_parquet(PUBLIC / "molecules.parquet")
    ours = data.mol.set_index("key").loc[pub.key.values]
    assert (ours.split.values == pub.split.values).all() and (ours.smiles.values == pub.smiles.values).all(), "the public molecule rows differ in this cache"
    assert (data.mol.split.eq("validation").sum() == pub.split.eq("validation").sum()), "an external-only molecule may not be a validation identity"
    print(f"data ok: cache {a.cache}: {len(data.mol)} molecules ({len(data.mol) - len(pub)} external-only), {len(data.spec)} spectra ({external} external); "
          f"competition rows = the public manifest; device {device}; seed {a.seed} (public {public_seed}); {time.time() - t0:.0f}s", flush=True)
    res = kit.train_stage(data, cfg, out, device, refit=True, epochs=epochs, deadline=time.monotonic() + (14.0 if a.cpu else cfg["refit_hours"]) * 3600)
    assert res["completed_epochs"] == epochs and not res["time_budget_exhausted"], res
    final = out / "final_model.pt"
    # the bundle's config carries no local path: the notebook reads the model keys only, and the file is uploaded with the model
    (out / "config_used.json").write_text(json.dumps(dict(cfg, work="cache/kit16" if a.cache == "full" else f"cache/{a.cache}", output=f"runs/{a.run}"), indent=2) + "\n")
    check = SpectrumCandidateModel(json.loads((out / "config_used.json").read_text()))        # as the notebook's neural_scores.load_model does
    ck = torch.load(final, map_location="cpu", weights_only=True)
    check.load_state_dict(ck["state_dict"])
    assert ck["epoch"] == epochs and ck["stage"] == "full_refit"
    hist = json.loads((out / "refit_history.json").read_text())
    (out / "history.json").write_text(json.dumps(hist, indent=1) + "\n")
    loss = {h["epoch"]: round(h["loss"], 3) for h in hist}
    result = {"trainer": "experiments/exp031/scorer/kit_refit.py (kit/train.py train_stage(refit=True), unchanged)", "seed": a.seed, "refit_seed": a.seed + 1,
              "public_seed": public_seed, "same_seed_as_public": a.seed == public_seed, "epochs": epochs, "steps_per_epoch": cfg["steps_per_epoch"],
              "total_steps": epochs * cfg["steps_per_epoch"], "loss_by_epoch": loss, "public_refit_loss": PUBLIC_REFIT_LOSS,
              "seconds_per_epoch": round(float(np.mean([h["seconds"] for h in hist])), 1), "device": str(device),
              "gpu": torch.cuda.get_device_name(0) if device.type == "cuda" else None, "amp": device.type == "cuda",
              "final_model_sha256": sha(final), "final_model_bytes": final.stat().st_size, "config_sha256": sha(out / "config_used.json"),
              "public_config_sha256": PIN["config.json"], "spectrum_order_equals_public_manifest": same_order,
              "final_model_training": "full data: all 273,833 molecules (the kit's refit stage); no holdout exists for this model" if a.cache == "full" else
                                      f"all {len(data.mol)} molecules of cache {a.cache}: the 273,833 of train.parquet and {len(data.mol) - len(pub)} external-only ones "
                                      f"({external} external spectra); no holdout exists for this model",
              "cache": a.cache, "molecules": int(len(data.mol)), "spectra": int(len(data.spec)), "external_spectra": external,
              "parameters": int(sum(p.numel() for p in check.parameters())), "torch": torch.__version__, "numpy": np.__version__, "smoke": a.smoke}
    (out / "training_result.json").write_text(json.dumps(result, indent=1) + "\n")
    (out / "DONE").write_text(result["final_model_sha256"] + "\n")
    print("REFIT_DONE", json.dumps(result), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
