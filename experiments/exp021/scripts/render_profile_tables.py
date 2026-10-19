"""EXP021: render manifests/hidden_profile.json as the markdown tables of reports/HIDDEN_PROFILE.md (numbers only; the reading is written by hand).

    render_profile_tables.py [--json PATH]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]


def f(x, nd=3):
    return "n/a" if x is None else f"{x:.{nd}f}".replace("0.", ".", 1) if abs(x) < 1 else f"{x:.{nd}f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=EXP / "manifests/hidden_profile.json")
    d = json.loads(ap.parse_args().json.read_text())
    dec, imp, rules, v2, cells = d["decomposition"], d["implied_composition"], d["decision_table"], d["bench_v2"], d["bench_cells"]
    R = dec["R"]
    sh = dec["shares_of_R"]
    out = []
    out.append("### 1. Decomposition of R's public score (each value rounded to .001; +-.0005 per score)\n")
    out.append("| Cut | Probe(s) | Credit | Share of R |\n|---|---|---:|---:|")
    for name, probe, key, share in (("TRAIN (training identities)", "P1", dec["classes"]["TRAIN"], sh["TRAIN"]), ("PUBCHEM (channel-only)", "P2", dec["classes"]["PUBCHEM"], sh["PUBCHEM"]),
                                    ("OTHER (pool / COCONUT / engine 2, non-train)", "P3", dec["classes"]["OTHER"], sh["OTHER"]), ("GEN (generated)", "P4", dec["classes"]["GEN"], sh["GEN"])):
        out.append(f"| {name} | {probe} | {f(key)} | {sh_fmt(share)} |")
    out.append(f"| **sum of the four** | P1+P2+P3+P4 | **{f(dec['class_sum'])}** | closure gap {dec['closure_gap']:+.4f} vs R {f(R)} ({'within' if dec['closure_ok'] else 'OUTSIDE'} +-.003) |")
    out.append(f"| top-1 hits | P5 | {f(dec['top1'])} | {sh_fmt(sh['top1'])} |\n| ranks 2-25 | R - P5 | {f(dec['ranks_2_25'])} | {sh_fmt(sh['ranks_2_25'])} |")
    out.append(f"| lib_max >= .9 | P6 | {f(dec['lib_hi'])} | {sh_fmt(sh['lib_hi'])} |\n| .7 <= lib_max < .9 | P7 | {f(dec['lib_mid'])} | {sh_fmt(sh['lib_mid'])} |\n| weak band lib_max < .7 | R - P6 - P7 | {f(dec['lib_weak'])} | {sh_fmt(sh['lib_weak'])} |")
    out.append(f"| core adducts ([M+H]+ / [M-H]-) | P8 | {f(dec['core_adduct'])} | {sh_fmt(sh['core_adduct'])} |\n| only other adducts | R - P8 | {f(dec['other_adducts'])} | {sh_fmt(sh['other_adducts'])} |\n")
    out.append("### 2. Implied composition of the hidden public molecules (share = class credit / R's BENCH MRR of the matching stratum)\n")
    out.append("| Class | credit | BENCH MRR range used | share lo | share mid | share hi | molecules at N = 130 (lo / mid / hi) |\n|---|---:|---|---:|---:|---:|---|")
    for k in ("TRAIN", "OTHER", "PUBCHEM", "PUBCHEM_scenario_A_bench_adduct_mix", "PUBCHEM_scenario_B_all_core"):
        v = imp[k]
        out.append(f"| {k} | {f(v['credit'])} | {v['mrr_range'][0]:.3f}-{v['mrr_range'][1]:.3f} | {f(v['share_lo'])} | {f(v['share_mid'])} | {f(v['share_hi'])} | {v['n_lo']:.0f} / {v['n_mid']:.0f} / {v['n_hi']:.0f} |")
    u = imp["unexplained_zero_credit_share"]
    out.append(f"| unexplained (R scores ~0) | | | {f(u['lo'])} | {f(u['mid'])} | {f(u['hi'])} | {u['lo']*130:.0f} / {u['mid']*130:.0f} / {u['hi']*130:.0f} |\n")
    out.append("Model-free bounds on credited molecules (one credited molecule earns between 1/25 and 1): " + "; ".join(f"{k} {v['lo']:.0f}-{v['hi']:.0f}" for k, v in imp["model_free_credited_molecules"].items()) + f". Top-1 hits: {imp['top1_hits_exact']['molecules']:.0f} molecules (P5 x 130).\n")
    out.append("BENCH cells used (R's MRR, 95% molecule bootstrap): " + "; ".join(f"{k} {v['mrr']:.3f} [{v['lo']:.3f}, {v['hi']:.3f}] n={v['n']}" for k, v in cells.items()) + "\n")
    out.append("### 3. BENCH v2 weights and strata to drop\n")
    out.append("| BENCH stratum | hidden counterpart | weight (mid) | lo | hi | normalised over scored strata |\n|---|---|---:|---:|---:|---:|")
    for k, v in v2["weights"].items():
        out.append(f"| {k} | {v['means']} | {f(v['weight_mid'])} | {f(v['weight_lo'])} | {f(v['weight_hi'])} | {f(v.get('weight_scored_strata_normalised'))} |")
    out.append("\nDrop from selection (upper end of the implied hidden share below .03): " + (", ".join(f"{k} ({why})" for k, why in v2["drop"].items()) if v2["drop"] else "none by the numeric rule") + "\n")
    out.append("### 4. Pre-written decision table, applied (thresholds in decision_rules.json, written before any score was read)\n")
    out.append("| Rule | value | threshold / test | triggered |\n|---|---|---|---|")
    r = rules
    out.append(f"| PUBCHEM credit <= .02 | {f(r['pubchem_stop']['value'])} | <= .02 | **{r['pubchem_stop']['triggered']}**{' (borderline)' if r['pubchem_stop']['borderline'] else ''} |")
    out.append(f"| R - TOP1 >= .06 | {f(r['ranking_target']['value'])} | >= .06 | **{r['ranking_target']['triggered']}**{' (borderline)' if r['ranking_target']['borderline'] else ''} |")
    out.append(f"| weak band >= .10 | {f(r['weak_band_target']['value'])} | >= .10 | **{r['weak_band_target']['triggered']}**{' (borderline)' if r['weak_band_target']['borderline'] else ''} |")
    g = r["gen_option"]
    out.append(f"| GEN ~ 0 and ABSENT non-trivial | GEN {f(g['gen_credit'])}; unexplained share mid {f(g['unexplained_share_mid'])} (lo {f(g['unexplained_share_lo'])}) | GEN <= .005 and mid >= .10 | **{g['triggered']}** |")
    n = r["noncore_target"]
    out.append(f"| non-core adducts: little credit and many | credit {f(n['credit'])}; implied share mid {f(n['implied_noncore_share_mid'])} | credit <= .03 and share >= .10 | **{n['triggered']}** (model-dependent: BENCH non-core MRR is ~.015) |")
    print("\n".join(out))


def sh_fmt(x):
    return f"{x:.1%}"


if __name__ == "__main__":
    main()
