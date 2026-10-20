"""EXP022 Part D: apply the fixed decision rules (decision_rules.json) to the five deep-probe public scores and convert them to molecule counts
with Part B's BENCH conversion (manifests/bench_deep.json).

    deep_profile.py [--scores manifests/probe_scores.json] --out manifests/deep_profile.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
N_PUBLIC = 130
ROUND = 0.0005


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", type=Path, default=HERE / "manifests/probe_scores.json")
    ap.add_argument("--bench", type=Path, default=HERE / "manifests/bench_deep.json")
    ap.add_argument("--out", type=Path, default=HERE / "manifests/deep_profile.json")
    a = ap.parse_args()
    raw = json.load(open(a.scores))
    s = {p: float(raw[p]["publicScore"]) for p in ("D1", "D2", "D3", "D4", "D5")}
    bench = json.load(open(a.bench))
    conv = bench["conversion"]
    cat = s["D1"] + s["D2"]
    rules = [
        {"id": "CAT", "value": round(cat, 4), "threshold": 0.015, "fired": cat >= 0.015, "resolution": "+-.001"},
        {"id": "GEN", "value": s["D3"], "threshold": 0.008, "fired": s["D3"] >= 0.008, "resolution": "+-.0005"},
        {"id": "PC", "value": s["D4"], "threshold": 0.015, "fired": s["D4"] >= 0.015, "resolution": "+-.0005"},
    ]
    fired = [r["id"] for r in rules if r["fired"]]
    counts = {}
    for p, value in s.items():
        c = conv[p]
        if c["c_low"] and c["c_high"]:
            lo = max(0.0, value - ROUND) * N_PUBLIC / c["c_high"]
            hi = (value + ROUND) * N_PUBLIC / c["c_low"]
            mid_c = c["mean_credit_by_subset"].get("WEAK (lib_max<.7)") or c["mean_credit_by_subset"].get("ALL")
            counts[p] = {"score": value, "molecules_range": [round(lo, 1), round(hi, 1)], "molecules_at_weak_band_c": round(value * N_PUBLIC / mid_c, 1) if mid_c else None,
                         "c_used": [c["c_low"], c["c_high"]], "upper_bound_all_at_position_25": round((value + ROUND) * N_PUBLIC * 25, 0)}
    out = {"scores": s, "CAT": round(cat, 4), "rules": rules, "fired": fired or ["NONE"], "counts": counts,
           "d5_share_of_d1": round(s["D5"] / s["D1"], 3) if s["D1"] else None, "n_public_assumed": N_PUBLIC,
           "note": "counts = score x N / mean credit of a credited molecule (BENCH); range from the BENCH subsets' mean credits and score rounding"}
    a.out.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
