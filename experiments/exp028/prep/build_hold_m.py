"""EXP028 DECISIONS 27(d): G-HOLD-M, the multi-spectrum validation set for spectrum fusion (`gen/evaluate.py --fusion pool|mean`).

    build_hold_m.py [--verify-only]     (CPU job, FRIGID venv: `sbatch scripts/cpu_job_frigid.slurm experiments/exp028/prep/build_hold_m.py`)

Same population and the same rules as G-HOLD (`build_prep.py`), but several spectra per identity:
  * scaffold fold 0 (`harness fold_scaffold == 0`) and outside `prep/exclusions.json` `eval_only` (evaluation identities ABS / NPX / CAT2 / NP_EXAMPLES, MassSpecGym test and val keys,
    FRIGID's test list, plus their twins), by official key or shipped key14; the same row filters as G-HOLD (MIST positive ion vocabulary, harmonised adduct not flagged bad, no
    in-source fragment flag, valid formula, spectrum formula == structure formula, key in the structure table). The funnel is asserted equal to G-HOLD's manifest (265,557 rows,
    46,681 identities) before anything else happens.
  * on top: the shipped adduct must be a MIST ion (`subform.ion_name`, the filter `evaluate.py` applies), and the PEAK-LEVEL exclusion of DECISIONS 9 is applied from the spectrum's
    side: `finalize_train_index.py` removes the training rows whose cleaned scale-free peak signature (`check_leakage.sig`) equals a G-HOLD spectrum; that index is already fixed
    (J1b reads it), so here a candidate spectrum whose signature equals ANY row of `train_index_final` is dropped instead (the encoder saw that spectrum under another label).
    Spectra of one identity with equal signatures count once (a second copy of a spectrum is not a second spectrum).
  * identities with >= 2 remaining spectra are eligible; seed 28 draws up to 500 of them uniformly (`default_rng(28).choice` over sorted official keys); per identity up to 4 spectra
    by `evaluate.py`'s rule (adduct priority `gen_lib.ADDUCT_PRIORITY`, then file order of train.parquet). Spectra are stored in file order; `evaluate.py` re-sorts the same way.
Output (data tree, `evalsets/g_hold_m/`: test.parquet in competition format with several rows per molecule_id, labels.parquet, strata.parquet, manifest.json) and the small git manifest
`manifests/g_hold_m.json` (counts, seed, sha256 of the three parquet files, and the exclusion check recomputed from the files just written).
Fold 0 is also MIST-ours' validation fold (early stopping): allowed for G-HOLD-style selection, never for G-ABS / G-NPX / G-MSG. Labels are read only for the oracle formula downstream.
G-ABS, G-NPX and G-MSG are not read here (their identities are inside the exclusion sets already).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "gen"))
from common import A15, D28, MAN, MSG_TSV, PACKED_META, PREP, SEED, STRUCTS, TRAIN_PARQUET, sha256, write_json  # noqa: E402
from build_prep import POS_ION, TEST_COLS, comp_format, valid_formula  # noqa: E402  (the SAME row rules as G-HOLD)
from check_leakage import sig  # noqa: E402                                              (the SAME peak signature as the T3 check)
import subform as S  # noqa: E402

EVAL = D28 / "evalsets"
OUT = EVAL / "g_hold_m"
N_IDENT, N_SPEC_MAX, N_SPEC_MIN = 500, 4, 2
G_HOLD_CAND_ROWS, G_HOLD_CAND_IDS = 265557, 46681     # evalsets/g_hold/manifest.json: the population G-HOLD drew from
FILES = ("test.parquet", "labels.parquet", "strata.parquet")


def adduct_priority():
    import gen_lib as G
    return G.ADDUCT_PRIORITY


def verify(out: Path = OUT) -> dict:
    """Recompute the exclusion check from the files on disk (never from the build's own variables)."""
    ex = json.loads((PREP / "exclusions.json").read_text())
    lab = pd.read_parquet(out / "labels.parquet")
    te = pd.read_parquet(out / "test.parquet", columns=["molecule_id", "spectrum_id", "adduct"])
    st = pd.read_parquet(STRUCTS, columns=["key", "fold_scaffold"]).drop_duplicates("key").set_index("key")
    keys = set(lab.truth_key)
    res = {"identities": int(len(keys)), "molecules": int(len(lab)), "spectra": int(len(te)),
           "identities_in_exclusion_set": {n: len(keys & set(v)) for n, v in ex["expanded"].items()},
           "identities_in_eval_only": len(keys & set(ex["eval_only"])),
           "identities_not_in_fold0": int((st.fold_scaffold.reindex(sorted(keys)).to_numpy() != 0).sum()),
           "identities_in_train_index_final": len(keys & set(pd.read_parquet(PREP / "train_index_final.parquet", columns=["key"]).key))}
    meta = pd.read_parquet(PACKED_META, columns=["spec_id", "shipped_key14"])
    meta = meta[meta.spec_id.isin(te.spectrum_id)]
    res["spectra_shipped_key14_in_eval_only"] = int(meta.shipped_key14.isin(set(ex["eval_only"])).sum())
    res["spectra_found_in_packed_meta"] = int(len(meta))
    res["molecule_ids_unique_per_identity"] = bool(lab.molecule_id.is_unique and lab.truth_key.is_unique)
    res["spectra_unmapped_to_mist_ion"] = int(sum(S.ion_name(a) is None for a in te.adduct))
    res["spectra_per_molecule"] = te.groupby("molecule_id").size().value_counts().sort_index().to_dict()
    res["all_clean"] = bool(res["identities_in_eval_only"] == 0 and res["identities_in_train_index_final"] == 0 and res["identities_not_in_fold0"] == 0
                            and res["spectra_shipped_key14_in_eval_only"] == 0 and res["spectra_unmapped_to_mist_ion"] == 0 and res["molecule_ids_unique_per_identity"]
                            and all(v == 0 for n, v in res["identities_in_exclusion_set"].items() if n != "HOLD_FOLD")
                            and min(res["spectra_per_molecule"]) >= N_SPEC_MIN and max(res["spectra_per_molecule"]) <= N_SPEC_MAX)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    if a.verify_only:
        print(json.dumps(verify(), indent=1, default=str))
        return
    PRI = adduct_priority()
    ex = json.loads((PREP / "exclusions.json").read_text())
    E_eval = set(ex["eval_only"])
    funnel: dict = {}

    # ------------------------------------------------------------------ the G-HOLD candidate population (build_prep.py rules, same order)
    meta = pd.read_parquet(PACKED_META, columns=["spec_id", "official_key", "formula", "polarity", "adduct", "instrument_class", "precursor_mz",
                                                 "flag_adduct_bad", "flag_isf", "flag_dup_conflict", "shipped_key14"])
    meta["pidx"] = np.arange(len(meta))
    t = meta[meta.spec_id.str.startswith("train:")].copy()
    t["row"] = t.spec_id.str.slice(6).astype(np.int64)
    st = pd.read_parquet(STRUCTS, columns=["key", "smiles", "formula", "fold_scaffold"]).drop_duplicates("key").set_index("key")
    funnel["train_rows"] = len(t)
    t = t[t.adduct.isin(POS_ION | {"[M+H3N+H]+"})]; funnel["positive_ion_vocab"] = len(t)
    t = t[~t.flag_adduct_bad.fillna(False)]; funnel["not_adduct_bad"] = len(t)
    t = t[~t.flag_isf.fillna(False)]; funnel["not_isf"] = len(t)
    t = t[t.formula.map(valid_formula)]; funnel["valid_formula"] = len(t)
    t = t[t.official_key.isin(st.index)]; funnel["key_in_structures"] = len(t)
    t = t[(st.formula.reindex(t.official_key).to_numpy() == t.formula.to_numpy())]; funnel["formula_equals_structure"] = len(t)
    fold = st.fold_scaffold.reindex(t.official_key).to_numpy()
    cand = t[(fold == 0) & ~(t.official_key.isin(E_eval) | t.shipped_key14.isin(E_eval)).to_numpy()].copy()
    funnel["fold0_outside_eval_exclusions_rows"], funnel["fold0_outside_eval_exclusions_identities"] = len(cand), int(cand.official_key.nunique())
    assert (len(cand), cand.official_key.nunique()) == (G_HOLD_CAND_ROWS, G_HOLD_CAND_IDS), "population differs from G-HOLD's (evalsets/g_hold/manifest.json)"
    print("population equals G-HOLD's:", funnel["fold0_outside_eval_exclusions_rows"], "rows,", funnel["fold0_outside_eval_exclusions_identities"], "identities", flush=True)

    # ------------------------------------------------------------------ the shipped adduct must be a MIST ion (evaluate.py's filter); the shipped string is what evaluate.py sees
    shipped = pq.ParquetFile(str(TRAIN_PARQUET)).read(columns=["adduct"]).column("adduct").to_pandas()
    cand["adduct_shipped"] = shipped.iloc[cand.row.to_numpy()].to_numpy()
    funnel["shipped_adduct_differs_from_harmonised"] = int((cand.adduct_shipped != cand.adduct).sum())
    ok = np.array([S.ion_name(x) is not None for x in cand.adduct_shipped])
    funnel["shipped_adduct_not_a_mist_ion"] = int((~ok).sum())
    cand = cand[ok].copy()

    # ------------------------------------------------------------------ peak-level exclusion against every row of the fixed training index (train_index_final)
    mz = np.load(A15 / "packed_v1/mz.npy", mmap_mode="r")
    it = np.load(A15 / "packed_v1/inten.npy", mmap_mode="r")
    off = np.load(A15 / "packed_v1/off.npy")
    cand["sig"] = [sig(mz[off[p]:off[p + 1]], it[off[p]:off[p + 1]]) for p in cand.pidx.to_numpy()]
    cand_sigs = set(cand.sig)
    ti = pd.read_parquet(PREP / "train_index_final.parquet", columns=["src", "row", "pidx"])
    hit_rows, msg = 0, None
    seen_sigs: set = set()
    for src, row, p in zip(ti.src.to_numpy(), ti.row.to_numpy(), ti.pidx.to_numpy()):
        if src == 0:
            s = sig(mz[off[p]:off[p + 1]], it[off[p]:off[p + 1]])
        else:
            if msg is None:
                msg = pd.read_csv(MSG_TSV, sep="\t", usecols=["mzs", "intensities"])
            s = sig([float(x) for x in msg.mzs.iat[row].split(",")], [float(x) for x in msg.intensities.iat[row].split(",")])
        if s in cand_sigs:
            seen_sigs.add(s)
            hit_rows += 1
    funnel["train_index_final_rows_scanned"] = int(len(ti))
    funnel["train_index_final_rows_equal_to_a_candidate_spectrum"] = hit_rows
    peak = cand.sig.isin(seen_sigs)
    funnel["candidate_spectra_dropped_peak_equal_to_a_training_row"] = int(peak.sum())
    funnel["identities_touched_by_that"] = int(cand[peak].official_key.nunique())
    cand = cand[~peak].copy()
    before = len(cand)
    cand = cand.sort_values("row", kind="mergesort").drop_duplicates(["official_key", "sig"], keep="first")
    funnel["candidate_spectra_dropped_duplicate_signature_within_identity"] = before - len(cand)
    funnel["candidate_spectra_remaining"] = int(len(cand))

    # ------------------------------------------------------------------ eligible identities, seed-28 draw, <= 4 spectra each
    n_by = cand.groupby("official_key").size()
    eligible = np.array(sorted(n_by[n_by >= N_SPEC_MIN].index))
    funnel["identities_with_ge1_spectrum"], funnel["eligible_identities_ge2_spectra"] = int(len(n_by)), int(len(eligible))
    rng = np.random.default_rng(SEED)
    pick = set(rng.choice(eligible, size=min(N_IDENT, len(eligible)), replace=False).tolist())
    sel = cand[cand.official_key.isin(pick)].copy()
    sel["_pri"] = sel.adduct_shipped.map(PRI).fillna(9)
    sel = sel.sort_values(["official_key", "_pri", "row"], kind="mergesort").groupby("official_key", sort=True).head(N_SPEC_MAX)
    first = sel.groupby("official_key").row.min().sort_values(kind="mergesort")           # identity order: first file row, as G-HOLD orders by row
    mid_of = {k: f"holdm_{i:04d}" for i, k in enumerate(first.index)}
    sel["_order"] = sel.official_key.map({k: i for i, k in enumerate(first.index)})
    sel = sel.sort_values(["_order", "row"], kind="mergesort")                            # identity order, then file order within the identity
    mid = sel.official_key.map(mid_of).reset_index(drop=True)

    # ------------------------------------------------------------------ competition-format spectra (rows taken from train.parquet exactly as build_prep does for G-HOLD)
    full = pq.ParquetFile(str(TRAIN_PARQUET)).read(columns=["ms2_mzs", "ms2_normalized_intensities", "base_peak_intensity", "adduct", "ionization_mode", "instrument_type",
                                                          "precursor_mz", "collision_energy_orig", "collision_energy_ev", "collision_energy_orig_units"])
    tbl = full.take(sel.row.to_numpy()).to_pandas()
    tbl["spectrum_id"] = [f"train:{r}" for r in sel.row]
    assert (tbl.adduct.to_numpy() == sel.adduct_shipped.to_numpy()).all()
    OUT.mkdir(parents=True, exist_ok=True)
    comp_format(tbl, mid).to_parquet(OUT / "test.parquet", index=False)
    ids = sel.drop_duplicates("official_key", keep="first")        # one label row per identity (sel is in identity order, then file order)
    mids = ids.official_key.map(mid_of).to_numpy()
    rows_by_key = sel.groupby("official_key").row.apply(lambda s: ",".join(str(int(x)) for x in s)).reindex(ids.official_key).to_numpy()
    pd.DataFrame({"molecule_id": mids, "truth_key": ids.official_key.to_numpy(), "truth_smiles": st.smiles.reindex(ids.official_key).to_numpy(), "formula": ids.formula.to_numpy(),
                  "mass": np.nan, "train_row": ids.row.to_numpy(), "train_rows": rows_by_key}).to_parquet(OUT / "labels.parquet", index=False)
    g = sel.assign(_mid=mid.to_numpy()).sort_values(["_mid", "_pri", "row"], kind="mergesort")   # evaluate.py's order: adduct priority, then file order
    pri_first = g.drop_duplicates("_mid", keep="first").set_index("_mid")
    strata = pd.DataFrame({"molecule_id": mids})
    strata["n_spectra"] = g.groupby("_mid").size().reindex(mids).to_numpy()
    strata["adduct"] = pri_first.adduct_shipped.reindex(mids).to_numpy()
    strata["adducts"] = g.groupby("_mid").adduct_shipped.agg("|".join).reindex(mids).to_numpy()
    strata["instrument_class"] = pri_first.instrument_class.reindex(mids).to_numpy()
    strata["n_spectra_available"] = n_by.reindex(ids.official_key).to_numpy()
    strata.to_parquet(OUT / "strata.parquet", index=False)

    # ------------------------------------------------------------------ informational: how many of the stored spectra yield a MIST item under the oracle formula (not a selection rule)
    lab = pd.read_parquet(OUT / "labels.parquet").set_index("molecule_id")
    te = pd.read_parquet(OUT / "test.parquet")
    assignable = []
    for r in te.itertuples(index=False):
        o = S.assign(lab.loc[r.molecule_id, "formula"], np.asarray(r.ms2_mzs, float), np.asarray(r.ms2_normalized_intensities, float), float(r.precursor_mz), r.adduct)
        assignable.append(o is not None)
    te["_ok"] = assignable
    n_ok = te.groupby("molecule_id")._ok.sum()
    funnel_info = {"spectra_with_a_mist_item_under_oracle_formula": int(sum(assignable)), "spectra_without": int(len(assignable) - sum(assignable)),
                   "molecules_with_lt2_mist_items": int((n_ok < N_SPEC_MIN).sum())}

    # ------------------------------------------------------------------ overlap with G-HOLD (informational), the recomputed exclusion check, the manifest
    gh = pd.read_parquet(EVAL / "g_hold" / "labels.parquet", columns=["truth_key", "train_row"])
    gh_rows = set(gh.train_row.tolist())
    chk = verify(OUT)
    man = {"set": "g_hold_m", "seed": SEED, "fold": "harness fold_scaffold == 0, outside prep/exclusions.json eval_only (same population as g_hold)",
           "target_identities": N_IDENT, "min_spectra": N_SPEC_MIN, "max_spectra": N_SPEC_MAX, "identities": int(len(mids)), "molecules": int(len(mids)), "spectra": int(len(te)),
           "spectra_per_molecule": {int(k): int(v) for k, v in te.groupby("molecule_id").size().value_counts().sort_index().items()},
           "adduct_mix_all_spectra": te.adduct.value_counts().to_dict(), "funnel": funnel, "mist_item_check_informational": funnel_info,
           "overlap_with_g_hold": {"identities": int(len(set(lab.truth_key) & set(gh.truth_key))), "spectra": int(len(set(sel.row) & gh_rows))},
           "exclusion_check_recomputed_from_files": chk, "sha256": {f: sha256(OUT / f) for f in FILES},
           "rules": "peak-level: a candidate spectrum equal (check_leakage.sig) to any train_index_final row is dropped; duplicate signatures inside an identity count once (see module docstring)",
           "note": "fold 0 = MIST-ours validation fold: allowed for G-HOLD-style selection, never for G-ABS / G-NPX / G-MSG; G-ABS / G-NPX / G-MSG not read by this script"}
    write_json(OUT / "manifest.json", man)
    write_json(MAN / "g_hold_m.json", man)
    print(json.dumps(man, indent=1, default=str))
    assert chk["all_clean"], "exclusion check failed"


if __name__ == "__main__":
    main()
