"""EXP019 A1: run BENCH v1's leakage, stratum and format checks against the real identity sets; write the report.

Run with the EXP015 venv, repo root on PYTHONPATH (cpu_job.slurm). The stratum flags are RECOMPUTED here from the raw identity sets, not read
back from the builder's strata.parquet. Exits non-zero if any check fails.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_bench as BB  # noqa: E402
import bench_checks as C  # noqa: E402
from casmi_harness import packed as PK  # noqa: E402
from casmi_harness.entropy import entropy_sim, prep  # noqa: E402
from casmi_harness.spectra_flags import spectrum_flags  # noqa: E402

B18 = BB.B18
D19 = BB.D19

spec = importlib.util.spec_from_file_location("bss", REPO / "experiments/exp015/scripts/build_spectra_store.py")
bss = importlib.util.module_from_spec(spec)
sys.modules["bss"] = bss
spec.loader.exec_module(bss)


def main() -> int:
    bench = D19 / "bench_v1"
    train = B18.load_train_key_sets()
    labels = pd.read_parquet(bench / "labels.parquet")
    strata = pd.read_parquet(bench / "strata.parquet")
    test = pd.read_parquet(bench / "test.parquet")
    sample = pd.read_csv(bench / "sample_submission.csv")
    visible = pd.read_parquet(B18.D14_COMP / "test.parquet")
    visible_sample = pd.read_csv(B18.D14_COMP / "sample_submission.csv")
    msg = pd.read_csv(B18.EXT / "massspecgym/MassSpecGym.tsv", sep="\t", usecols=["smiles"]).smiles.drop_duplicates().tolist()
    msg_keys = {k for k in B18.keys_of(msg) if k}
    mirror_keys = set(pd.read_parquet(B18.D16 / "arm_a/subset.parquet", columns=["key"]).key)
    report = {"format": C.check_format(test, sample, visible, visible_sample), "halves": C.check_halves(strata),
              "molecules": int(len(labels)), "labels_keys_unique": bool(labels.truth_key.is_unique),
              "every_molecule_has_spectra": bool(set(labels.molecule_id) == set(test.molecule_id))}
    # ---- stratum membership recomputed from the raw sets --------------------------------------------------------------------
    st = pd.read_parquet(D19 / "harness_v1.3/structures.parquet").set_index("key")
    ppk = BB.pipeline_pool_keys()
    plain = {k: B18.plain_key14(s) for k, s in zip(labels.truth_key, labels.truth_smiles)}
    all_train = train["official"] | train["shipped"] | train["pool_train"]
    rec = labels[["molecule_id", "truth_key"]].copy()
    rec["in_pipeline_pool"] = [(k in ppk) or (plain[k] in ppk) for k in rec.truth_key]
    sub = st.reindex(rec.truth_key)
    rec["np_db_member"] = sub[["in_coconut_2026", "in_lotus_2022", "in_npatlas"]].fillna(False).any(axis=1).to_numpy()
    rec["in_pubchem"] = sub.in_pubchem.fillna(False).astype(bool).to_numpy()
    rec = rec.merge(strata[["molecule_id", "stratum", "half", "scaffold", "mirror_seen", "msg_seen"]], on="molecule_id")
    sets = {"train_official": train["official"], "train_shipped": train["shipped"], "train_pool": train["pool_train"]}
    report["strata_recomputed"] = C.check_strata(labels, rec, sets)
    twins = B18.twin_components(PK.Packed(str(D19 / "packed_v2")).meta[["official_key", "shipped_key14"]])
    train_comps = {twins[k] for k in all_train if k in twins}
    non_lib = labels[~labels.molecule_id.isin(strata.molecule_id[strata.stratum == "LIB"])]
    report["identity_overlap_non_lib"] = C.check_overlaps(set(non_lib.truth_key), {
        "train_official_keys": train["official"], "train_shipped_inchikey14": train["shipped"], "pool_train_structs_keys": train["pool_train"],
        "massspecgym_official_keys": msg_keys})
    report["plain_key14_overlap_non_lib"] = {n: int(sum(plain[k] in train[n] for k in non_lib.truth_key)) for n in ("shipped", "pool_train")}
    report["twin_in_train_non_lib"] = int(sum(twins.get(k) in train_comps for k in non_lib.truth_key if k in twins))
    lib = labels[labels.molecule_id.isin(strata.molecule_id[strata.stratum == "LIB"])]
    report["lib_truth_in_train_official"] = f"{int(lib.truth_key.isin(train['official']).sum())}/{len(lib)}"
    report["massspecgym_overlap_all_strata"] = int(labels.truth_key.isin(msg_keys).sum()) if BB.EXCLUDE_MSG else "not excluded"
    report["mirror_flag_matches_subset"] = bool((labels.set_index("molecule_id").truth_key.isin(mirror_keys)
                                                 == strata.set_index("molecule_id").mirror_seen.reindex(labels.molecule_id)).all())
    # ---- spectrum level, from the emitted peaks ---------------------------------------------------------------------------------
    P = PK.Packed(str(D19 / "packed_v2"))
    meta = P.meta
    tr_mask = meta.source.str.startswith("train/").to_numpy()
    tr_idx = np.flatnonzero(tr_mask)
    prec = meta.precursor_mz.to_numpy(dtype=float)[tr_idx]
    o = np.argsort(prec)
    tr_idx, prec = tr_idx[o], prec[o]
    tr_key = meta.official_key.to_numpy()[tr_idx]
    tr_pol = meta.polarity.to_numpy()[tr_idx]
    key_of = dict(zip(labels.molecule_id, labels.truth_key))
    stratum_of = dict(zip(strata.molecule_id, strata.stratum))
    n_hash = 0
    same_key_max, merge_max, cross = [], [], []
    for r in test.itertuples(index=False):
        mz = np.sort(np.asarray(r.ms2_mzs, dtype=np.float64))
        if bss.phash(mz, float(r.precursor_mz)) in train["peak_hash"]:
            n_hash += 1
        q = BB._clean_prep(np.asarray(r.ms2_mzs, dtype=np.float64), np.asarray(r.ms2_normalized_intensities, dtype=np.float64))
        lo, hi = np.searchsorted(prec, [r.precursor_mz - 0.01, r.precursor_mz + 0.01])
        pol = 1 if r.ionization_mode == "positive" else -1
        best_same, best_cross = 0.0, 0.0
        for j in range(lo, hi):
            if tr_pol[j] != pol:
                continue
            m, it = P.peaks(tr_idx[j])
            if not len(m):
                continue
            s = entropy_sim(q, prep(m, it))
            if tr_key[j] == key_of[r.molecule_id]:
                best_same = max(best_same, s)
            else:
                best_cross = max(best_cross, s)
        same_key_max.append(best_same)
        cross.append((r.molecule_id, best_cross))
    sk = pd.Series(same_key_max, index=test.spectrum_id)
    cr = pd.DataFrame(cross, columns=["molecule_id", "sim"])
    cr["stratum"] = cr.molecule_id.map(stratum_of)
    report["spectra_checked"] = int(len(test))
    report["byte_identical_to_train_spectrum"] = int(n_hash)
    report["same_key_near_duplicates_ge_.99"] = int((sk >= BB.DUP_SIM).sum())
    report["same_key_max_entropy_sim_by_stratum_p50_p90_max"] = {
        s: [float(x) for x in np.quantile(sk[test.set_index("spectrum_id").molecule_id.map(stratum_of).reindex(sk.index) == s].to_numpy(), [.5, .9, 1.0])]
        for s in ("LIB",)}
    report["cross_structure_near_duplicates_ge_.99_by_stratum"] = {s: int(((cr.stratum == s) & (cr.sim >= BB.DUP_SIM)).sum()) for s in C.STRATA}
    report["note_cross_structure"] = ("a train spectrum with ANOTHER label at entropy sim >= .99 within 0.01 Da is a decoy, not an identity leak; "
                                      "reported, not a failure")
    # ---- deliberate overlap: the same checker must FAIL once one BENCH identity is planted in a forbidden set ------------------------
    planted = C.check_overlaps(set(non_lib.truth_key), {"planted": {non_lib.truth_key.iloc[0]}})
    report["deliberate_overlap_detected"] = bool(not planted["passed"])
    report["identity_sets"] = {"train_official": len(train["official"]), "train_shipped": len(train["shipped"]), "pool_train": len(train["pool_train"]),
                               "massspecgym": len(msg_keys), "mirror_subset": len(mirror_keys)}
    report["passed"] = bool(report["format"]["passed"] and report["halves"]["passed"] and report["strata_recomputed"]["passed"]
                            and report["identity_overlap_non_lib"]["passed"] and all(v == 0 for v in report["plain_key14_overlap_non_lib"].values())
                            and report["twin_in_train_non_lib"] == 0 and report["lib_truth_in_train_official"].split("/")[0] == report["lib_truth_in_train_official"].split("/")[1]
                            and report["labels_keys_unique"] and report["every_molecule_has_spectra"] and report["mirror_flag_matches_subset"]
                            and report["byte_identical_to_train_spectrum"] == 0 and report["same_key_near_duplicates_ge_.99"] == 0
                            and report["deliberate_overlap_detected"] and (report["massspecgym_overlap_all_strata"] in (0, "not excluded")))
    text = json.dumps(report, indent=2, sort_keys=True, default=str) + "\n"
    (bench / "leakage_report.json").write_text(text)
    out = Path("experiments/exp019/manifests/leakage_report.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print(text)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
