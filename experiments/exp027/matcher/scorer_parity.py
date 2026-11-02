"""EXP027 Part M: validity check of the inference path (DECISIONS 26). Not a gate reading; no proxy set is touched.

    scorer_parity.py --ckpt best.pt --out parity.json [--n 300] [--device cuda]

The same fold-0 validation instances (clean and hypothesis-decoy) are scored by (a) the training forward path (collate -> to_device -> model, bf16, as `train.evaluate`) and (b) `Scorer.score` on spectrum
dictionaries rebuilt from the packed rows, which is the shape `eval_proxy.spectra_of` produces. Reports per set: MRR of each path, the share of instances whose truth rank is identical, the largest score difference.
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


def truth_rank(scores: np.ndarray) -> int:
    s = np.where(np.isfinite(scores), scores, -np.inf)
    return int(1 + (s[1:] >= s[0]).sum())          # ties against the truth, as the fail-closed training MRR does


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    sc = Scorer(a.ckpt, a.device)
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)["args"]
    store = DT.Store(Path(ck["pools"]), None if str(ck.get("no_twins")) == "True" else Path(ck["twins"]), Path(ck["cat"]), int(ck["seed"]), dreams=ck.get("spec_init") == "dreams")
    res = {"ckpt": str(a.ckpt), "step": sc.step, "n_requested": a.n}
    for name, hyp in (("clean", False), ("hyp", True)):
        insts = DT.validation_set(store, a.n, hyp=hyp, seed=int(ck["seed"]))
        orig = store.packed.peaks
        # record the packed rows each instance was built from (Store.spectra calls packed.peaks(row) once per spectrum, in order)
        ra, rb, md = [], [], 0.0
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
            # (b) Scorer path
            sb = sc.score(spectra, ins["cands"])
            ok = np.isfinite(sa) & np.isfinite(sb)
            md = max(md, float(np.abs(sa[ok] - sb[ok]).max()) if ok.any() else 0.0)
            ra.append(truth_rank(sa))
            rb.append(truth_rank(sb))
        ra, rb = np.array(ra), np.array(rb)
        res[name] = {"instances": len(insts), "mrr_training_path": float((1 / ra).mean()), "mrr_scorer_path": float((1 / rb).mean()), "truth_rank_identical": float((ra == rb).mean()),
                     "max_abs_score_difference": md, "top1_training_path": float((ra == 1).mean()), "top1_scorer_path": float((rb == 1).mean())}
    logged = {"clean": 0.5224829285939534, "hyp": 0.5744907595316568} if int(sc.step or 0) == 108000 else {}
    res["logged_validation_mrr_at_step"] = logged
    res["pass"] = bool(logged) and all(res[k]["truth_rank_identical"] >= 0.97 and abs(res[k]["mrr_training_path"] - res[k]["mrr_scorer_path"]) <= 0.01 and abs(res[k]["mrr_scorer_path"] - logged[k]) <= 0.06
                                        for k in ("clean", "hyp"))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
