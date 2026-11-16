"""EXP030 Part C 3.1: build NIT, a labelled stratum of Enveda-180 structures absent from train (stands for the hidden PUBCHEM class).

    PYTHONPATH=. build_nit.py --out CASMI_Experiment_030/nit/v1 --receipt experiments/exp030/manifests/nit_manifest.json

Source: our Zenodo copy of Enveda-180 (record 21346580, CC BY 4.0; the host: "Data in the Zenodo release of Enveda-180 are fine to use"), as loaded into the harness spectra
store (source `enveda180_zenodo`, the same store and conventions EXP018 used for SHADOW, from which CAT2-SHADOW comes). The public Kaggle copy of this set is not used.

Eligible structure (PLAN 3.1):
  - official key (casmi_harness.identity) in no train.parquet row, under every key convention the engines could know (official, shipped InChIKey14, the v2 pool's train
    structures) and not a key twin of one (EXP018's rule);
  - not a truth of NPX, CAT2 or ABS;
  - at least one spectrum with >= 3 peaks, a finite precursor, not a duplicate of a train spectrum, whose adduct type occurs in the EXP027 strata test files;
  - processable by the chain: neutral mass inside the query range and a non-empty engine-2 pool window (+-20 ppm of COCONUT + ChEBI/LipidMaps + train masses; EXP018's
    rule: engine 2 fails closed otherwise, and the hidden set evidently has no such molecule). Counted as an exclusion.
Adduct group from the structure's eligible spectra: core ([M+H]+ / [M-H]-), else waterloss_only (the three water-loss adducts only: a structure the release lists only through
in-source-fragment precursors), else v7_other. Up to 400 structures, seed 30, sampled to the adduct-group mix of the EXP027 CAT2 + ABS strata (core 246 : waterloss_only 63 :
v7_other 12); spectra drawn tier-ordered (core, other visible adducts, water-loss) with the visible test's mean of 3.03 spectra per molecule and at most 6. Written in
test.parquet's columns and the store's m/z convention (as SHADOW). Labels go to labels.parquet under the data tree only; the receipt in the repo is label-free.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "experiments/exp018/scripts"))
import build_shadow as BS  # noqa: E402  (load_train_key_sets, twin_components, keys_of, constants)
from casmi_harness import identity, paths  # noqa: E402
from casmi_harness.adducts import neutral_from_mz, parse  # noqa: E402
from casmi_harness.counts import count_distribution  # noqa: E402
from casmi_harness.design import QUERY_MASS, h32  # noqa: E402
from casmi_harness.packed import Packed  # noqa: E402
from casmi_harness.spectra_flags import spectrum_flags  # noqa: E402

SEED = 30
MAX_N = 400
MAX_SPECTRA = 6
MEAN_SPECTRA = 3.0325
MIX = {"core": 246, "waterloss_only": 63, "v7_other": 12}       # EXP027 CAT2 + ABS strata (PLAN 3.1)
D27 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/proxy")
VISIBLE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition")
CORE = ("[M+H]+", "[M-H]-")
WATER = ("[M-H2O+H]+", "[M-2H2O+H]+", "[M-H2O-H]-")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def quotas(avail: dict, n_max: int) -> dict:
    """largest N <= n_max whose mix-proportional quotas fit the available counts (rounded, sum = N)"""
    tot = sum(MIX.values())
    for n in range(n_max, 0, -1):
        q = {g: int(round(n * MIX[g] / tot)) for g in MIX}
        d = n - sum(q.values())
        q["core"] += d
        if all(q[g] <= avail.get(g, 0) for g in MIX):
            return q
    return {g: 0 for g in MIX}


def build(out: Path, receipt: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    identity.require_official_rdkit()
    log: dict = {"seed": SEED, "max_n": MAX_N, "max_spectra": MAX_SPECTRA, "mean_spectra_target": MEAN_SPECTRA, "mix_target": MIX,
                 "source": "Enveda-180, Zenodo record 21346580 (CC BY 4.0, host-approved), harness store source enveda180_zenodo"}
    train = BS.load_train_key_sets()
    all_train = train["official"] | train["shipped"] | train["pool_train"]
    log["train_key_counts"] = {k: len(v) for k, v in train.items()}
    proxy_truth = set()
    for px in ("npx", "cat2abs"):
        proxy_truth |= set(pd.read_parquet(D27 / px / "labels.parquet").truth_key)
    strata_adducts = set()
    for px in ("npx", "cat2abs"):
        strata_adducts |= set(pd.read_parquet(D27 / px / "test.parquet", columns=["adduct"]).adduct.astype(str))
    log["proxy_truth_keys"] = len(proxy_truth)
    log["allowed_adducts"] = sorted(strata_adducts)

    P = Packed()
    meta = P.meta
    npk = P.off[1:] - P.off[:-1]
    m = (meta["source"] == "enveda180_zenodo").to_numpy()
    sub = meta[m].reset_index(drop=True)
    flags = spectrum_flags(sub, npk[m])
    host_sig = {parse(h): h for h in BS.HOST_TEN}

    def host_name(a):
        p = parse(a) if isinstance(a, str) else None
        if p is None:
            return None
        for q, h in host_sig.items():
            if p[0] == q[0] and p[2] == q[2] and abs(p[1] - q[1]) < 1e-6:
                return h
        return None

    sub["adduct_used"] = [host_name(a) for a in flags["adduct"]]
    log["store_rows_enveda180"] = int(len(sub))
    log["store_structures_enveda180"] = int(sub.official_key.nunique())
    ok = (flags["usable"] & sub["adduct_used"].notna().to_numpy() & (npk[m] >= 3) & np.isfinite(sub["precursor_mz"].to_numpy(dtype=float)))
    ok &= sub["adduct_used"].isin(strata_adducts).to_numpy()
    dup = sub["peak_hash"].isin(train["peak_hash"]).to_numpy()
    log["spectra_dropped_duplicate_of_train_spectrum"] = int((ok & dup).sum())
    ok &= ~dup
    sub["query_ok"] = ok
    sub["neutral"] = flags["neutral"]
    twins = BS.twin_components(meta[["official_key", "shipped_key14"]])
    train_twin_comps = {twins[k] for k in all_train if k in twins}
    keys = sub.groupby("official_key").agg(shipped=("shipped_key14", "first"), any_ok=("query_ok", "any")).reset_index()
    excl: dict = {}

    def note(name, mask):
        excl[name] = int(mask.sum())

    in_train = keys.official_key.isin(train["official"]) | keys.shipped.isin(all_train) | keys.official_key.map(lambda k: twins.get(k) in train_twin_comps if k in twins else False)
    note("in_train_or_train_twin", in_train)
    keys = keys[~in_train]
    in_proxy = keys.official_key.isin(proxy_truth)
    note("proxy_truth_NPX_CAT2_ABS", in_proxy)
    keys = keys[~in_proxy]
    note("no_eligible_spectrum", ~keys.any_ok)
    keys = keys[keys.any_ok]
    st = pd.read_parquet(Path(paths.HARNESS) / "structures.parquet")
    st = st[st.key.isin(keys.official_key)].copy()
    excl["no_structure_row"] = int(len(keys) - len(st))
    inrange = st.mass.between(*QUERY_MASS)
    note("mass_outside_query_range", ~inrange)
    st = st[inrange]
    okp = sub[sub.query_ok & sub.official_key.isin(st.key)]
    D14_IN = BS.D14_IN
    pm = np.sort(np.concatenate([
        np.load(D14_IN / "coconut-casmi26-candidates/coco_mass.npy").astype(float),
        np.load(D14_IN / "chebi-lipidmaps-casmi26/bio_mass.npy").astype(float),
        pd.read_parquet(D14_IN / "casmi26-v2-pool/train_structs.parquet", columns=["mass"]).mass.to_numpy(dtype=float)]))
    nm = pd.Series([neutral_from_mz(x, a) for x, a in zip(okp.precursor_mz, okp.adduct_used)], index=okp.index)
    target = nm.groupby(okp.official_key).median()
    lo_i = np.searchsorted(pm, target.to_numpy() * (1 - 20e-6), "left")
    hi_i = np.searchsorted(pm, target.to_numpy() * (1 + 20e-6), "right")
    has_pool = pd.Series(hi_i > lo_i, index=target.index)
    pool_ok = st.key.map(has_pool).fillna(False).astype(bool)
    note("empty_engine2_pool_window", ~pool_ok)
    st = st[pool_ok].reset_index(drop=True)
    okp = okp[okp.official_key.isin(st.key)]
    ads = okp.groupby("official_key").adduct_used.agg(set)
    st["adduct_group"] = st.key.map(ads).map(lambda a: "core" if a & set(CORE) else ("waterloss_only" if a <= set(WATER) else "v7_other"))
    avail = st.adduct_group.value_counts().to_dict()
    log["exclusions"] = excl
    log["eligible"] = {"n": int(len(st)), "by_adduct_group": avail}
    q = quotas(avail, MAX_N)
    log["quotas"] = q
    st["rank_hash"] = [h32(f"nit-v1:{SEED}:{k}") for k in st.key]
    sel = pd.concat([st[st.adduct_group == g].sort_values("rank_hash").head(q[g]) for g in MIX]).sort_values("key").reset_index(drop=True)

    # ---- ids ---------------------------------------------------------------------------------------------------------
    taken = set(pd.read_parquet(VISIBLE / "test.parquet", columns=["molecule_id"]).molecule_id)
    for px in ("npx", "cat2abs"):
        taken |= set(pd.read_parquet(D27 / px / "test.parquet", columns=["molecule_id"]).molecule_id)
    ids = {}
    for k in sel.key:
        mid = "m_" + hashlib.sha256(f"nit-v1:{SEED}:{k}".encode()).hexdigest()[:6]
        if mid in taken or mid in ids.values():
            raise RuntimeError(f"molecule id collision {mid}")
        ids[k] = mid
    sel["molecule_id"] = sel.key.map(ids)

    # ---- spectrum draws (tier-ordered; visible mean; at most 6) ---------------------------------------------------------
    by_key = {k: g for k, g in okp[okp.official_key.isin(sel.key)].groupby("official_key")}
    tier_of = {a: (0 if a in CORE else (1 if a in BS.VISIBLE_TEST_ADDUCTS else 2)) for a in BS.HOST_TEN}

    def draw_all(mean):
        ks, pk = count_distribution(mean)
        res = []
        for k in sel.key:
            g = by_key[k]
            rng = np.random.default_rng(h32(f"nit-v1:{SEED}:draw:{k}"))
            n = int(min(rng.choice(ks, p=pk), len(g), MAX_SPECTRA))
            tiers = np.array([tier_of.get(a, 2) for a in g.adduct_used])
            order = np.lexsort((rng.random(len(g)), tiers))
            res.append(g.iloc[np.sort(order[:n])])
        return res

    lo, hi = MEAN_SPECTRA, 8.0
    for _ in range(14):
        mid_mean = (lo + hi) / 2
        realised = float(np.mean([len(d) for d in draw_all(mid_mean)]))
        lo, hi = (mid_mean, hi) if realised < MEAN_SPECTRA else (lo, mid_mean)
    drawn = pd.concat(draw_all((lo + hi) / 2))
    log["draw_requested_mean"] = (lo + hi) / 2
    wanted = set(drawn.spec_id)
    raw = []
    for f in sorted(Path(paths.SPECTRA).glob("e180z_0*.parquet")):
        t = pq.read_table(f, columns=["spec_id", "mz", "inten", "ce_ev", "ce_units", "instrument_class", "precursor_mz"]).to_pandas()
        raw.append(t[t.spec_id.isin(wanted)])
    raw = pd.concat(raw).set_index("spec_id")
    if len(raw) != len(wanted):
        raise RuntimeError(f"raw spectra missing: {len(wanted) - len(raw)}")
    vis_sids = set(pd.read_parquet(VISIBLE / "test.parquet", columns=["spectrum_id"]).spectrum_id)
    rows = []
    for r in drawn.itertuples(index=False):
        s = raw.loc[r.spec_id]
        ce = [float(x) for x in s.ce_ev] if s.ce_ev is not None else []
        neg = int(r.polarity) < 0
        orig = ",".join((("-" if neg else "") + (str(int(c)) if float(c).is_integer() else str(c))) for c in ce)
        sid = "s_" + hashlib.sha256(f"nit-v1:{SEED}:{r.spec_id}".encode()).hexdigest()[:8]
        if sid in vis_sids:
            raise RuntimeError("spectrum id collision with the visible test")
        rows.append({"molecule_id": ids[r.official_key], "spectrum_id": sid,
                     "ms2_mzs": np.asarray(s.mz, dtype=np.float64).tolist(),
                     "ms2_normalized_intensities": (np.asarray(s.inten, dtype=np.float64) / float(np.max(s.inten))).tolist(),
                     "base_peak_intensity": float("nan"), "adduct": r.adduct_used, "ionization_mode": "negative" if neg else "positive",
                     "instrument_type": str(s.instrument_class), "precursor_mz": float(s.precursor_mz), "collision_energy_orig": orig,
                     "collision_energy_ev": sorted(ce), "collision_energy_orig_units": str(s.ce_units) if s.ce_units else "eV", "_spec_id": r.spec_id})
    test = pd.DataFrame(rows)
    test["_o1"] = test.molecule_id.map(lambda x: h32(f"nit-v1:{SEED}:order:{x}"))
    test["_o2"] = test.spectrum_id.map(lambda x: h32(f"nit-v1:{SEED}:sorder:{x}"))
    test = test.sort_values(["_o1", "_o2"]).reset_index(drop=True)
    labels_spec = test[["molecule_id", "spectrum_id", "_spec_id"]].rename(columns={"_spec_id": "store_spec_id"})
    test = test.drop(columns=["_spec_id", "_o1", "_o2"])
    vcols = list(pd.read_parquet(VISIBLE / "test.parquet").columns)
    if list(test.columns) != vcols:
        raise RuntimeError(f"column mismatch {list(test.columns)} vs {vcols}")
    test.to_parquet(out / "test.parquet", index=False)
    mol_order = list(dict.fromkeys(test.molecule_id))
    vs = pd.read_csv(VISIBLE / "sample_submission.csv")
    pd.DataFrame({"molecule_id": mol_order, "smiles": [vs.smiles.iloc[0]] * len(mol_order)}).to_csv(out / "sample_submission.csv", index=False)
    sel["n_spectra"] = sel.molecule_id.map(test.groupby("molecule_id").size())
    realised_group = sel.molecule_id.map(test.groupby("molecule_id").adduct.agg(set)).map(
        lambda a: "core" if a & set(CORE) else ("waterloss_only" if a <= set(WATER) else "v7_other"))
    sel["adduct_group_drawn"] = realised_group
    labels = sel[["molecule_id", "key", "smiles", "formula", "mass"]].rename(columns={"key": "truth_key", "smiles": "truth_smiles"})
    labels.to_parquet(out / "labels.parquet", index=False)
    labels_spec.to_parquet(out / "labels_spectra.parquet", index=False)
    scols = [c for c in ["molecule_id", "adduct_group", "adduct_group_drawn", "n_spectra", "np_like", "np_likeness", "in_coconut_2026", "in_pubchem", "scaffold"] if c in sel.columns]
    strata = sel[scols].copy()
    strata["set"] = "NIT"
    strata["truth_key"] = sel.key.values
    strata["cluster"] = sel.key.values
    strata.to_parquet(out / "strata.parquet", index=False)
    recomputed = BS.keys_of(labels.truth_smiles)
    bad = int(sum(a != b for a, b in zip(recomputed, labels.truth_key)))
    if bad:
        raise RuntimeError(f"{bad} truth keys do not recompute")
    # leakage checks (the PLAN's): no NIT truth in train or the proxies; no NIT spectrum equal to a train spectrum
    tp = pq.read_table(paths.TRAIN_PARQUET, columns=["inchikey14"]).to_pandas()
    log["leakage"] = {"truth_in_train_official": int(labels.truth_key.isin(train["official"]).sum()), "truth_in_train_shipped": int(labels.truth_key.isin(set(tp.inchikey14)).sum()),
                      "truth_in_proxies": int(labels.truth_key.isin(proxy_truth).sum()), "spectra_equal_to_a_train_spectrum": int(drawn.peak_hash.isin(train["peak_hash"]).sum()),
                      "identity_recheck_mismatches": bad}
    log["selected"] = {"n": int(len(sel)), "by_adduct_group": sel.adduct_group.value_counts().to_dict(), "by_adduct_group_drawn": realised_group.value_counts().to_dict(),
                       "spectra": int(len(test)), "spectra_per_molecule": {"mean": float(sel.n_spectra.mean()), "max": int(sel.n_spectra.max())},
                       "adduct_mix_spectra": test.adduct.value_counts().to_dict(), "polarity_spectra": test.ionization_mode.value_counts().to_dict(),
                       "instrument_mix": test.instrument_type.value_counts().to_dict(),
                       "mass_range": [float(sel.mass.min()), float(sel.mass.max())], "mass_quartiles": [float(x) for x in sel.mass.quantile([.25, .5, .75])],
                       "np_like_share": float(sel.np_like.mean()) if "np_like" in sel else None,
                       "in_pubchem_share": float(sel.in_pubchem.fillna(False).mean()) if "in_pubchem" in sel else None,
                       "in_coconut_2026_share": float(sel.in_coconut_2026.fillna(False).mean()) if "in_coconut_2026" in sel else None}
    log["gate_status"] = "in the gates (>= 150 structures)" if len(sel) >= 150 else "reported only (< 150 structures; weight to nobody, PLAN 3.1)"
    log["files"] = {n: {"bytes": (out / n).stat().st_size, "sha256": sha256_file(out / n)} for n in ("test.parquet", "sample_submission.csv", "labels.parquet", "labels_spectra.parquet", "strata.parquet")}
    log["rdkit"] = identity.EXPECTED_RDKIT
    (out / "manifest.json").write_text(json.dumps(log, indent=2, sort_keys=True, default=str) + "\n")
    receipt.write_text(json.dumps(log, indent=2, sort_keys=True, default=str) + "\n")      # label-free: counts, mixes, hashes
    return log


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--receipt", type=Path, required=True)
    a = ap.parse_args()
    log = build(a.out, a.receipt)
    print(json.dumps({k: v for k, v in log.items() if k != "files"}, indent=1, default=str))


if __name__ == "__main__":
    main()
