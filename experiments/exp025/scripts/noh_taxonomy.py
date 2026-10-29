"""EXP025 Part B: where is the truth lost for molecules without an [M+H]+ spectrum? W / S / F / E / R taxonomy on EXP024's B0 BENCH stage dump.

Labels (BENCH v1 labels.parquet) are used for diagnosis only; the B0 pipeline saw the unlabeled test.parquet. Groups (EXP024 part_c.add_groups):
NH4_WL 416, NEG_ONLY 113, OTHER 51, and HAS_H 555 as the control. Steps, mutually exclusive and ordered (a molecule is counted at the first step it fails):

  W  neutral mass: the pipeline's neutral mass of the molecule (median over its spectra, what the PubChem window and the formula hypotheses use) is more than
     10 ppm from the truth's monoisotopic mass. Per-adduct arithmetic is tabulated (pipeline constants vs an independent table; the adduct that would explain a miss).
  S  source: the truth is in none of the sources we use (BENCH strata LIB / POOL / PUBCHEM; ABSENT molecules are re-checked against ChEBI/LIPID MAPS and
     PubChemLite by mass window + official key).
  F  formula: the truth's formula is not among the EXP020 hypotheses (k <= 3, `form_sel`); k = 5 recall from the cross-validated hypothesis scores is reported alongside.
  E  engines: the truth is not in the candidate set the forward models score (ICEBERG / GLACIER candidates = the E006 window and overflow). Which engine lists hold it
     (engine 1 top 25, engine 2 top 40, PubChem channel top 25) and how far down its formula group the native FPNet + prior would put it.
  R  the truth is in the scored list; its final B0 rank is recorded (1, 2-5, 6-25, beyond 25).

    noh_taxonomy.py OUT_DIR
"""

from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import part_c as PC  # noqa: E402  (also puts the EXP018 / EXP019 evaluators on the path)

EB, EV = PC.EB, PC.EV
D24 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024")
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
V3 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/casmi26-v3-models")
DUMP = D24 / "runs/bx_bench/exp024_stage_dump.pkl"
B0_SUB = D24 / "runs/bx_bench_replay/submission_B0.csv"
PPM = 10.0

# independent adduct table: neutral M = (mz * z - delta) / n, delta in Da (proton 1.007276467, electron 0.000548580, IUPAC 2013 monoisotopic masses)
H, C12, N14, O16 = 1.00782503223, 12.0, 14.00307400443, 15.99491461957
NA, K, CL35, E = 22.9897692820, 38.9637064864, 34.968852682, 0.00054857990946
PROTON = H - E
H2O = 2 * H + O16
INDEP = {  # adduct: (n, z, delta)
    "[M+H]+": (1, 1, PROTON), "[M+NH4]+": (1, 1, N14 + 4 * H - E), "[M+Na]+": (1, 1, NA - E), "[M+K]+": (1, 1, K - E),
    "[M-H2O+H]+": (1, 1, PROTON - H2O), "[M-2H2O+H]+": (1, 1, PROTON - 2 * H2O),
    "[M-H]-": (1, 1, -PROTON), "[M-H2O-H]-": (1, 1, -PROTON - H2O), "[M+Cl]-": (1, 1, CL35 + E),
    "[M+CH2O2-H]-": (1, 1, (2 * H + C12 + 2 * O16) - PROTON),
}


def ppm(a, b):
    return (np.asarray(a, float) - np.asarray(b, float)) / np.asarray(b, float) * 1e6


def indep_mass(mz, adduct):
    out = np.full(len(mz), np.nan)
    for a, (n, z, d) in INDEP.items():
        m = np.asarray(adduct) == a
        out[m] = (np.asarray(mz)[m] * z - d) / n
    return out


def w_step(labels: pd.DataFrame, bench: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    sys.path.insert(0, str(V3 / "code"))
    from casmi import chem  # the pipeline's own adduct arithmetic

    te = pd.read_parquet(bench / "test.parquet", columns=["molecule_id", "spectrum_id", "adduct", "precursor_mz", "ionization_mode"])
    te = te.merge(labels[["molecule_id", "mass", "group"]], on="molecule_id")
    te["nm_pipe"] = chem.neutral_mass(te.precursor_mz.to_numpy(), te.adduct.to_numpy())
    te["nm_indep"] = indep_mass(te.precursor_mz.to_numpy(), te.adduct.to_numpy())
    te["ppm_pipe"] = ppm(te.nm_pipe, te.mass)
    te["ppm_indep"] = ppm(te.nm_indep, te.mass)
    # which table adduct would explain a spectrum that misses by > PPM (label error candidates)
    alt = []
    for r in te.itertuples(index=False):
        if abs(r.ppm_indep) <= PPM or not np.isfinite(r.ppm_indep):
            alt.append("")
            continue
        hit = [a for a, (n, z, d) in INDEP.items() if abs(ppm((r.precursor_mz * z - d) / n, r.mass)) <= PPM]
        alt.append("|".join(hit))
    te["explained_by"] = alt
    rows = []
    for adduct, sub in te.groupby("adduct"):
        ok = sub.ppm_pipe.abs() <= PPM
        rows.append(dict(adduct=adduct, n_spectra=len(sub), n_molecules=sub.molecule_id.nunique(), pipe_within10=float(ok.mean()),
                         pipe_median_ppm=float(sub.ppm_pipe.median()), pipe_p95_abs_ppm=float(sub.ppm_pipe.abs().quantile(.95)),
                         indep_within10=float((sub.ppm_indep.abs() <= PPM).mean()), indep_median_ppm=float(sub.ppm_indep.median()),
                         pipe_minus_indep_max_abs_ppm=float((sub.ppm_pipe - sub.ppm_indep).abs().max()), n_miss=int((~ok).sum()),
                         miss_explained_by_other_adduct=int(((~ok) & (sub.explained_by != "")).sum())))
    per_adduct = pd.DataFrame(rows).sort_values("n_spectra", ascending=False)
    med = te.groupby("molecule_id").agg(nm_med=("nm_pipe", "median"), n_spec=("spectrum_id", "count"), n_ok=("ppm_pipe", lambda s: int((s.abs() <= PPM).sum())))
    med = med.merge(labels[["molecule_id", "mass"]], left_index=True, right_on="molecule_id").set_index("molecule_id")
    med["ppm_med"] = ppm(med.nm_med, med.mass)
    return per_adduct, med[["nm_med", "ppm_med", "n_spec", "n_ok"]], te


def extra_sources(labels: pd.DataFrame):
    """ABSENT-stratum truths re-checked against the two catalogues B0 adds (ChEBI / LIPID MAPS 98k, PubChemLite CC0 386k): mass window (10 ppm), then the official key."""
    ab = labels[labels.stratum == "ABSENT"]
    found: dict[str, bool] = {m: False for m in ab.molecule_id}
    masses, keys = dict(zip(ab.molecule_id, ab.mass)), dict(zip(ab.molecule_id, ab.truth_key))
    kc = EB.key_cache()
    cats = {}
    bio = pd.read_parquet(D24 / "assets/exp024-chebi-lmsd-v1/bio_structures.parquet", columns=["smiles", "monoisotopic_mass"])
    cats["chebi_lmsd"] = (bio.monoisotopic_mass.to_numpy(float), bio.smiles.astype(str).to_numpy())
    plite = pickle.load(open(D24 / "assets/exp024-pubchemlite-cc0-v1/pubchemlite_meta.pkl", "rb"))
    cats["pubchemlite"] = (np.load(D24 / "assets/exp024-pubchemlite-cc0-v1/pubchemlite_mass.npy").astype(float), np.asarray(plite["smiles"]).astype(str))
    info = {name: int(len(m)) for name, (m, _) in cats.items()}
    per_cat = {name: 0 for name in cats}
    for name, (mass, smi) in cats.items():
        for mid, m in masses.items():
            w = np.abs(mass - m) <= m * PPM * 1e-6
            cand = smi[w].tolist()
            if cand:
                kc.fill(cand)
                if any(kc[x] == keys[mid] for x in cand):
                    found[mid] = True
                    per_cat[name] += 1
    info["absent_truths_found_per_catalogue"] = per_cat
    return found, info


def formula_step(labels: pd.DataFrame) -> pd.DataFrame:
    h = pd.read_parquet(D20 / "cand/hyp_scored.parquet", columns=["molecule_id", "formula", "is_truth", "fscore_cv", "fscore", "n_cand"])
    # fscore_cv is the 5-fold cross-validated score on half T and NaN on half C; for C the T-fitted `fscore` is the out-of-sample score (EXP020 A2)
    h["fscore_cv"] = h.fscore_cv.where(h.fscore_cv.notna(), h.fscore)
    fs = pd.read_parquet(D20 / "cand/form_sel.parquet")
    rows = []
    sel = fs.groupby("molecule_id")
    for mid, g in h.groupby("molecule_id"):
        g = g.sort_values("fscore_cv", ascending=False).reset_index(drop=True)
        truth_pos = np.flatnonzero(g.is_truth.to_numpy(bool))
        p = np.exp(g.fscore_cv - g.fscore_cv.max()).to_numpy()
        p = p / p.sum()
        rank = int(truth_pos[0]) + 1 if len(truth_pos) else 0
        s = sel.get_group(mid) if mid in sel.groups else None
        k_sel = int(s.k.iloc[0]) if s is not None else 0
        sel_f = set(s.formula) if s is not None else set()
        tf = g.formula.iloc[truth_pos[0]] if len(truth_pos) else None
        rows.append(dict(molecule_id=mid, n_hyp=len(g), truth_formula_rank=rank, truth_posterior=float(p[truth_pos[0]]) if len(truth_pos) else 0.0,
                         k_selected=k_sel, truth_in_selected=bool(tf in sel_f) if tf else False, in_top5=bool(0 < rank <= 5),
                         truth_n_cand=int(g.n_cand.iloc[truth_pos[0]]) if len(truth_pos) else 0, truth_in_hypotheses=bool(len(truth_pos))))
    return pd.DataFrame(rows)


def engine_step(labels: pd.DataFrame, dump: dict, kc) -> pd.DataFrame:
    base, eng, pcl = dump["BASE"], dump["ENG"], dump["PC"]
    pre, tail, ice, gl = dump["PREFUSION_LISTS"], dump["BASE_TAIL_CANDIDATES"], dump["ICE_SCORES"], dump["GL_SCORES"]
    final = {r.molecule_id: [s for s in r.smiles.split(";") if s] for r in pd.read_csv(B0_SUB, dtype=str, keep_default_na=False).itertuples(index=False)}
    need = set()
    for mid in labels.molecule_id:
        need.update(base[mid][0][:25]); need.update(eng[mid]["smiles"][:40]); need.update(pcl[mid]["pc"][:25]); need.update(pre.get(mid, [])[:25])
        need.update(tail.get(mid, [])); need.update((ice.get(mid) or {}).keys()); need.update((gl.get(mid) or {}).keys()); need.update(final[mid][:25])
    kc.fill(sorted(need))

    def rank(lst, truth):
        ks = [kc[s] for s in lst]
        return ks.index(truth) + 1 if truth in ks else 0

    rows = []
    for r in labels.itertuples(index=False):
        mid, t = r.molecule_id, r.truth_key
        scored_keys = {kc[s] for s in (ice.get(mid) or {})} | {kc[s] for s in (gl.get(mid) or {})}
        rows.append(dict(molecule_id=mid, rank_e1=rank(base[mid][0][:25], t), rank_e2=rank(eng[mid]["smiles"][:40], t), rank_pc=rank(pcl[mid]["pc"][:25], t),
                         rank_prefusion=rank(pre.get(mid, [])[:25], t), rank_tail=rank(tail.get(mid, []), t), n_scored=len(scored_keys),
                         in_scored=bool(t in scored_keys), rank_final=rank(final[mid][:25], t), n_final=len(final[mid])))
    return pd.DataFrame(rows)


def group_rank_step(labels: pd.DataFrame) -> pd.DataFrame:
    """Truth rank inside its own formula group of the EXP020 candidate set under native FPNet (fz), the popularity prior and their z-sum (the PubChem channel's score shape)."""
    rows = []
    for r in labels.itertuples(index=False):
        f = D20 / f"cand/mol/{r.molecule_id}.parquet"
        if not f.exists():
            rows.append(dict(molecule_id=r.molecule_id))
            continue
        d = pd.read_parquet(f, columns=["key", "fid", "fz", "pop"])
        hit = np.flatnonzero((d.key == r.truth_key).to_numpy())
        if not len(hit):
            rows.append(dict(molecule_id=r.molecule_id, truth_in_cand=False, n_cand_all=len(d)))
            continue
        i = hit[0]
        g = d[d.fid == d.fid.iloc[i]]

        def z(x):
            x = np.where(np.isfinite(x), x, np.nan)
            return np.nan_to_num((x - np.nanmean(x)) / (np.nanstd(x) + 1e-9), nan=-10.0)

        fz, pop = g.fz.to_numpy(float), g["pop"].to_numpy(float)
        j = int(np.flatnonzero((g.key == r.truth_key).to_numpy())[0])
        comb = z(fz) + 0.15 * np.nan_to_num(pop, nan=0.0)  # the PubChem channel's score shape: z(f.z) + 0.15 * log-count prior
        # the NOH list preselects across every hypothesised formula (k <= 3), not inside the truth's formula group
        fz_all, pop_all = d.fz.to_numpy(float), d["pop"].to_numpy(float)
        comb_all = z(fz_all) + 0.15 * np.nan_to_num(pop_all, nan=0.0)
        rows.append(dict(molecule_id=r.molecule_id, truth_in_cand=True, n_cand_all=len(d), n_group=len(g), rank_fz=int((fz > fz[j]).sum()) + 1,
                         rank_pop=int((pop > pop[j]).sum()) + 1, rank_comb=int((comb > comb[j]).sum()) + 1,
                         rank_fz_all=int((fz_all > fz_all[i]).sum()) + 1, rank_comb_all=int((comb_all > comb_all[i]).sum()) + 1,
                         rank_pop_all=int((pop_all > pop_all[i]).sum()) + 1))
    return pd.DataFrame(rows)


def classify(row) -> str:
    if abs(row.ppm_med) > PPM or not np.isfinite(row.ppm_med):
        return "W"
    if row.stratum == "ABSENT" and not row.extra_source:
        return "S"
    if not row.truth_in_selected:
        return "F"
    if not row.in_scored:
        return "E"
    return "R"


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    labels = PC.add_groups(EB.load_labels())
    kc = EB.key_cache()
    dump = pickle.load(open(DUMP, "rb"))
    per_adduct, med, spectra = w_step(labels, EB.BENCH)
    per_adduct.to_csv(out / "w_per_adduct.csv", index=False)
    spectra[spectra.explained_by != ""][["molecule_id", "spectrum_id", "adduct", "precursor_mz", "mass", "ppm_pipe", "explained_by"]].to_csv(out / "w_label_miss_spectra.csv", index=False)
    found, info = extra_sources(labels)
    f = formula_step(labels)
    e = engine_step(labels, dump, kc)
    g = group_rank_step(labels)
    df = labels[["molecule_id", "group", "stratum", "half", "mirror_seen", "polarity_stratum", "adducts", "truth_key", "formula", "mass"]].merge(med, left_on="molecule_id", right_index=True)
    df = df.merge(f, on="molecule_id", how="left").merge(e, on="molecule_id").merge(g, on="molecule_id", how="left")
    df["extra_source"] = df.molecule_id.map(found).fillna(False)
    df["cls"] = df.apply(classify, axis=1)
    df["final_bin"] = pd.cut(df.rank_final.where(df.rank_final > 0, 99), [0, 1, 5, 25, 100], labels=["1", "2-5", "6-25", ">25"])
    df.to_csv(out / "taxonomy_rows.csv", index=False)
    tab = (df.groupby(["group", "cls"]).size().unstack(fill_value=0).reindex(columns=["W", "S", "F", "E", "R"], fill_value=0))
    tab["n"] = tab.sum(axis=1)
    order = ["NH4_WL", "NEG_ONLY", "OTHER", "HAS_H"]
    tab = tab.reindex(order)
    tab.loc["NO_H (3 groups)"] = tab.loc[order[:3]].sum()
    shares = tab[["W", "S", "F", "E", "R"]].div(tab.n, axis=0)
    tab.to_csv(out / "taxonomy_counts.csv")
    shares.to_csv(out / "taxonomy_shares.csv")
    # detail tables
    detail = {"w_label_miss_total": int((spectra.explained_by != "").sum()), "extra_sources_files": info, "absent_found_in_extra_catalogue": int(sum(found.values())),
              "n_absent": int((labels.stratum == "ABSENT").sum())}
    e_rows = df[df.cls == "E"]
    detail["E_by_group"] = {}
    for gname, sub in e_rows.groupby("group"):
        detail["E_by_group"][gname] = dict(
            n=int(len(sub)), in_any_engine_list=int(((sub.rank_e1 > 0) | (sub.rank_e2 > 0) | (sub.rank_pc > 0)).sum()), in_e1=int((sub.rank_e1 > 0).sum()),
            in_e2=int((sub.rank_e2 > 0).sum()), in_pc=int((sub.rank_pc > 0).sum()), in_prefusion=int((sub.rank_prefusion > 0).sum()),
            truth_in_cand=int(sub.truth_in_cand.fillna(False).sum()),
            rank_fz_group_median=float(sub.rank_fz.median()), rank_fz_top500=float((sub.rank_fz <= 500).mean()), rank_fz_top25=float((sub.rank_fz <= 25).mean()),
            rank_comb_group_median=float(sub.rank_comb.median()), rank_comb_top500=float((sub.rank_comb <= 500).mean()), rank_comb_top40=float((sub.rank_comb <= 40).mean()),
            rank_pop_top500=float((sub.rank_pop <= 500).mean()), group_size_median=float(sub.n_group.median()),
            all_hyp_set_median=float(sub.n_cand_all.median()), rank_fz_all_top500=float((sub.rank_fz_all <= 500).mean()), rank_comb_all_top500=float((sub.rank_comb_all <= 500).mean()),
            rank_comb_all_top25=float((sub.rank_comb_all <= 25).mean()), rank_comb_all_median=float(sub.rank_comb_all.median()), rank_pop_all_top500=float((sub.rank_pop_all <= 500).mean()))
    detail["R_final_rank_bins"] = {gname: sub.final_bin.value_counts().to_dict() for gname, sub in df[df.cls == "R"].groupby("group")}
    detail["mrr_by_group_class"] = {f"{gname}|{c}": float(np.where(s.rank_final > 0, 1.0 / s.rank_final.clip(lower=1), 0.0).mean()) for (gname, c), s in df.groupby(["group", "cls"])}
    detail["mrr_by_group"] = {gname: float(np.where(s.rank_final > 0, 1.0 / s.rank_final.clip(lower=1), 0.0).mean()) for gname, s in df.groupby("group")}
    detail["formula_recall_by_group"] = {gname: dict(k_selected=float(s.truth_in_selected.mean()), top1=float((s.truth_formula_rank == 1).mean()), top3=float(s.truth_formula_rank.between(1, 3).mean()),
                                                     top5=float(s.truth_formula_rank.between(1, 5).mean()), in_hypotheses=float(s.truth_in_hypotheses.mean())) for gname, s in df.groupby("group")}
    detail["formula_recall_by_group_half"] = {f"{gname}|{h}": dict(n=int(len(s)), k_selected=float(s.truth_in_selected.mean()), top5=float(s.truth_formula_rank.between(1, 5).mean())) for (gname, h), s in df.groupby(["group", "half"])}
    detail["class_by_group_half"] = {f"{gname}|{h}": s.cls.value_counts().to_dict() for (gname, h), s in df.groupby(["group", "half"])}
    detail["stratum_by_group"] = {gname: s.stratum.value_counts().to_dict() for gname, s in df.groupby("group")}
    (out / "taxonomy_detail.json").write_text(json.dumps(detail, indent=1, default=str) + "\n")
    print(tab.to_string()); print(shares.round(3).to_string()); print(json.dumps(detail, indent=1, default=str)[:6000])
    print(per_adduct.round(3).to_string())


if __name__ == "__main__":
    main()
