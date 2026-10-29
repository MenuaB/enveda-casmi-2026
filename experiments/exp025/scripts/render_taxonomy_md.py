"""EXP025 Part B: render reports/NOH_TAXONOMY.md from the taxonomy and FPNet-remap outputs (all numbers come from the files; prose is fixed text)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D25 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025")
OUT = Path(sys.argv[1])
tax = D25 / "taxonomy"
rows = pd.read_csv(tax / "taxonomy_rows.csv")
counts = pd.read_csv(tax / "taxonomy_counts.csv", index_col=0)
detail = json.loads((tax / "taxonomy_detail.json").read_text())
wadd = pd.read_csv(tax / "w_per_adduct.csv")
remap_rows = pd.read_csv(D25 / "remap/fpnet_remap_rows.csv")
remap = json.loads((D25 / "remap/fpnet_remap_summary.json").read_text())
ORDER = ["NH4_WL", "NEG_ONLY", "OTHER", "NO_H (3 groups)", "HAS_H"]


def md(df: pd.DataFrame, fmt="{:.3f}") -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(fmt.format(v) if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |")
    return "\n".join(out)


tab = counts.reindex(ORDER).reset_index().rename(columns={"group": "group"})
tab.columns = ["group", "W", "S", "F", "E", "R", "n"]
shares = tab.copy()
for c in "WSFER":
    shares[c] = (tab[c] / tab.n).map(lambda v: f"{100*v:.1f}%")
combined = tab.copy()
for c in "WSFER":
    combined[c] = [f"{a} ({b})" for a, b in zip(tab[c], shares[c])]

# per-half table (diagnostic only; the fix is tuned on half T)
half = rows[rows.group != "HAS_H"].groupby(["half", "cls"]).size().unstack(fill_value=0).reindex(columns=list("WSFER"), fill_value=0).reset_index()

# E-step detail
e_rows = []
for g in ("NH4_WL", "NEG_ONLY", "OTHER", "HAS_H"):
    v = detail["E_by_group"][g]
    e_rows.append(dict(group=g, n_E=v["n"], in_any_engine_list=v["in_any_engine_list"], in_engine1_top25=v["in_e1"], in_engine2_top40=v["in_e2"], in_pubchem_top25=v["in_pc"],
                       fp_prior_top500=f"{100*v['rank_comb_all_top500']:.1f}%", fp_prior_top25=f"{100*v['rank_comb_all_top25']:.1f}%", median_rank_in_hypothesis_set=int(round(v["rank_comb_all_median"])),
                       hypothesis_set_median=int(v["all_hyp_set_median"])))
e_tab = pd.DataFrame(e_rows)

# stand-alone ceiling of an FP + prior ordered list (E molecules only, group average)
ceil_rows = []
for g, s in rows.groupby("group"):
    r = s[s.cls == "E"].rank_comb_all
    ceil_rows.append(dict(group=g, n=len(s), B0_MRR=float(np.where(s.rank_final > 0, 1 / s.rank_final.clip(lower=1), 0).mean()),
                          standalone_FPprior_gain_on_E=float(np.where(r <= 25, 1 / r.clip(lower=1), 0).sum() / len(s)), E_in_top25=int((r <= 25).sum()), E_in_top500=int((r <= 500).sum())))
ceil = pd.DataFrame(ceil_rows).set_index("group").reindex(["NH4_WL", "NEG_ONLY", "OTHER", "HAS_H"]).reset_index()

fm = detail["formula_recall_by_group"]
f_tab = pd.DataFrame([dict(group=g, k_le3_selected=f"{100*fm[g]['k_selected']:.1f}%", top1=f"{100*fm[g]['top1']:.1f}%", top5=f"{100*fm[g]['top5']:.1f}%", in_hypotheses=f"{100*fm[g]['in_hypotheses']:.1f}%") for g in ("NH4_WL", "NEG_ONLY", "OTHER", "HAS_H")])

# R step
rb = detail["R_final_rank_bins"]
r_tab = pd.DataFrame([dict(group=g, R=int(counts.loc[g, "R"]), final_rank_1=rb.get(g, {}).get("1", 0), rank_2_5=rb.get(g, {}).get("2-5", 0), rank_6_25=rb.get(g, {}).get("6-25", 0), beyond_25=rb.get(g, {}).get(">25", 0)) for g in ("NH4_WL", "NEG_ONLY", "OTHER", "HAS_H")])

# FPNet remap (PUBCHEM stratum, truth in the candidate set, mass-matched view)
pub = remap_rows[(remap_rows.stratum == "PUBCHEM") & remap_rows.truth_in_cand]
tx = rows[["molecule_id", "mass"]]
pub = pub.merge(tx, on="molecule_id")
rm_rows = []
for g in ("HAS_H", "NEG_ONLY", "NH4_WL", "OTHER"):
    s = pub[pub.group == g]
    rm_rows.append(dict(group=g, n=len(s), AUROC_native=s.auroc_native.median(), AUROC_relabel=s.auroc_relabel.median(), AUROC_shift=s.auroc_shift.median(), median_rank_native=int(s.rank_fp_native.median()),
                        median_rank_relabel=int(s.rank_fp_relabel.median()), median_rank_shift=int(s.rank_fp_shift.median()), top500_native=f"{100*(s.rank_fp_native<=500).mean():.1f}%",
                        top500_relabel=f"{100*(s.rank_fp_relabel<=500).mean():.1f}%", top500_shift=f"{100*(s.rank_fp_shift<=500).mean():.1f}%", median_candidates=int(s.n_cand.median())))
rm = pd.DataFrame(rm_rows)
rng = np.random.default_rng(25)
paired = []
for g in ("HAS_H", "NEG_ONLY", "NH4_WL", "OTHER"):
    s = remap_rows[(remap_rows.group == g) & remap_rows.truth_in_cand]
    for arm in ("relabel", "shift"):
        d = np.log10(s[f"rank_fp_{arm}"] / s.rank_fp_native).to_numpy()
        bs = [rng.choice(d, len(d)).mean() for _ in range(4000)]
        paired.append(dict(group=g, arm=arm, n=len(d), mean_log10_rank_ratio=float(d.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5))))
paired = pd.DataFrame(paired)
nh = pub[(pub.group == "NH4_WL")].assign(nh4=lambda d: d.adducts.str.contains("NH4"))
nh_split = nh.groupby("nh4").agg(n=("molecule_id", "count"), auroc=("auroc_native", "median"), median_rank=("rank_fp_native", "median"), top500=("rank_fp_native", lambda s: (s <= 500).mean())).reset_index()
nh_split["nh4"] = nh_split.nh4.map({True: "[M+NH4]+ present", False: "water-loss only"})
nh_split["top500"] = nh_split.top500.map(lambda v: f"{100*v:.1f}%")

text = f"""# EXP025 Part B — where is the truth lost for molecules without an [M+H]+ spectrum?

Committed before any Part C fix was designed. Diagnosis on EXP024's **B0** BENCH v1 stage dump (1,135 molecules; B0 = `exp024-b0` v1, public .463). BENCH labels are used for
diagnosis only (the B0 pipeline saw the unlabeled test file). Scripts: `scripts/noh_taxonomy.py`, `scripts/noh_fpnet_remap.py`, `scripts/render_taxonomy_md.py`; outputs under
`CASMI_Experiment_025/taxonomy/` and `remap/`. The taxonomy reads all of BENCH (both halves) because it is a diagnosis; every tuning decision in Part C is made on half T only and half C is read once per
candidate (ledger).

## Definitions (mutually exclusive, ordered: a molecule is counted at the first step it fails)

| Step | Test |
|---|---|
| **W** neutral mass | the pipeline's neutral mass of the molecule (median over its spectra: what the PubChem window and the formula hypotheses use) is within 10 ppm of the truth's monoisotopic mass; per-adduct arithmetic tabulated against an independent table |
| **S** source | the truth is in at least one source we use: BENCH strata LIB / POOL (train, pool, COCONUT) / PUBCHEM (the PubChem tier); ABSENT truths are re-checked against ChEBI/LIPID MAPS (98,433 structures) and PubChemLite CC0 (385,760) by mass window and official key |
| **F** formula | the truth's formula is among the EXP020 formula hypotheses (k ≤ 3, `form_sel`: cumulative posterior .95, at most 3) |
| **E** engines | the truth is in the candidate set the forward models score (the E006 window and overflow = ICEBERG / GLACIER inputs); otherwise it is lost between the sources and that set (which engine lists hold it, and how far down the native FPNet + prior would put it) |
| **R** scored list | in the scored candidate set; final B0 rank recorded (1, 2-5, 6-25, beyond 25) |

Groups (EXP024 `part_c.add_groups`): NH4_WL = no [M+H]+, positive mode, with [M+NH4]+ / water loss (416); NEG_ONLY = negative mode only (113); OTHER = the rest without [M+H]+ (51); HAS_H = 555, the control.

## Taxonomy (counts and share of the group; all 1,135 molecules)

{md(combined)}

Half T / half C split of the 580 no-[M+H]+ molecules (diagnostic only):

{md(half)}

**Reading.** The loss is overwhelmingly **E**: 454 of 580 molecules without [M+H]+ (78%) have the truth in a source and in the formula hypotheses but outside the candidate set the forward models score
(NH4_WL 85%, OTHER 92%, NEG_ONLY 49%). **S** is 8% (45 molecules: 39 of them NH4_WL ABSENT truths, found in neither catalogue B0 adds), **F** 2%, **W** 0. The control group differs in kind: HAS_H
reaches the scored list for 78% (432 of 555).

## W — neutral-mass arithmetic: not a failure

Every no-[M+H]+ molecule's median neutral mass is within 10 ppm of its truth (0 of 580 are W). The pipeline's adduct constants equal an independent table to ≤ .001 ppm for all ten adducts in BENCH
(max |difference| per adduct in the table), and no spectrum that misses by more than 10 ppm has another adduct of the table that would explain it (0 label-error candidates). The only W rows are three **HAS_H**
molecules (m_cb21ea, m_7cf472, m_b59184) whose spectra sit 2,500-4,100 ppm from the labelled truth (a BENCH data issue, not arithmetic; HAS_H is outside the fix).

{md(wadd[['adduct','n_spectra','n_molecules','pipe_within10','pipe_median_ppm','pipe_p95_abs_ppm','indep_within10','pipe_minus_indep_max_abs_ppm','n_miss','miss_explained_by_other_adduct']])}

(`pipe_within10` is the share of spectra whose pipeline neutral mass is within 10 ppm of the truth; the 9 misses are six [M+H]+ and three [M-H]- spectra of the three HAS_H molecules above.)

## S — the truth is absent from every source

45 of 580 (7.8%): NH4_WL 39 (9.4%), NEG_ONLY 4, OTHER 2. All are BENCH-ABSENT (not in the pool, COCONUT or the PubChem tier) and none is in ChEBI/LIPID MAPS or PubChemLite (0 of 59 ABSENT truths in either catalogue).
Nothing to fix by retrieval; this is the class-3 problem closed by EXP023 (generators reach 1-2 hidden molecules).

## F — formula hypotheses

{md(f_tab)}

The truth's formula is among the first five hypotheses for 99-100% of molecules and among the selected k ≤ 3 for 96-98%: F loses 14 of 580 (2.4%; NH4_WL 8, NEG_ONLY 4, OTHER 2). Widening k to 5 would recover at most
the molecules with the truth at rank 4-5 (a handful) and would multiply the candidate count; below the 25% threshold of the pre-fixed mapping.

## E — engines: how far is the truth from the scored list?

{md(e_tab)}

("in any engine list" = engine 1 top 25, engine 2 top 40, PubChem channel top 25. "FP + prior" = the PubChem channel's score shape z(f.z) + .15 · log-count prior with native-adduct FPNet logits, ranked over all
candidates of the k ≤ 3 hypothesised formulas, the set the NOH list would preselect from.)

NH4_WL: **one** of 352 E truths is in any engine list; the truth sits at median rank 2,810 of a 10.7k-candidate hypothesis set and only 15% reach the top 500 (the N_max the NOH list would use), 1.4% the
top 25. OTHER is the same shape (21% top 500, none in the top 25). **NEG_ONLY is different**: the negative-mode core adduct is informative (median rank 117, 62% in the top 500, 29% in the top 25) but only 11 of
55 E truths are in any engine list, none from the PubChem channel.

Stand-alone ceiling of an FP + prior ordered list for the E molecules (truth entering at its own rank, capped at 25, ignoring fusion dilution and the other lists):

{md(ceil)}

NH4_WL could gain at most **+.002 MRR** over its 416 molecules (B0 earns .009 there); OTHER nothing; NEG_ONLY up to **+.068** over its 113. HAS_H (outside the fix) shows what a working fingerprint looks like
(+.080 on its 102 E molecules).

## R — the scored list

{md(r_tab)}

B0 MRR by group (BENCH): NH4_WL .0094, NEG_ONLY .340, OTHER .000, HAS_H .566.

## Why: FPNet on native vs relabelled spectra

Engine 1's FPNet (A + B, the PubChem channel's logits) on the native spectra against the same spectra relabelled as [M+H]+ / [M-H]- (**relabel**: label only; **shift**: label and precursor m/z moved by the
adduct mass difference, neutral mass kept, EXP020's remap). PUBCHEM-stratum molecules whose truth is in the EXP020 formula-restricted candidate set; AUROC = how well the fingerprint-bit logit vector orders the truth's
own fingerprint bits; rank = the truth's rank over all candidates of its hypothesised formulas by f.z.

{md(rm)}

Paired change of the truth's rank from native to relabelled (all molecules with the truth in the candidate set; mean log10 rank ratio, 95% bootstrap CI; > 0 = worse):

{md(paired)}

NH4_WL by adduct (PUBCHEM, native): 

{md(nh_split)}

**Reading.** FPNet is **not adduct-blind**: on NH4 / water-loss spectra its logits still carry the truth's fingerprint (AUROC .859 against .913 on [M+H]+ spectra of the same stratum and mass range), and relabelling the
spectrum as [M+H]+ does not help (the truth's rank gets worse: log10 ratio +.087 [+.035, +.138] for NH4_WL, +.054 for NEG_ONLY, n.s.; the logit vectors correlate only .81 with the native ones). The input is not
"wrong" in a way relabelling repairs; the model is a little less accurate on protonation-free adducts and isomer ranking is unforgiving (median rank 1 → 2,845 for an AUROC drop of .05). Replicates EXP020's half-T finding
(`manifests/adduct_remap_negative.json`) on all of BENCH and all three non-[M+H]+ groups.

## What this means for Part C (mapping fixed in PLAN.md)

| Failure | Share of the 580 | Mapping | Consequence |
|---|---:|---|---|
| W | 0% | bug fix everywhere | nothing to fix (no arithmetic error, no label error) |
| S | 7.8% | report | 45 molecules, reported; class 3 (EXP023) |
| F | 2.4% | widen k, then E | below 25%; not pursued as a separate step |
| **E** | **78.3%** | **NOH list as a third RRF engine, no-[M+H]+ molecules only** | go, with the ceilings above |

The fix the taxonomy calls for is the NOH list. It cannot be large: NH4_WL, the biggest group (72% of the no-[M+H]+ molecules), has a ceiling of about +.002 MRR because FPNet's fingerprint ranking is weak there for
reasons relabelling does not repair; the room is in NEG_ONLY (negative-mode core adducts) and a small tail of NH4_WL. EXP021 measured that R's hidden credit on molecules without a core adduct is about .004, so
the downside of a NOH-only change is bounded by about one public molecule whatever happens, and so is its upside.
"""
OUT.write_text(text)
print("written", OUT, len(text))
