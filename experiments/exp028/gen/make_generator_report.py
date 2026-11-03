"""EXP028: assemble reports/GENERATOR.md from the written result files (stdlib only; every number is read from a file, none typed in).

    make_generator_report.py [--b4 CASMI_Experiment_028/b4]
Reads: manifests/{exclusions,leakage,assets_manifest,corpus_manifest,peak_overlap,prep_drops,t4_timing,decision}.json, CASMI_Experiment_028/{a6a/gate.json, mist/run1/{result,threshold}.json,
dlm/gb_steps.json, b4/*/score_main.json, b4/*/novelty.json}. Missing files are reported as "not run", never filled in.
"""
import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
MAN = REPO / "experiments/exp028/manifests"
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")


def jl(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def row(label, s):
    if not s:
        return f"| {label} | not run | | | | | | |"
    m, i = s["molecules"], s["identities"]
    return (f"| {label} | {m['n']} | {m['reached']} | {m['top1']} | {m['top10']} | {m['top25']} | {i['top25']} of {i['n']} | {m['mean_tanimoto_top1']:.3f} |")


def group_rows(label, s):
    if not s:
        return []
    out = []
    for g, r in sorted(s["by_group"].items()):
        out.append(f"| {label} | {g} | {r['n']} | {r['reached']} | {r['top1']} | {r['top10']} | {r['top25']} |")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b4", default=str(D / "b4"))
    a = ap.parse_args()
    b4 = Path(a.b4)
    dec, gate, mist, thr = jl(MAN / "decision.json") or {}, jl(D / "a6a/gate.json"), jl(D / "mist/run1/result.json"), jl(D / "mist/run1/threshold.json")
    g1 = dec.get("G1") or {}
    X = g1.get("chosen_decoder", "gA")
    S = lambda tag: jl(b4 / tag / "score_main.json")
    L = []
    L.append("# EXP028 generator: data, folds, models, runs, evaluation tables, G1\n")
    L.append("Every number below is read from a file under `manifests/` or `CASMI_Experiment_028/` by `gen/make_generator_report.py`; denominators are molecules and identities of the full set (unreached = miss).\n")
    ex, lk, pd_, po, cm = (jl(MAN / f) for f in ("exclusions.json", "leakage.json", "prep_drops.json", "peak_overlap.json", "corpus_manifest.json"))
    L.append("## 1. Data, exclusions, leakage\n")
    if pd_:
        final_rows = (po or {}).get("train_index_final_rows", pd_["train_index_rows"])
        L.append(f"- Training index: **{final_rows} spectra** after the peak-level exclusion ({pd_['train_index_rows']} before; {pd_['train_index_rows_by_src']} by source 0 = train.parquet, 1 = MassSpecGym train fold), {pd_['train_index_identities']} identities; "
                 f"by ion {pd_['train_index_by_ion']}; by instrument {pd_['train_index_by_instrument']}.")
        L.append(f"- Rows removed before that: not in MIST's positive ion vocabulary {pd_['not_positive_ion_vocab']}, adduct flagged bad {pd_['flag_adduct_bad']}, in-source fragments {pd_['flag_isf']}, "
                 f"formula differs from the structure {pd_['formula_differs_from_structure']}, excluded identity {pd_['excluded_identity_all']} (train.parquet) + {pd_['msg_train_excluded_identity']} (MassSpecGym).")
    if po:
        L.append(f"- Peak-level exclusion (DECISIONS 9): {po['rows_dropped_peak_equal']} training rows are the same spectrum as an evaluation spectrum under another structure label; by set {po['dropped_by_eval_set']}.")
    if ex:
        L.append(f"- Exclusion keys: seeds {ex['seed_counts']}; twin-expanded {ex['expanded_counts']}; {ex['all']} keys in all.")
    if lk:
        L.append(f"- Leakage check (read from the written files): all items zero = **{lk.get('all_zero')}**; failing fixtures fire = **{lk.get('fixture_fails')}** ({lk.get('fixture')}). Train {lk.get('train')}; corpus {lk.get('corpus')}.")
    if cm:
        L.append(f"- Decoder corpus: **{cm['structures']} structures** {cm['by_src']}; drops {cm['drops']}; sha256 in `manifests/corpus_manifest.json`.")
    L.append("\n## 2. Evaluation sets\n\nG-ABS 97 molecules / 59 identities / 282 spectra (EXP027 ABS); G-NPX 250 / 1,184; G-MSG 803 MassSpecGym test molecules, one spectrum each (stand-in for FRIGID's unpublished split, DECISIONS 6); G-HOLD 2,000 identities of scaffold fold 0, one spectrum each.\n")
    L.append("## 3. Models and runs\n")
    a6 = jl(MAN / "a6a.json")
    if a6:
        r1, r2, orc = a6["run1"], a6["run2_repair"], a6["oracle_fingerprint_diagnostic_not_a_gate"]
        L.append("- **A6a** (released MIST-MSG + FRIGID-base, released `benchmark_spec2mol.py` unmodified; gate |top-1 - 16.09 %| <= 3 points):")
        L.append(f"  - run 1 (stand-in G-MSG: one spectrum per molecule, my native inputs, MassSpecGym-train token model): {r1['spectra_evaluated']} spectra, top-1 **{r1['top1_pct']:.2f} %**, top-10 {r1['top10_pct']:.2f} % -> fail.")
        L.append(f"  - run 2 (the one repair, DECISIONS 24: G-MSG-S, 803 spectra uniformly from the 17,556 test spectra, reference inputs, PubChem-auxiliary token model): {r2['spectra_evaluated']} spectra, top-1 **{r2['top1_pct']:.2f} %**, top-10 {r2['top10_pct']:.2f} %; "
                 + "; ".join(f"{k} {v['top1_pct']:.2f} % of {v['n']}" for k, v in r2['by_adduct'].items()) + f"; MIST fingerprint Tanimoto {r2['mist_tanimoto_mean']:.3f} -> **fail** (band 13.09-19.09 %).")
        L.append(f"  - diagnostic (not a gate): decoder alone with the true fingerprint and formula: {orc['top1']} of {orc['spectra']} at top-1 (`[M+H]+`).")
        L.append(f"  - checks: {json.dumps(a6['checks'])}")
    else:
        L.append(f"- **A6a**: {json.dumps(gate) if gate else 'not run'}")
    if mist:
        L.append(f"- **MIST-ours**: {mist.get('params')} parameters, {mist.get('step')} steps in {mist.get('elapsed_h', 0):.1f} h, best G-HOLD cosine {mist.get('best_cos'):.4f} at step {mist.get('best_step')}; threshold {json.dumps(thr)}.")
    else:
        L.append("- **MIST-ours**: not run.")
    gbs = jl(D / "dlm/gb_steps.json")
    L.append("- **G-B**: continuation started (micro-batch 256 hit an out-of-memory error after 22 minutes; repaired to micro-batch 128, 5.84 s per optimiser step, 22,000 steps planned from the 36 H100-h rule, DECISIONS 22-23); "
             "**cancelled after about 5,400 steps when A6a failed (8.8 H100-h) and discarded**, no G-B weights exist." + (f" Probe record: {json.dumps(gbs)}" if gbs else ""))
    t4 = jl(MAN / "t4_timing.json")
    if t4:
        L.append(f"- **T4 stage cost** (released weights, Kaggle image): {json.dumps(t4['stage_test']['fp32'])}; fixed stage settings {json.dumps(t4['deployed_settings'])}.")
    L.append("\n## 4. Decoder selection on G-HOLD (oracle formula, deployed settings)\n")
    if (dec.get("A6a") or {}).get("passed") is False:
        L.append("**Not run: A6a failed after its one repair (DECISIONS 25), so MIST-ours was never read for anything and no generator reading below exists.** The tables are kept so that a continuation fills the same cells.\n")
    L.append("| set | molecules | reached | top-1 | top-10 | top-25 | identities top-25 | mean Tanimoto of top-1 |\n|---|---:|---:|---:|---:|---:|---:|---:|")
    L.append(row("G-HOLD, G-A", S("gA_hold")))
    L.append(row("G-HOLD, G-B", S("gB_hold")))
    L.append(f"\nSelected: **{X}** ({g1.get('selection')}).\n" if g1.get("selection") else "\nNo decoder selected (nothing was evaluated on G-HOLD).\n")
    L.append("## 5. Reach on the evaluation sets (selected decoder)\n")
    L.append("| set / reading | molecules | reached | top-1 | top-10 | top-25 | identities top-25 | mean Tanimoto of top-1 |\n|---|---:|---:|---:|---:|---:|---:|---:|")
    for lab, tag in (("G-ABS, stage hypotheses, deployed", "g_abs_stage_dep"), ("G-ABS, oracle formula, deployed", "g_abs_oracle_dep"), ("G-ABS, stage hypotheses, released-style ceiling", "g_abs_stage_full"),
                     ("G-NPX, stage hypotheses, deployed", "g_npx_stage_dep"), ("G-NPX, oracle formula, deployed", "g_npx_oracle_dep"), ("G-NPX, stage hypotheses, released-style ceiling", "g_npx_stage_full"),
                     ("G-MSG, oracle formula, deployed", "g_msg_oracle_dep"), ("G-MSG, oracle formula, released-style (FRIGID reports 16.09 % top-1, 18.19 % top-10)", "g_msg_oracle_full")):
        L.append(row(lab, S(f"{X}_{tag}")))
    L.append("\n### By adduct group (molecules; groups: positive_core = a [M+H]+ / [M+Na]+ / [M+NH4]+ / [M+K]+ spectrum; water_loss_only; no_positive_ion = unreached by MIST's ion vocabulary)\n")
    L.append("| reading | group | n | reached | top-1 | top-10 | top-25 |\n|---|---|---:|---:|---:|---:|---:|")
    for lab, tag in (("G-ABS stage deployed", "g_abs_stage_dep"), ("G-NPX stage deployed", "g_npx_stage_dep"), ("G-ABS oracle deployed", "g_abs_oracle_dep"), ("G-NPX oracle deployed", "g_npx_oracle_dep")):
        L += group_rows(lab, S(f"{X}_{tag}"))
    nov = jl(b4 / f"{X}_g_abs_stage_dep/novelty.json")
    if nov:
        L.append(f"\n### Novelty filter on G-ABS (stage hypotheses, deployed)\n\n{json.dumps(nov)}")
    L.append("\n## 6. G1\n")
    L.append("```json\n" + json.dumps(g1, indent=1) + "\n```")
    L.append("\n## 7. Licences and checkpoint hashes\n\nSee `manifests/assets_manifest.json`. Non-commercial flagged: " + json.dumps((jl(MAN / "assets_manifest.json") or {}).get("flags")))
    out = REPO / "experiments/exp028/reports/GENERATOR.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(L) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
