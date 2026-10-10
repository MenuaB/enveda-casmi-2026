"""Derive EXP014's attribution quantities from the five public scores (PLAN.md reading rules)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

FULL = 0.393          # P-control public score (submission 56856390); rounded to .001
ROUND = 0.0005        # each public score is rounded to .001 -> +-.0005


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scores", type=Path, required=True, help="json {A-TRAIN,B-PUBCHEM,C-GEN,D-TOP1,E-LIBGATE}")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    s = json.loads(args.scores.read_text())
    missing = [k for k in ("A-TRAIN", "B-PUBCHEM", "C-GEN", "D-TOP1", "E-LIBGATE") if s.get(k) is None]
    d = {"scores": s, "full_p_control": FULL, "missing": missing}
    if "A-TRAIN" in s and s["A-TRAIN"] is not None:
        d["A_share_of_full"] = round(s["A-TRAIN"] / FULL, 3)
    if not missing:
        a, b, c, dd, e = (s[k] for k in ("A-TRAIN", "B-PUBCHEM", "C-GEN", "D-TOP1", "E-LIBGATE"))
        d["other_catalog"] = {"value": round(FULL - a - b - c, 3), "rounding_bound": 4 * ROUND}
        d["ranks_2_25_credit"] = {"value": round(FULL - dd, 3), "rounding_bound": 2 * ROUND}
        d["weak_branch_credit"] = {"value": round(FULL - e, 3), "rounding_bound": 2 * ROUND}
        d["top1_accuracy_proxy"] = dd
        reading = []
        reading.append("A-TRAIN >= .30: non-training molecules earn <= .09" if a >= 0.30 else
                       "A-TRAIN <= .20: catalog molecules already earn most of the score" if a <= 0.20 else
                       "A-TRAIN between .20 and .30: mixed")
        reading.append("B-PUBCHEM ~ 0: the 105M PubChem tier earns nothing measurable" if b < 0.005 else f"B-PUBCHEM = {b}")
        reading.append("C-GEN ~ 0: generation earns nothing measurable" if c < 0.005 else f"C-GEN = {c}")
        reading.append("(.393 - D-TOP1) >= .07: ranks 2-25 hold direct ranking headroom" if FULL - dd >= 0.07 else
                       "(.393 - D-TOP1) < .07: little credit below rank 1")
        reading.append("E-LIBGATE ~ A-TRAIN: gate separates training identities cleanly" if abs(e - a) <= 0.02 else
                       ("E-LIBGATE much below A-TRAIN: training identities are often found through the weak branch"
                        if e < a else "E-LIBGATE above A-TRAIN: protected queries earn beyond training-identity answers"))
        d["pre_registered_readings"] = reading
    d["note"] = ("Public scores are rounded to .001 and cover only the public split; the champion path is not "
                 "bit-reproducible across Kaggle runs (A, B and C reran with different unmasked P-control hashes), "
                 "so sums over separately scored probes carry rerun jitter beyond rounding.")
    args.out.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n")
    print(json.dumps(d, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
