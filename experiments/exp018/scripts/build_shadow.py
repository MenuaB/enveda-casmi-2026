"""EXP018 A1: build SHADOW v1, a leak-free hidden-like test (labels kept in a separate file).

Run with the EXP015 venv (RDKit 2026.03.3) from the repo root:
    PYTHONPATH=. $VENV/bin/python experiments/exp018/scripts/build_shadow.py

Outputs under $D18/shadow_v1/: test.parquet, sample_submission.csv, labels.parquet (never read by any
pipeline), strata.parquet, manifest.json. Small receipts are copied to experiments/exp018/manifests/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from casmi_harness import identity, paths
from casmi_harness.adducts import neutral_from_mz, parse
from casmi_harness.counts import count_distribution
from casmi_harness.design import QUERY_MASS, h32
from casmi_harness.packed import Packed
from casmi_harness.spectra_flags import spectrum_flags

D18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018")
D14_COMP = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/inputs/full/competition")
D14_IN = D14_COMP.parent
D16 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016")
EXT = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2")
SEED = 18
MAX_N = 1200  # take every eligible molecule up to this size; beyond it thin by priority (NP-like, Mirror-clean, hash)
MEAN_SPECTRA = 3.0325  # visible test.parquet: 1213 spectra / 400 molecules
SPECTRA_SOURCES = ("enveda180_zenodo", "massbank_2026.03")
# The host's ten test adducts (docs/NOTEBOOK_SURVEY_20261006.md c11, official facts quoted by several notebooks; the three
# water-loss types appear only in the hidden set). EXP015's TEST_LIKE guess differed: it had [M]+ and [M+C2H4O2-H]- instead of
# [M-2H2O+H]+ and [M-H2O-H]-, so the harness flags those two as in-source fragments. Here they are test adducts.
# Spectra are drawn in tiers (tier 0 = [M+H]+/[M-H]-, tier 1 = the other adducts the visible test shows, tier 2 = the
# three water-loss adducts) and `adduct_group` is a stratum: core / v7_other / waterloss_only.
HOST_TEN = ("[M+H]+", "[M+NH4]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M+Na]+", "[M+K]+", "[M-H]-", "[M-H2O-H]-", "[M+CH2O2-H]-", "[M+Cl]-")
VISIBLE_TEST_ADDUCTS = ("[M+H]+", "[M-H]-", "[M+Na]+", "[M+CH2O2-H]-", "[M+NH4]+", "[M+Cl]-", "[M+K]+")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _key_of(smiles: str):
    return identity.official_key(smiles)


def keys_of(smiles_list, procs=8):
    with Pool(procs) as pool:
        return pool.map(_key_of, list(smiles_list), chunksize=256)


def plain_key14(smiles: str):
    """InChIKey14 of the stereo-stripped molecule without tautomer canonicalisation (the pool's likely convention)."""
    from rdkit import Chem
    s = identity.strip_stereo_smiles(smiles)
    mol = Chem.MolFromSmiles(s) if s else None
    return Chem.MolToInchiKey(mol)[:14] if mol is not None else None


def load_train_key_sets() -> dict:
    """Every identity the engines, the library or the pool could know as 'train', under every key convention we have."""
    official, shipped, peak_hashes = set(), set(), set()
    for f in sorted(Path(paths.SPECTRA).glob("train_*.parquet")):
        t = pq.read_table(f, columns=["official_key", "shipped_key14", "peak_hash"]).to_pandas()
        official.update(t.official_key.dropna().unique())
        shipped.update(t.shipped_key14.dropna().unique())
        peak_hashes.update(t.peak_hash.dropna().unique())
    tp = pq.read_table(paths.TRAIN_PARQUET, columns=["inchikey14"]).to_pandas()
    shipped.update(tp.inchikey14.dropna().unique())
    pool = pd.read_parquet(D14_IN / "casmi26-v2-pool/train_structs.parquet", columns=["key", "rawkey", "inchikey14"])
    pool_train = set(pool.key.dropna()) | set(pool.rawkey.dropna()) | set(pool.inchikey14.dropna())
    return {"official": official, "shipped": shipped, "pool_train": pool_train, "peak_hash": peak_hashes}


def twin_components(meta: pd.DataFrame) -> dict:
    from casmi_harness.design import key_twins
    return key_twins(meta)


def build(out: Path, receipts: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    receipts.mkdir(parents=True, exist_ok=True)
    log = {"seed": SEED, "max_n": MAX_N, "mean_spectra_target": MEAN_SPECTRA, "visible_test_adducts": list(VISIBLE_TEST_ADDUCTS)}
    identity.require_official_rdkit()

    # ---- the identity universe that counts as 'train' ------------------------------------------------------
    train = load_train_key_sets()
    log["train_key_counts"] = {k: len(v) for k, v in train.items()}
    all_train_keys = train["official"] | train["shipped"] | train["pool_train"]

    # ---- candidate spectra from the two sources ------------------------------------------------------------
    P = Packed()
    meta = P.meta
    npk = P.off[1:] - P.off[:-1]
    src_mask = meta["source"].isin(SPECTRA_SOURCES).to_numpy()
    sub = meta[src_mask].reset_index(drop=True)
    flags = spectrum_flags(sub, npk[src_mask])
    host_sig = {parse(h): h for h in HOST_TEN}

    def host_name(a):
        p = parse(a) if isinstance(a, str) else None
        if p is None:
            return None
        for q, h in host_sig.items():
            if p[0] == q[0] and p[2] == q[2] and abs(p[1] - q[1]) < 1e-6:
                return h
        return None

    sub["adduct_used"] = [host_name(a) for a in flags["adduct"]]  # canonical host name; [M-H4O2+H]+ -> [M-2H2O+H]+
    # usable (official key, parseable adduct, no conflict) AND one of the host's ten AND >= 3 peaks. The harness's ISF flag is
    # waived: it was set only because EXP015's guessed TEST_LIKE list lacked two of the host's adducts.
    log["spectra_dropped_nan_precursor"] = int((flags["usable"] & sub["adduct_used"].notna().to_numpy() & (npk[src_mask] >= 3)
                                                 & ~np.isfinite(sub["precursor_mz"].to_numpy(dtype=float))).sum())
    sub["query_ok"] = (flags["usable"] & sub["adduct_used"].notna().to_numpy() & (npk[src_mask] >= 3)
                       & np.isfinite(sub["precursor_mz"].to_numpy(dtype=float)))  # a NaN precursor has no neutral mass: engine 2 skips the molecule
    dup_train_spectrum = sub["peak_hash"].isin(train["peak_hash"]).to_numpy()
    nontrain_key = ~sub["official_key"].isin(train["official"]).to_numpy()
    log["spectra_of_nontrain_structures_dropped_for_duplicating_a_train_spectrum"] = int((sub["query_ok"] & dup_train_spectrum & nontrain_key).sum())
    sub["query_ok"] &= ~dup_train_spectrum
    sub["neutral"] = flags["neutral"]
    sub["packed_row"] = np.flatnonzero(src_mask)
    twins = twin_components(meta[["official_key", "shipped_key14"]])
    train_twin_comps = {twins[k] for k in all_train_keys if k in twins}
    log["spectra_rows_two_sources"] = int(len(sub))
    log["spectra_query_ok"] = int(sub.query_ok.sum())

    def reasons(row_key, shipped14):
        out_r = []
        if row_key in train["official"]:
            out_r.append("official_key_in_train")
        if shipped14 in all_train_keys:
            out_r.append("shipped_key_in_train")
        tw = twins.get(row_key)
        if tw is not None and tw in train_twin_comps:
            out_r.append("twin_in_train")
        return out_r

    keyinfo = sub.groupby("official_key").agg(shipped=("shipped_key14", "first")).reset_index()
    keyinfo["excl"] = [reasons(k, s) for k, s in zip(keyinfo.official_key, keyinfo.shipped)]
    excl_counts: dict = {}
    for r in keyinfo.excl:
        for x in r:
            excl_counts[x] = excl_counts.get(x, 0) + 1
    log["excluded_by_train_identity"] = excl_counts
    keyinfo = keyinfo[keyinfo.excl.map(len) == 0]

    # ---- structures table (official keys, NP-likeness, scaffold, flags) ---------------------------------------
    st = pd.read_parquet(Path(paths.HARNESS) / "structures.parquet")
    st = st[st.key.isin(keyinfo.official_key)].copy()
    st = st[st.mass.between(*QUERY_MASS)]
    ok_spectra = sub[sub.query_ok & sub.official_key.isin(st.key)]
    keys_with_spectra = set(ok_spectra.official_key)
    st = st[st.key.isin(keys_with_spectra)].reset_index(drop=True)
    # ---- processable by the champion pipeline: engine 2 skips (and the notebook then fails closed on) a molecule with no pool
    # structure within its fallback window (+-30 ppm of the median neutral mass; 10 ppm first). The hidden test evidently has none, so
    # SHADOW must not either. Pool masses = COCONUT + ChEBI/LipidMaps + train structures (engine 2's pool); margin: +-20 ppm.
    pm = np.sort(np.concatenate([
        np.load(D14_IN / "coconut-casmi26-candidates/coco_mass.npy").astype(float),
        np.load(D14_IN / "chebi-lipidmaps-casmi26/bio_mass.npy").astype(float),
        pd.read_parquet(D14_IN / "casmi26-v2-pool/train_structs.parquet", columns=["mass"]).mass.to_numpy(dtype=float)]))
    ok_sp = ok_spectra[ok_spectra.official_key.isin(st.key)]
    nm = pd.Series([neutral_from_mz(m, a) for m, a in zip(ok_sp.precursor_mz, ok_sp.adduct_used)], index=ok_sp.index)
    target = nm.groupby(ok_sp.official_key).median()
    lo_i = np.searchsorted(pm, target.to_numpy() * (1 - 20e-6), "left")
    hi_i = np.searchsorted(pm, target.to_numpy() * (1 + 20e-6), "right")
    has_pool = pd.Series(hi_i > lo_i, index=target.index)
    dropped_pool = st[~st.key.isin(has_pool[has_pool].index)]
    log["dropped_empty_pool_window"] = {"n": int(len(dropped_pool)), "by_source": dropped_pool.assign(src=np.where(dropped_pool.key.isin(set(sub[sub.source == "enveda180_zenodo"].official_key)), "zenodo", "massbank")).src.value_counts().to_dict()}
    st = st[st.key.isin(has_pool[has_pool].index)].reset_index(drop=True)
    ok_spectra = ok_spectra[ok_spectra.official_key.isin(st.key)]
    st["source"] = np.where(st.key.isin(set(sub[sub.source == "enveda180_zenodo"].official_key)), "zenodo_timstof", "massbank")
    log["eligible_before_msg"] = {"n": int(len(st)), "by_source": st.source.value_counts().to_dict(),
                                  "np_like": int(st.np_like.sum())}

    # ---- engine training manifests we can see: MassSpecGym (GLACIER/ICEBERG), Mirror subset --------------------
    msg = pd.read_csv(EXT / "massspecgym/MassSpecGym.tsv", sep="\t", usecols=["smiles", "fold"])
    msg_smiles = msg.smiles.drop_duplicates().tolist()
    msg_keys = {k for k in keys_of(msg_smiles) if k}
    msg_hit = st.key.isin(msg_keys)
    log["massspecgym"] = {"unique_smiles": len(msg_smiles), "official_keys": len(msg_keys), "overlap_with_eligible": int(msg_hit.sum())}
    st["msg_seen"] = msg_hit
    mirror_keys = set(pd.read_parquet(D16 / "arm_a/subset.parquet", columns=["key"]).key)
    st["mirror_seen"] = st.key.isin(mirror_keys)
    log["mirror_subset"] = {"keys": len(mirror_keys), "overlap_with_eligible": int(st.mirror_seen.sum())}
    st = st[~st.msg_seen].reset_index(drop=True)  # forward models saw these structures: not leak-free for any system

    # ---- strata: where the truth lives in the pipeline's own candidate sources ------------------------------
    pool_meta = pd.read_parquet(D14_IN / "casmi26-v2-pool/pool_meta.parquet", columns=["key", "src"])
    pool_nontrain = set(pool_meta.key[pool_meta.src.isin([2, 3])])
    import pickle
    coco = pickle.load(open(D14_IN / "coconut-casmi26-candidates/coco_meta.pkl", "rb"))
    bio = pickle.load(open(D14_IN / "chebi-lipidmaps-casmi26/bio_meta.pkl", "rb"))
    bio_keys = set(bio["keys"]) if isinstance(bio, dict) and "keys" in bio else set()
    pipeline_pool_keys = pool_nontrain | set(coco["keys"]) | bio_keys
    plain = [plain_key14(s) for s in st.smiles]
    st["plain_key14"] = plain
    st["in_pipeline_pool"] = [(k in pipeline_pool_keys) or (p in pipeline_pool_keys) for k, p in zip(st.key, st.plain_key14)]
    st["in_pipeline_train_pool"] = [(k in train["pool_train"]) or (p in train["pool_train"]) for k, p in zip(st.key, st.plain_key14)]
    if st.in_pipeline_train_pool.any():
        raise RuntimeError(f"{int(st.in_pipeline_train_pool.sum())} SHADOW candidates are in the train pool under a plain key")
    st["stratum_truth"] = np.where(st.in_pipeline_pool, "pool_coconut",
                                   np.where(st.in_pubchem.fillna(False), "pubchem_only", "absent"))
    log["strata_before_selection"] = st.stratum_truth.value_counts().to_dict()
    log["pool_vs_universe_coconut_2026"] = {
        "pipeline_pool_and_universe_coconut": int((st.in_pipeline_pool & st.in_coconut_2026).sum()),
        "pipeline_pool_only": int((st.in_pipeline_pool & ~st.in_coconut_2026).sum()),
        "universe_coconut_only": int((~st.in_pipeline_pool & st.in_coconut_2026).sum()),
    }

    # ---- selection: every eligible molecule up to MAX_N, else all NP-like, then all Mirror-clean, then visible-test-adduct first --
    st["rank_hash"] = [h32(f"{SEED}:{k}") for k in st.key]
    v7_keys = set(ok_spectra[ok_spectra.adduct_used.isin(VISIBLE_TEST_ADDUCTS)].official_key)
    st["has_visible_adduct"] = st.key.isin(v7_keys)
    if len(st) <= MAX_N:
        sel = st.sort_values("key").reset_index(drop=True)
        fill = st.iloc[0:0]
    else:
        chosen = st[st.np_like | ~st.mirror_seen]
        if len(chosen) > MAX_N:
            keep_np = chosen[chosen.np_like]
            chosen = pd.concat([keep_np, chosen[~chosen.np_like].sort_values("rank_hash").head(max(0, MAX_N - len(keep_np)))])
        rest = st[~st.key.isin(chosen.key)]
        fill = rest.assign(_o=~rest.has_visible_adduct).sort_values(["_o", "rank_hash"]).head(max(0, MAX_N - len(chosen))).drop(columns="_o")
        sel = pd.concat([chosen, fill]).sort_values("key").reset_index(drop=True)
    log["selection"] = {"n": int(len(sel)), "np_like": int(sel.np_like.sum()), "mirror_clean": int((~sel.mirror_seen).sum()),
                        "mirror_seen": int(sel.mirror_seen.sum()), "fill_added": int(len(fill)),
                        "np_like_share": float(sel.np_like.mean())}

    # ---- molecule ids, spectra draws --------------------------------------------------------------------------
    visible = pd.read_parquet(D14_COMP / "test.parquet", columns=["molecule_id", "spectrum_id", "adduct"])
    vis_ids, vis_sids = set(visible.molecule_id), set(visible.spectrum_id)
    share = visible.adduct.value_counts(normalize=True).to_dict()
    ids = {}
    for k in sel.key:
        digest = hashlib.sha256(f"shadow-v1:{SEED}:{k}".encode()).hexdigest()
        mid = "m_" + digest[:6]
        if mid in vis_ids or mid in ids.values():
            raise RuntimeError(f"molecule id collision {mid}")
        ids[k] = mid
    sel["molecule_id"] = sel.key.map(ids)

    pool_sp = ok_spectra[ok_spectra.official_key.isin(sel.key)].copy()
    by_key = {k: g for k, g in pool_sp.groupby("official_key")}

    tier_of = {a: (0 if a in ("[M+H]+", "[M-H]-") else (1 if a in VISIBLE_TEST_ADDUCTS else 2)) for a in HOST_TEN}

    def draw_all(target_mean):
        ks, pk = count_distribution(target_mean)
        out_draws = []
        for k in sel.key:
            g = by_key[k]
            rng = np.random.default_rng(h32(f"{SEED}:draw:{k}"))
            n = int(min(rng.choice(ks, p=pk), len(g)))
            tiers = np.array([tier_of.get(a, 2) for a in g.adduct_used])
            # tier-ordered draw: all tier-0 spectra before tier-1 before tier-2, random within a tier
            order = np.lexsort((rng.random(len(g)), tiers))
            out_draws.append(g.iloc[np.sort(order[:n])])
        return out_draws

    # capping at the available spectra lowers the realised mean: bisect the requested mean so the realised mean matches the test
    lo, hi = MEAN_SPECTRA, 8.0
    for _ in range(14):
        mid_mean = (lo + hi) / 2
        realised = float(np.mean([len(d) for d in draw_all(mid_mean)]))
        lo, hi = (mid_mean, hi) if realised < MEAN_SPECTRA else (lo, mid_mean)
    draws = draw_all((lo + hi) / 2)
    log["draw_requested_mean"] = (lo + hi) / 2
    drawn = pd.concat(draws)
    # raw spectra from the store parquet shards
    wanted = set(drawn.spec_id)
    raw = []
    for f in sorted(Path(paths.SPECTRA).glob("e180z_0*.parquet")) + [Path(paths.SPECTRA) / "massbank.parquet"]:
        t = pq.read_table(f, columns=["spec_id", "mz", "inten", "ce_ev", "ce_units", "instrument_class", "precursor_mz"]).to_pandas()
        raw.append(t[t.spec_id.isin(wanted)])
    raw = pd.concat(raw).set_index("spec_id")
    if len(raw) != len(wanted):
        raise RuntimeError(f"raw spectra missing: {len(wanted) - len(raw)}")

    rows = []
    for r in drawn.itertuples(index=False):
        s = raw.loc[r.spec_id]
        ce = [float(x) for x in s.ce_ev] if s.ce_ev is not None else []
        neg = int(r.polarity) < 0
        orig = ",".join((("-" if neg else "") + (str(int(c)) if float(c).is_integer() else str(c))) for c in ce)
        sid = "s_" + hashlib.sha256(f"shadow-v1:{SEED}:{r.spec_id}".encode()).hexdigest()[:8]
        if sid in vis_sids:
            raise RuntimeError("spectrum id collision with visible test")
        rows.append({
            "molecule_id": ids[r.official_key], "spectrum_id": sid,
            "ms2_mzs": np.asarray(s.mz, dtype=np.float64).tolist(),
            "ms2_normalized_intensities": (np.asarray(s.inten, dtype=np.float64) / float(np.max(s.inten))).tolist(),
            "base_peak_intensity": float("nan"),  # not recoverable from the store; no pipeline stage reads it
            "adduct": r.adduct_used, "ionization_mode": "negative" if neg else "positive",
            "instrument_type": str(s.instrument_class), "precursor_mz": float(s.precursor_mz),
            "collision_energy_orig": orig, "collision_energy_ev": sorted(ce),
            "collision_energy_orig_units": str(s.ce_units) if s.ce_units else "eV",
            "_spec_id": r.spec_id,
        })
    test = pd.DataFrame(rows)
    # molecule order and spectra order are shuffled by a hash so the file order carries no label information
    test["_o1"] = test.molecule_id.map(lambda m: h32(f"{SEED}:order:{m}"))
    test["_o2"] = test.spectrum_id.map(lambda m: h32(f"{SEED}:sorder:{m}"))
    test = test.sort_values(["_o1", "_o2"]).reset_index(drop=True)
    labels_spec = test[["molecule_id", "spectrum_id", "_spec_id"]].rename(columns={"_spec_id": "store_spec_id"})
    test = test.drop(columns=["_spec_id", "_o1", "_o2"])
    visible_cols = list(pd.read_parquet(D14_COMP / "test.parquet").columns)
    if list(test.columns) != visible_cols:
        raise RuntimeError(f"column mismatch: {list(test.columns)} vs {visible_cols}")
    test_path = out / "test.parquet"
    test.to_parquet(test_path, index=False)

    mol_order = list(dict.fromkeys(test.molecule_id))
    sample = pd.DataFrame({"molecule_id": mol_order, "smiles": ["CCO;" * 24 + "CCO"] * len(mol_order)})
    visible_sample = pd.read_csv(D14_COMP / "sample_submission.csv")
    if sample.smiles.iloc[0] != visible_sample.smiles.iloc[0]:
        raise RuntimeError("sample_submission placeholder differs from the visible one")
    sample.to_csv(out / "sample_submission.csv", index=False)

    # ---- polarity, strata table, scaffold halves -------------------------------------------------------------------
    pol = test.groupby("molecule_id").ionization_mode.agg(lambda x: "both" if len(set(x)) > 1 else x.iloc[0])
    sel["polarity_stratum"] = sel.molecule_id.map(pol)
    sel["n_spectra"] = sel.molecule_id.map(test.groupby("molecule_id").size())
    ad = test.groupby("molecule_id").adduct.agg(set)
    sel["adduct_group"] = sel.molecule_id.map(ad).map(
        lambda a: "core" if a & {"[M+H]+", "[M-H]-"} else ("v7_other" if a & set(VISIBLE_TEST_ADDUCTS) else "waterloss_only"))
    sel["np_db_member"] = sel[["in_coconut_2026", "in_lotus_2022", "in_npatlas"]].fillna(False).any(axis=1)
    sel["half"] = assign_halves(sel, twins)
    log["realised_spectra_per_molecule"] = {"mean": float(sel.n_spectra.mean()), "min": int(sel.n_spectra.min()),
                                            "max": int(sel.n_spectra.max()), "test_visible_mean": 3.0325}
    log["adduct_mix_shadow"] = test.adduct.value_counts(normalize=True).round(4).to_dict()
    log["adduct_mix_visible_test"] = {k: round(v, 4) for k, v in share.items()}
    log["instrument_mix_spectra"] = test.instrument_type.value_counts().to_dict()
    log["ce_orig_mix_visible_vs_shadow"] = {"shadow": test.collision_energy_orig.value_counts(normalize=True).head(8).round(4).to_dict()}
    log["adduct_group_mix"] = sel.adduct_group.value_counts().to_dict()
    log["polarity_mix_molecules"] = sel.polarity_stratum.value_counts().to_dict()
    log["polarity_mix_spectra"] = test.ionization_mode.value_counts().to_dict()
    log["source_mix"] = sel.source.value_counts().to_dict()
    log["strata_selected"] = sel.stratum_truth.value_counts().to_dict()
    log["halves"] = {h: {"n": int((sel.half == h).sum()), "mirror_clean": int(((sel.half == h) & ~sel.mirror_seen).sum()),
                         "np_like": int(((sel.half == h) & sel.np_like).sum())} for h in ("S1", "S2")}

    # ---- labels (separate; never read by a pipeline) and strata -------------------------------------------------------
    label_cols = ["molecule_id", "key", "smiles", "formula", "mass"]
    labels = sel[label_cols].rename(columns={"key": "truth_key", "smiles": "truth_smiles"})
    labels.to_parquet(out / "labels.parquet", index=False)
    labels_spec.to_parquet(out / "labels_spectra.parquet", index=False)
    strata_cols = ["molecule_id", "source", "np_like", "np_db_member", "np_likeness", "stratum_truth", "polarity_stratum",
                   "mirror_seen", "adduct_group", "half", "n_spectra", "in_coconut_2026", "in_pubchem", "in_pipeline_pool", "scaffold"]
    sel[strata_cols].to_parquet(out / "strata.parquet", index=False)
    (out / "twin_map.json").write_text(json.dumps({ids[k]: str(twins.get(k, "")) for k in sel.key}, sort_keys=True))

    # ---- identity self-check: the stored truth key recomputes from the truth smiles ---------------------------------------
    recomputed = keys_of(labels.truth_smiles)
    bad = int(sum(a != b for a, b in zip(recomputed, labels.truth_key)))
    if bad:
        raise RuntimeError(f"{bad} truth keys do not recompute from their SMILES")
    log["identity_recheck_mismatches"] = bad
    log["files"] = {n: {"bytes": (out / n).stat().st_size, "sha256": sha256_file(out / n)}
                    for n in ("test.parquet", "sample_submission.csv", "labels.parquet", "labels_spectra.parquet", "strata.parquet", "twin_map.json")}
    log["train_set_peak_hash_overlap"] = int(sum(h in train["peak_hash"] for h in pool_sp.peak_hash.dropna()))
    log["rdkit"] = identity.EXPECTED_RDKIT
    (out / "manifest.json").write_text(json.dumps(log, indent=2, sort_keys=True, default=str) + "\n")
    # label-free receipts for git
    keep = {k: v for k, v in log.items() if k != "files"}
    keep["files"] = {n: {"sha256": v["sha256"], "bytes": v["bytes"]} for n, v in log["files"].items() if n in ("test.parquet", "sample_submission.csv", "labels.parquet")}
    (receipts / "shadow_v1_build.json").write_text(json.dumps(keep, indent=2, sort_keys=True, default=str) + "\n")
    return log


def assign_halves(sel: pd.DataFrame, twins: dict) -> pd.Series:
    """S1/S2 by generic Murcko scaffold (plus key twins), size-balanced on total and on Mirror-clean counts."""
    parent: dict = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for k, sc in zip(sel.key, sel.scaffold):
        union(k, "scaf:" + sc if isinstance(sc, str) and sc else "acyc:" + k)
        if k in twins:
            union(k, "twin:" + str(twins[k]))
    comp = sel.key.map(find)
    size = sel.groupby(comp).size()
    clean = sel[~sel.mirror_seen].groupby(comp[~sel.mirror_seen]).size().reindex(size.index).fillna(0)
    order = sorted(size.index, key=lambda c: (-size[c], h32(str(c))))
    load = {"S1": [0, 0], "S2": [0, 0]}
    which = {}
    for c in order:
        cost_total, cost_clean = load["S1"][0] - load["S2"][0], load["S1"][1] - load["S2"][1]
        half = "S1" if (cost_total + cost_clean) <= 0 else "S2"
        which[c] = half
        load[half][0] += int(size[c])
        load[half][1] += int(clean[c])
    return comp.map(which)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=D18 / "shadow_v1")
    p.add_argument("--receipts", type=Path, default=Path("experiments/exp018/manifests"))
    a = p.parse_args()
    log = build(a.out, a.receipts)
    print(json.dumps({k: v for k, v in log.items() if k != "files"}, indent=2, sort_keys=True, default=str))


if __name__ == "__main__":
    sys.exit(main())
