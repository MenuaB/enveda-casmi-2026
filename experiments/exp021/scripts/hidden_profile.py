"""EXP021 Part C: the numbers behind reports/HIDDEN_PROFILE.md.

Reads manifests/probe_scores.json (public scores of R and the probes, rounded to .001), manifests/bench_profile_R_per_molecule.csv (R's BENCH credit per molecule) and
decision_rules.json (thresholds written before any score was read). Writes manifests/hidden_profile.json and prints markdown tables.

Everything here is arithmetic on partitions of R's own lists, so there is no model of noise across systems: only the rounding of each public score (+-.0005), the size of the
public split (about 130 molecules, one molecule ~ .0077) and, for the implied composition, the uncertainty of R's BENCH MRR per matching stratum (molecule-level bootstrap).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

EXP = Path(__file__).resolve().parents[1]
ROUND = 0.0005
SEED = 21


def score(scores: dict, name: str) -> float | None:
    value = (scores.get(name) or {}).get("publicScore")
    return None if value in (None, "") else float(value)


def interval(value: float, k: int = 1) -> tuple[float, float]:
    return value - k * ROUND, value + k * ROUND


def bootstrap_mrr(values: np.ndarray, n: int = 10000) -> tuple[float, float, float]:
    rng = np.random.default_rng(SEED)
    means = np.array([rng.choice(values, size=len(values)).mean() for _ in range(n)])
    return float(values.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def decomposition(s: dict, rules: dict) -> dict:
    R = s["R"]
    tol = rules["operational"]["closure_tolerance"]
    classes = {"TRAIN": s["P1"], "PUBCHEM": s["P2"], "OTHER": s["P3"], "GEN": s["P4"]}
    total = sum(classes.values())
    out = {"R": R, "classes": classes, "class_sum": round(total, 4), "closure_gap": round(total - R, 4), "closure_ok": abs(total - R) <= tol + 1e-9,
           "top1": s["P5"], "ranks_2_25": round(R - s["P5"], 4), "lib_hi": s["P6"], "lib_mid": s["P7"], "lib_weak": round(R - s["P6"] - s["P7"], 4),
           "core_adduct": s["P8"], "other_adducts": round(R - s["P8"], 4)}
    out["shares_of_R"] = {k: round(v / R, 3) for k, v in {**classes, "top1": s["P5"], "ranks_2_25": R - s["P5"], "lib_hi": s["P6"], "lib_mid": s["P7"], "lib_weak": R - s["P6"] - s["P7"],
                                                           "core_adduct": s["P8"], "other_adducts": R - s["P8"]}.items()}
    out["rounding"] = {"single_score": ROUND, "difference_of_two": 2 * ROUND, "class_sum_of_four": 4 * ROUND, "weak_band": 3 * ROUND}
    return out


def bench_cells(frame: pd.DataFrame) -> dict:
    """R's BENCH MRR (with bootstrap interval) for the cells the hidden classes are matched to."""
    def cell(mask) -> dict:
        v = frame.loc[mask, "rr"].to_numpy()
        m, lo, hi = bootstrap_mrr(v)
        return {"n": int(len(v)), "mrr": round(m, 4), "lo": round(lo, 4), "hi": round(hi, 4)}
    st = frame.stratum
    return {"LIB": cell(st == "LIB"), "POOL": cell(st == "POOL"), "PUBCHEM": cell(st == "PUBCHEM"), "ABSENT": cell(st == "ABSENT"),
            "PUBCHEM_core": cell((st == "PUBCHEM") & frame.core), "PUBCHEM_noncore": cell((st == "PUBCHEM") & ~frame.core),
            "ALL_core": cell(frame.core), "ALL_noncore": cell(~frame.core),
            "LIB_POOL": cell(st.isin(["LIB", "POOL"])), "ALL": cell(st.notna())}


def implied_composition(dec: dict, cells: dict, rules: dict) -> dict:
    """Share of hidden public molecules per class = class credit / R's BENCH MRR of the matching stratum. Ranges use the rounding of the credit and the BENCH interval.

    Matching: TRAIN -> LIB (answers with a library structure; MRR may be higher still, so the upper MRR bound is 1.0), OTHER -> POOL, PUBCHEM -> PUBCHEM (overall, with the core / non-core
    cells widening the interval), GEN -> no BENCH analogue (reported only by the model-free bounds). The unexplained remainder is the share R scores ~0 on.
    """
    N = rules["operational"]["N_public_molecules"]
    c = dec["classes"]
    def share(credit: float, m_lo: float, m_hi: float) -> dict:
        lo = max(credit - ROUND, 0.0) / m_hi
        hi = (credit + ROUND) / max(m_lo, 1e-9)
        mid = credit / ((m_lo + m_hi) / 2)
        return {"credit": credit, "mrr_range": [round(m_lo, 3), round(m_hi, 3)], "share_lo": round(lo, 3), "share_mid": round(mid, 3), "share_hi": round(min(hi, 1.0), 3),
                "n_lo": round(lo * N, 1), "n_mid": round(mid * N, 1), "n_hi": round(min(hi, 1.0) * N, 1)}
    pc_a, pc_b = cells["PUBCHEM"], cells["PUBCHEM_core"]      # A: hidden adduct mix like BENCH's; B: every hidden PubChem-only answer has a core-adduct spectrum
    out = {
        "TRAIN": share(c["TRAIN"], cells["LIB"]["lo"], 1.0),
        "OTHER": share(c["OTHER"], cells["POOL"]["lo"], cells["POOL"]["hi"]),
        "PUBCHEM": share(c["PUBCHEM"], pc_a["lo"], pc_b["hi"]),
    }
    out["PUBCHEM_scenario_A_bench_adduct_mix"] = share(c["PUBCHEM"], pc_a["lo"], pc_a["hi"])
    out["PUBCHEM_scenario_B_all_core"] = share(c["PUBCHEM"], pc_b["lo"], pc_b["hi"])
    lo_sum = sum(out[k]["share_lo"] for k in ("TRAIN", "OTHER", "PUBCHEM"))
    hi_sum = sum(out[k]["share_hi"] for k in ("TRAIN", "OTHER", "PUBCHEM"))
    mid_sum = sum(out[k]["share_mid"] for k in ("TRAIN", "OTHER", "PUBCHEM"))
    out["unexplained_zero_credit_share"] = {"lo": round(max(1 - hi_sum, 0), 3), "mid": round(max(1 - mid_sum, 0), 3), "hi": round(max(1 - lo_sum, 0), 3),
                                            "note": "molecules R scores ~0 on (truth outside the lists or in classes without BENCH analogue, e.g. GEN misses): 1 - sum of the three class shares"}
    # model-free bounds: one credited molecule earns between 1/25 and 1
    out["model_free_credited_molecules"] = {k: {"lo": round(max(v - ROUND, 0) * N, 1), "hi": round((v + ROUND) * 25 * N, 1)} for k, v in c.items()}
    out["top1_hits_exact"] = {"molecules": round(dec["top1"] * N, 1), "note": "P5 is top-1 accuracy: hits = P5 x N, resolution one molecule"}
    return out


def apply_rules(dec: dict, implied: dict, cells: dict, rules: dict) -> dict:
    op, c = rules["operational"], dec["classes"]
    unexplained = implied["unexplained_zero_credit_share"]
    noncore_credit = dec["other_adducts"]
    noncore_share_mid = noncore_credit / ((cells["ALL_noncore"]["lo"] + cells["ALL_noncore"]["hi"]) / 2) if noncore_credit > 0 else None
    verdicts = {
        "pubchem_stop": {"value": c["PUBCHEM"], "threshold": 0.02, "triggered": c["PUBCHEM"] <= 0.02, "borderline": abs(c["PUBCHEM"] - 0.02) <= 2 * ROUND},
        "ranking_target": {"value": dec["ranks_2_25"], "threshold": 0.06, "triggered": dec["ranks_2_25"] >= 0.06, "borderline": abs(dec["ranks_2_25"] - 0.06) <= 2 * ROUND},
        "weak_band_target": {"value": dec["lib_weak"], "threshold": 0.10, "triggered": dec["lib_weak"] >= 0.10, "borderline": abs(dec["lib_weak"] - 0.10) <= 3 * ROUND},
        "gen_option": {"gen_credit": c["GEN"], "gen_approx_zero": c["GEN"] <= 0.005, "unexplained_share_mid": unexplained["mid"], "unexplained_share_lo": unexplained["lo"],
                       "absent_non_trivial_mid": unexplained["mid"] >= 0.10, "absent_non_trivial_lo": unexplained["lo"] >= 0.10,
                       "triggered": c["GEN"] <= 0.005 and unexplained["mid"] >= 0.10},
        "noncore_target": {"credit": noncore_credit, "little_credit": noncore_credit <= 0.03, "implied_noncore_share_mid": None if noncore_share_mid is None else round(noncore_share_mid, 3),
                           "many": bool(noncore_share_mid is not None and noncore_share_mid >= 0.10), "triggered": bool(noncore_credit <= 0.03 and noncore_share_mid is not None and noncore_share_mid >= 0.10)},
    }
    return verdicts


def bench_v2(implied: dict, cells: dict, rules: dict) -> dict:
    """Stratum weights for a blended BENCH number that follows the hidden composition (central share), and the strata to drop."""
    drop_below = 0.03
    cells_map = {"LIB": ("TRAIN", "answers with a library structure (hidden TRAIN class)"), "POOL": ("OTHER", "catalogue structures (pool / COCONUT / engine 2) without training spectra"),
                 "PUBCHEM": ("PUBCHEM", "PubChem-only answers")}
    weights, drops = {}, {}
    for stratum, (cls, what) in cells_map.items():
        s = implied[cls]
        weights[stratum] = {"weight_mid": s["share_mid"], "weight_lo": s["share_lo"], "weight_hi": s["share_hi"], "means": what}
        if s["share_hi"] < drop_below:
            drops[stratum] = f"upper end of the implied hidden share {s['share_hi']} < {drop_below}"
    weights["ABSENT"] = {"weight_mid": implied["unexplained_zero_credit_share"]["mid"], "weight_lo": implied["unexplained_zero_credit_share"]["lo"], "weight_hi": implied["unexplained_zero_credit_share"]["hi"],
                         "means": "molecules R scores ~0 on; BENCH ABSENT scores 0 for every system, so its weight does not move a blended number: use it only to rescale the others"}
    total_mid = sum(v["weight_mid"] for k, v in weights.items() if k != "ABSENT")
    for k, v in weights.items():
        if k != "ABSENT":
            v["weight_scored_strata_normalised"] = round(v["weight_mid"] / total_mid, 3) if total_mid else None
    return {"weights": weights, "drop": drops, "drop_threshold": drop_below,
            "identity": "sum over strata of weight_mid x R's BENCH MRR reproduces R's public score by construction (it is the calibration identity, not a validation)"}


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", type=Path, default=EXP / "manifests/probe_scores.json")
    ap.add_argument("--out", type=Path, default=EXP / "manifests/hidden_profile.json")
    args = ap.parse_args()
    rules = json.loads((EXP / "decision_rules.json").read_text())
    scores = json.loads(args.scores.read_text())
    s = {k: score(scores, k) for k in ("R", "CTRL", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8")}
    missing = [k for k, v in s.items() if v is None and k != "CTRL"]
    if missing:
        raise SystemExit(f"missing public scores: {missing}")
    frame = pd.read_csv(EXP / "manifests/bench_profile_R_per_molecule.csv")
    dec = decomposition(s, rules)
    cells = bench_cells(frame)
    implied = implied_composition(dec, cells, rules)
    verdicts = apply_rules(dec, implied, cells, rules)
    v2 = bench_v2(implied, cells, rules)
    result = {"scores": s, "control": {"score": s["CTRL"], "expected": rules["operational"]["control_expected"],
                                      "ok": None if s["CTRL"] is None else s["CTRL"] >= rules["operational"]["control_ok_at_or_above"]},
              "decomposition": dec, "bench_cells": cells, "implied_composition": implied, "decision_table": verdicts, "bench_v2": v2}
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
