"""EXP027 Part M: score resolution and tie handling of the trained matcher (DECISIONS 29). No proxy set is touched.

    score_resolution.py --ckpt best.pt --out result.json [--n 300] [--device cuda]

Fold-0 validation instances (clean and hypothesis-decoy) are scored through the training forward path (collate -> to_device -> model, batches of 16, no in-batch columns) twice: with bf16 autocast (as trained) and
in fp32 and with the output head resolved in fp32 (`Matcher.head_mode` fp32_last / fp32_all, DECISIONS 30). Per set and numeric mode: offset and spread of the scores per instance, the share of instances where the truth shares its exact score with at least one negative, and the truth's MRR under three tie
rules: ties for the truth (strict `>`, the rule of `train.listwise_loss` and of every logged validation score), ties against the truth (`>=`), ties split (expected reciprocal rank under random tie order).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as DT  # noqa: E402
from score import Scorer  # noqa: E402


MODES = (("bf16", True, "bf16"), ("fp32", False, "bf16"), ("fp32_last", True, "fp32_last"), ("fp32_all", True, "fp32_all"))   # (name, autocast bf16, head mode)


def rr_rules(s: np.ndarray) -> tuple[float, float, float, int]:
    """s: scores of the valid columns, truth first. -> (rr ties for truth, rr ties against truth, rr ties split, ties with truth)."""
    t = s[0]
    greater = int((s[1:] > t).sum())
    ties = int((s[1:] == t).sum())
    split = float(np.mean([1.0 / (greater + 1 + j) for j in range(ties + 1)]))
    return 1.0 / (greater + 1), 1.0 / (greater + ties + 1), split, ties


@torch.no_grad()
def scores_of(model, instances, device, bf16: bool, bs=16, head_mode="bf16"):
    model.eval()
    model.head_mode = head_mode
    out = []
    for lo in range(0, len(instances), bs):
        chunk = instances[lo:lo + bs]
        b = DT.to_device(DT.collate(chunk, n_inbatch=0), device)
        with torch.autocast(device.type, dtype=torch.bfloat16, enabled=bf16 and device.type == "cuda"):
            s = model(b)
        s = s.float().cpu().numpy()
        v = b["valid"].cpu().numpy()
        out.extend(s[i][v[i]] for i in range(len(chunk)))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    sc = Scorer(a.ckpt, a.device)
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)["args"]
    seed = int(ck["seed"])
    store = DT.Store(Path(ck["pools"]), None if str(ck.get("no_twins")) == "True" else Path(ck["twins"]), Path(ck["cat"]), seed, dreams=ck.get("spec_init") == "dreams")
    dev = torch.device(a.device)
    res = {"ckpt": str(a.ckpt), "step": sc.step, "n": a.n}
    for name, hyp in (("clean", False), ("hyp", True)):
        insts = DT.validation_set(store, a.n, hyp=hyp, seed=seed)
        for mode, bf16, head in MODES:
            sc_list = scores_of(sc.model, insts, dev, bf16, head_mode=head)
            r = np.array([rr_rules(s) for s in sc_list])
            mean_score = np.array([s.mean() for s in sc_list])
            spread = np.array([s.std() for s in sc_list])
            uniq = np.array([len(np.unique(s)) / len(s) for s in sc_list])
            res[f"{name}_{mode}"] = {
                "instances": len(sc_list),
                "mrr_ties_for_truth": float(r[:, 0].mean()), "mrr_ties_against_truth": float(r[:, 1].mean()), "mrr_ties_split": float(r[:, 2].mean()),
                "share_instances_truth_tied": float((r[:, 3] > 0).mean()), "mean_ties_with_truth": float(r[:, 3].mean()),
                "score_mean_per_instance": {"median": float(np.median(mean_score)), "p10": float(np.percentile(mean_score, 10)), "p90": float(np.percentile(mean_score, 90))},
                "score_std_within_instance": {"median": float(np.median(spread)), "p10": float(np.percentile(spread, 10)), "p90": float(np.percentile(spread, 90))},
                "share_distinct_values_per_instance_median": float(np.median(uniq)),
            }
            if mode == "bf16":
                keep = sc_list
            else:
                d = [np.abs(x - y).max() for x, y in zip(keep, sc_list)]
                res[f"{name}_bf16_vs_{mode}_max_abs_diff"] = {"median": float(np.median(d)), "max": float(np.max(d))}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
