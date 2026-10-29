"""EXP025 Part C: NOH third-engine lists for BENCH molecules without an [M+H]+ spectrum, from EXP020's candidate sets (formula-restricted, k <= 3 hypotheses) and Mirror scores.

Frozen EXP020 settings (not retuned here): two-step preselection (ECFP4 + prior over all candidates -> top 4,000; full fingerprint score + prior -> N_max 500), prior weight a0 = 1.0 in the
preselection, final = z(forward) + a z(prior) + b z(fingerprint) with a = .5, b = 4, forward = mean over at most 4 spectra. What EXP025 chooses on half T: the list size K, the engine weight W3
(in noh_replay variants) and whether the forward term is used.

  FP     fingerprint + prior only (no forward model; all no-[M+H]+ molecules)
  MIR    + the Mirror on the NATIVE adducts (Mirror-clean molecules that have EXP020 scores: half T `mirror_T10k`, half C `mirror_C500`)
  FPR    FP + the FPNet f.z of the spectra relabelled as [M+H]+ (needs `fz_relabel` files from noh_fpnet_scores.py)

    noh_lists.py OUT_DIR --variant FP|MIR|FPR [--k 25] [--lam 1.0]
Labels are never read; the candidate sets and scores are label-free.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp020"))
sys.path.insert(0, str(REPO / "experiments/exp020/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp020/replay"))
import part_c as PC  # noqa: E402
import b5_combine as B5  # noqa: E402
import common as C20  # noqa: E402
import mf_lists as ML  # noqa: E402

D25 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025")
SET = dict(nmax=500, a0=1.0, a=0.5, b=4.0, x=4000, max_spectra=4)
TAG = {"T": "mirror_T10k", "C": "mirror_C500"}


def no_h_molecules() -> pd.DataFrame:
    lab = PC.add_groups(PC.EB.load_labels())
    return lab[lab.group != "HAS_H"][["molecule_id", "group", "half", "mirror_seen", "stratum"]]


def fp_list(mid: str, k: int, relabel_weight: float = 0.0) -> list | None:
    f = C20.D20 / f"cand/mol/{mid}.parquet"
    if not f.exists():
        return None
    d = pd.read_parquet(f, columns=["key", "smiles", "fz", "fp1", "pop"])
    order = B5.two_step_order(d, SET["x"], SET["a0"])[: SET["nmax"]]
    sub = d.iloc[order]
    s = SET["a"] * B5.z(sub["pop"].to_numpy(float)) + SET["b"] * B5.z(sub["fz"].to_numpy(float))
    if relabel_weight:
        fr = D25 / f"noh/fz_relabel/{mid}.npy"
        if not fr.exists():
            return None
        s = s + relabel_weight * SET["b"] * B5.z(np.load(fr)[order].astype(float))
    top = np.argsort(-s, kind="stable")[:k]
    return sub.smiles.to_numpy()[top].tolist()


def mir_list(mid: str, half: str, k: int) -> list | None:
    d = B5.load_molecule(mid, TAG[half], SET["x"], SET["max_spectra"])
    if d is None:
        return None
    r = ML.mf_one(d, SET["a"], SET["b"], "mean", SET["nmax"], k_all=k)
    return r["all"]["smiles"][:k] if r else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--variant", required=True, choices=("FP", "MIR", "FPR"))
    ap.add_argument("--k", type=int, default=25)
    ap.add_argument("--lam", type=float, default=1.0)
    a = ap.parse_args()
    mols = no_h_molecules()
    lists, skipped = {}, {"no_candidates": 0, "no_scores": 0, "seen_excluded": 0}
    for r in mols.itertuples(index=False):
        if a.variant == "FP":
            lst = fp_list(r.molecule_id, a.k)
        elif a.variant == "FPR":
            lst = fp_list(r.molecule_id, a.k, a.lam)
        else:
            if r.mirror_seen:
                skipped["seen_excluded"] += 1
                continue
            lst = mir_list(r.molecule_id, r.half, a.k)
        if lst:
            lists[r.molecule_id] = lst
        else:
            skipped["no_scores" if a.variant == "MIR" else "no_candidates"] += 1
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(lists))
    meta = dict(variant=a.variant, k=a.k, lam=a.lam, settings=SET, molecules=len(lists), skipped=skipped,
                by_group_half={f"{g}|{h}": int(n) for (g, h), n in mols[mols.molecule_id.isin(lists)].groupby(["group", "half"]).size().items()})
    Path(str(a.out) + ".meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
