"""EXP023 Part B: dev sets T (EXP015 C3-time, 350) and B (EXP015 C3-absent, 350), plus the hide sets and per-set universe views.

For every query molecule: up to 4 query spectra (host adducts, high-resolution instruments, tier-ordered draw as BENCH), the truth and its key twins (hide set), flags (in train.parquet, Mirror-seen, MassSpecGym-seen).
Per set, `row_mask.npy` hides universe rows from seed draws and `keys_sorted.npy` is the novelty universe:
  * every set: the hide sets of ALL dev molecules (truths + twins) are removed from both (a truth must neither seed nor block);
  * T (pre-cutoff regime): additionally every post-cutoff universe row is removed (EXP015 `post_cutoff_universe_mask`): the universe is the pre-2024-12 structure set.
Labels never enter a pipeline: labels.parquet and hide.json are for scoring and for the simulated-absence hooks of the dev notebook run only.

    build_dev_c3.py            (CPU job, ~20 GB RAM)
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402
from casmi_harness import packed as PK  # noqa: E402
from casmi_harness.adducts import HOST_TEN  # noqa: E402
from casmi_harness.design import h32  # noqa: E402
from casmi_harness.harness import post_cutoff_universe_mask  # noqa: E402
from casmi_harness.spectra_flags import spectrum_flags  # noqa: E402

SEED = 23
MAX_SPECTRA = 4
HIGH_RES = ("timsTOF", "Orbitrap", "QTOF")
VISIBLE_TEST_ADDUCTS = ("[M+H]+", "[M+NH4]+", "[M+Na]+", "[M+K]+", "[M-H]-", "[M+Cl]-", "[M+CH2O2-H]-")
TIER = {a: (0 if a in ("[M+H]+", "[M-H]-") else (1 if a in VISIBLE_TEST_ADDUCTS else 2)) for a in HOST_TEN}
S2 = C.D19 / "spectra_v2"


def mid_of(prefix: str, key: str) -> str:
    return prefix + hashlib.sha256(f"exp023:{SEED}:{key}".encode()).hexdigest()[:6]


def main():
    out_root = C.DEV
    out_root.mkdir(parents=True, exist_ok=True)
    sets = {"c3time": "t_", "c3abs": "b_"}
    queries = {n: pd.read_parquet(C.D15 / f"harness_v1/reach_queries_{n}.parquet") for n in sets}
    P = PK.Packed(str(C.D19 / "packed_v2"))
    meta = P.meta
    S = pd.read_parquet(C.D19 / "harness_v1.3/structures.parquet", columns=["key", "twin", "sources", "smiles"])
    twin_members = S[S.twin.notna()].groupby("twin").key.apply(list).to_dict()
    twin_of = dict(zip(S.key, S.twin))
    mirror_keys = set(pd.read_parquet(C.D15.parent / "CASMI_Experiment_016/arm_a/subset.parquet", columns=["key"]).key)
    train_keys = set()
    flags2 = np.load(C.UIDX / "flags2.npy", mmap_mode="r")
    ukeys = np.load(C.UIDX / "key.npy", mmap_mode="r")
    log = {}
    all_hide = set()
    built = {}
    for name, prefix in sets.items():
        q = queries[name].reset_index(drop=True)
        rows = meta[meta.official_key.isin(set(q.key))].copy()
        fl = spectrum_flags(rows, np.diff(P.off)[rows.index.to_numpy()])
        rows["adduct_used"] = fl["host_adduct"]
        rows["query_ok"] = fl["query_ok"]
        rows = rows[rows.query_ok & rows.instrument_class.isin(HIGH_RES) & np.isfinite(rows.precursor_mz)]
        log[name] = {"queries": len(q), "with_usable_spectra": int(rows.official_key.nunique())}
        drawn = []
        for key, g in rows.groupby("official_key"):
            rng = np.random.default_rng(h32(f"{SEED}:draw:{key}"))
            tiers = np.array([TIER.get(a, 2) for a in g.adduct_used])
            order = np.lexsort((rng.random(len(g)), tiers))
            drawn.append(g.iloc[np.sort(order[:MAX_SPECTRA])])
        drawn = pd.concat(drawn)
        wanted = set(drawn.spec_id)
        raw = []
        for f in sorted(set(drawn.file)):
            t = pq.read_table(S2 / f, columns=["spec_id", "smiles", "mz", "inten", "ce_ev", "ce_units"]).to_pandas()
            raw.append(t[t.spec_id.isin(wanted)])
        raw = pd.concat(raw).set_index("spec_id")
        keys_with = sorted(drawn.official_key.unique())
        ids = {k: mid_of(prefix, k) for k in keys_with}
        test_rows, spec_source = [], []
        for r in drawn.itertuples(index=False):
            s = raw.loc[r.spec_id]
            ev = [float(x) for x in s.ce_ev] if s.ce_ev is not None else []
            neg = int(r.polarity) < 0
            orig = ",".join(("-" if neg else "") + (str(int(c)) if float(c).is_integer() else str(c)) for c in ev)
            mz = np.asarray(s.mz, np.float64)
            it = np.asarray(s.inten, np.float64)
            test_rows.append({"molecule_id": ids[r.official_key], "spectrum_id": "s_" + hashlib.sha256(f"exp023:{SEED}:{r.spec_id}".encode()).hexdigest()[:8], "ms2_mzs": mz.tolist(),
                              "ms2_normalized_intensities": (it / float(np.max(it))).tolist(), "base_peak_intensity": float("nan"), "adduct": r.adduct_used,
                              "ionization_mode": "negative" if neg else "positive", "instrument_type": str(r.instrument_class), "precursor_mz": float(r.precursor_mz),
                              "collision_energy_orig": orig, "collision_energy_ev": sorted(ev),
                              "collision_energy_orig_units": str(s.ce_units) if s.ce_units and s.ce_units != "unknown" else ("eV" if ev else "unknown")})
            spec_source.append((ids[r.official_key], r.source, r.instrument_class))
        test = pd.DataFrame(test_rows)
        test["_o1"] = test.molecule_id.map(lambda m: h32(f"{SEED}:order:{m}"))
        test["_o2"] = test.spectrum_id.map(lambda m: h32(f"{SEED}:sorder:{m}"))
        test = test.sort_values(["_o1", "_o2"]).drop(columns=["_o1", "_o2"]).reset_index(drop=True)
        d = out_root / name
        d.mkdir(parents=True, exist_ok=True)
        test.to_parquet(d / "test.parquet", index=False)
        qq = q[q.key.isin(keys_with)].copy()
        qq["molecule_id"] = qq.key.map(ids)
        labels = qq.rename(columns={"key": "truth_key", "smiles": "truth_smiles"})[["molecule_id", "truth_key", "truth_smiles", "formula", "mass"]]
        labels.to_parquet(d / "labels.parquet")
        hide = {}
        for r in labels.itertuples(index=False):
            tw = twin_members.get(twin_of.get(r.truth_key), []) if twin_of.get(r.truth_key) is not None and not pd.isna(twin_of.get(r.truth_key)) else []
            hide[r.molecule_id] = sorted({r.truth_key, *tw})
            all_hide.update(hide[r.molecule_id])
        (d / "hide.json").write_text(json.dumps(hide))
        src = pd.DataFrame(spec_source, columns=["molecule_id", "source", "instrument"]).groupby("molecule_id").agg(source=("source", lambda x: "|".join(sorted(set(x)))), instrument=("instrument", lambda x: "|".join(sorted(set(x)))))
        strata = labels.set_index("molecule_id").join(src)
        strata["mirror_seen"] = strata.truth_key.isin(mirror_keys)
        strata["n_spectra"] = test.groupby("molecule_id").size()
        strata["adducts"] = test.groupby("molecule_id").adduct.agg(lambda x: "|".join(sorted(set(x))))
        strata.reset_index().to_parquet(d / "flags.parquet")
        log[name].update(molecules=int(len(labels)), spectra=int(len(test)), mean_spectra=round(float(len(test) / len(labels)), 3), mirror_seen=int(strata.mirror_seen.sum()),
                         sources=strata.source.value_counts().to_dict(), instruments=strata.instrument.value_counts().to_dict())
        built[name] = d
    # BENCH ABSENT 59: its truths are in no database; hide them anyway (identity-safe) so the three sets share one convention
    lab59 = pd.read_parquet(C.DEV / "absent59/labels.parquet")
    all_hide.update(lab59.truth_key)
    # universe views
    key_arr = np.asarray(ukeys)
    hide_b = np.array(sorted(k.encode() for k in all_hide), dtype="S14")
    hidden_rows = np.isin(key_arr, hide_b)
    log["hide"] = {"keys": len(all_hide), "universe_rows_hidden": int(hidden_rows.sum())}
    info = json.load(open(C.D15 / "harness_v1/c3_time_cutoff.json"))
    U = pd.read_parquet(C.D15 / "universe_v1/universe.parquet", columns=["first_cid", "in_coconut_2021", "in_coconut_2022", "in_lotus_2022", "in_npatlas", "npatlas_year"])
    post = post_cutoff_universe_mask(type("X", (), {"df": U})(), info)
    del U
    log["post_cutoff_rows"] = int(post.sum())
    views = {"c3time": hidden_rows | post, "c3abs": hidden_rows, "absent59": hidden_rows}
    for name, mask in views.items():
        d = out_root / name
        d.mkdir(parents=True, exist_ok=True)
        np.save(d / "row_mask.npy", mask)
        np.save(d / "keys_sorted.npy", np.sort(key_arr[~mask]))
        log.setdefault("views", {})[name] = {"hidden_rows": int(mask.sum()), "novelty_universe_keys": int((~mask).sum())}
    (out_root / "build_dev_c3.json").write_text(json.dumps(log, indent=1, default=str))
    print(json.dumps(log, indent=1, default=str))


if __name__ == "__main__":
    main()
