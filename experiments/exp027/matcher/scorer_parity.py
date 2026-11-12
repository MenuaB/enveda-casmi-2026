"""EXP027 Part M: validity check of the inference path (DECISIONS 26). Not a gate reading; no proxy set is touched.

    scorer_parity.py --ckpt best.pt --out parity.json [--n 300] [--device cuda] [--head-mode fp32_last]

The same fold-0 validation instances (clean and hypothesis-decoy) are scored by (a) the training forward path (collate -> to_device -> model, bf16, as `train.evaluate`) and (b) `Scorer.score` on spectrum
dictionaries rebuilt from the packed rows, which is the shape `eval_proxy.spectra_of` produces. Reports per set: MRR of each path, the share of instances whose truth rank is identical, the largest score difference.
Third version (DECISIONS 32): the gated `Scorer` reading feeds the spectra in the instance's own order (`reorder=False`); the default `Scorer` order (core adducts first) is reported per number of spectra and not gated.
Second version (DECISIONS 30): both paths run with the chosen `--head-mode`, ties are split (`score_resolution.rr_rules`), and the chosen mode's MRR is checked against the bf16 reading of the same instances:
it must lie in [ties-against-truth - .005, ties-for-truth + .005] and be at least the tie-split value - .02. The comparison with the logged (tie-inflated) validation value is dropped.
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
from score_resolution import rr_rules  # noqa: E402


def rules(scores: np.ndarray) -> tuple:
    return rr_rules(scores[np.isfinite(scores)])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--head-mode", default="fp32_last", choices=["bf16", "fp32_last", "fp32_all"])
    a = ap.parse_args()
    sc = Scorer(a.ckpt, a.device, head_mode=a.head_mode)
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)["args"]
    store = DT.Store(Path(ck["pools"]), None if str(ck.get("no_twins")) == "True" else Path(ck["twins"]), Path(ck["cat"]), int(ck["seed"]), dreams=ck.get("spec_init") == "dreams")
    res = {"ckpt": str(a.ckpt), "step": sc.step, "n_requested": a.n, "head_mode": a.head_mode}
    for name, hyp in (("clean", False), ("hyp", True)):
        insts = DT.validation_set(store, a.n, hyp=hyp, seed=int(ck["seed"]))
        orig = store.packed.peaks
        # record the packed rows each instance was built from (Store.spectra calls packed.peaks(row) once per spectrum, in order)
        ra, rb, rbf, rd, nsp, md = [], [], [], [], [], 0.0
        for ins in insts:
            log = []
            def rec(r, _o=orig, _l=log):
                _l.append(int(r))
                return _o(r)
            store.packed.peaks = rec
            # rebuild the instance with the same rng so the same rows are drawn; the packed rows are the record
            again = store.instance(ins["key"], DT.stable_rng("valinst", int(ck["seed"]), ins["key"], hyp), hard_nearest=True, hyp=hyp)
            store.packed.peaks = orig
            assert again["cands"] == ins["cands"], "rebuilt instance differs"
            spectra = []
            for r in log:
                mz, it = orig(r)
                spectra.append(dict(mz=np.asarray(mz, float), it=np.asarray(it, float), prec=float(store.m_pmz[r]), adduct=store.m_adduct[r], positive=int(store.m_pol[r]) > 0,
                                    instrument=store.m_inst[r], ce_ev=float(store.m_ce[r]) if np.isfinite(store.m_ce[r]) else None))
            # (a) training forward path
            b = DT.to_device(DT.collate([ins], n_inbatch=0), sc.device)
            with torch.no_grad(), torch.autocast(sc.device.type, dtype=torch.bfloat16, enabled=sc.device.type == "cuda"):
                sa = sc.model(b)[0].float().cpu().numpy()[: len(ins["cands"])]
                sc.model.head_mode = "bf16"
                sa_bf = sc.model(b)[0].float().cpu().numpy()[: len(ins["cands"])]
                sc.model.head_mode = a.head_mode
            # (b) Scorer path
            sb = sc.score(spectra, ins["cands"], reorder=False)
            sd = sc.score(spectra, ins["cands"])               # production order: core adducts first
            ok = np.isfinite(sa) & np.isfinite(sb)
            md = max(md, float(np.abs(sa[ok] - sb[ok]).max()) if ok.any() else 0.0)
            ra.append(rules(sa))
            rb.append(rules(sb))
            rbf.append(rules(sa_bf))
            rd.append(rules(sd))
            nsp.append(len(spectra))
        ra, rb, rbf, rd, nsp = np.array(ra), np.array(rb), np.array(rbf), np.array(rd), np.array(nsp)
        # a rank is "identical" when both paths give the truth the same expected reciprocal rank
        res[name] = {"instances": len(insts), "mrr_training_path": float(ra[:, 2].mean()), "mrr_scorer_path": float(rb[:, 2].mean()), "truth_rank_identical": float(np.isclose(ra[:, 2], rb[:, 2], atol=1e-9).mean()),
                     "max_abs_score_difference": md, "top1_training_path": float((ra[:, 0] == 1).mean()), "top1_scorer_path": float((rb[:, 0] == 1).mean()),
                     "bf16_head_reading": {"ties_for_truth": float(rbf[:, 0].mean()), "ties_split": float(rbf[:, 2].mean()), "ties_against_truth": float(rbf[:, 1].mean())},
                     "share_instances_truth_tied_chosen_mode": float((ra[:, 3] > 0).mean())}
        r = res[name]
        r["order_sensitivity_default_scorer_vs_training_path"] = {
            g: {"n": int(m.sum()), "mrr_training_path": float(ra[m, 2].mean()), "mrr_default_scorer": float(rd[m, 2].mean()), "truth_rank_identical": float(np.isclose(ra[m, 2], rd[m, 2], atol=1e-9).mean()),
                "truth_rank_identical_matched_order": float(np.isclose(ra[m, 2], rb[m, 2], atol=1e-9).mean())}
            for g, m in (("1", nsp == 1), ("2", nsp == 2), ("3", nsp == 3), ("4+", nsp >= 4)) if m.any()}
        r["mrr_default_scorer_all"] = float(rd[:, 2].mean())
        r["truth_rank_identical_default_scorer_all"] = float(np.isclose(ra[:, 2], rd[:, 2], atol=1e-9).mean())
        r["consistent_with_bf16_reading"] = bool(r["bf16_head_reading"]["ties_against_truth"] - 0.005 <= r["mrr_training_path"] <= r["bf16_head_reading"]["ties_for_truth"] + 0.005
                                                 and r["mrr_training_path"] >= r["bf16_head_reading"]["ties_split"] - 0.02)
    res["pass"] = all(res[k]["truth_rank_identical"] >= 0.97 and abs(res[k]["mrr_training_path"] - res[k]["mrr_scorer_path"]) <= 0.01 and res[k]["consistent_with_bf16_reading"] for k in ("clean", "hyp"))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
