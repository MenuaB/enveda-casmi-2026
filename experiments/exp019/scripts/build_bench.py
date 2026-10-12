"""EXP019 A1: build BENCH v1, a four-stratum (LIB / POOL / PUBCHEM / ABSENT) hidden-like benchmark. Labels live in a separate file.

Run with the EXP015 venv, repo root on PYTHONPATH (sbatch experiments/exp019/scripts/cpu_job.slurm experiments/exp019/scripts/build_bench.py).
Outputs under $D19/bench_v1/: test.parquet, sample_submission.csv, labels.parquet (never read by a pipeline), labels_spectra.parquet,
strata.parquet, twin_map.json, manifest.json. A label-free receipt goes to experiments/exp019/manifests/bench_v1_build.json.

Design record (frozen before any pipeline result exists):
 * query spectra: MassBank 2026.03, Enveda-180 Zenodo, licence-clean MoNA (MSnLib, CASMI 2012/2016) and GNPS-LIBRARY (class 1-2), all from spectra_v2;
   the host's ten adducts matched numerically (harness v1.3); high-resolution instruments only (timsTOF, Orbitrap, QTOF);
 * a query spectrum is DROPPED when it duplicates a train.parquet spectrum: byte-identical peak list, or (same official key AND same adduct)
   entropy similarity >= .99 to any train spectrum of that key, or to the max-merge of that key+adduct's train spectra (MSnLib records are
   merges of the per-energy spectra train holds). Collision energy is ignored in the comparison, so this drops a superset of the specified rule;
 * strata by where the answer lives, from sets that never see a pipeline output (see `stratum_of`);
 * MassSpecGym structures (GLACIER / ICEBERG training data) are excluded from every stratum when `EXCLUDE_MSG`; Mirror-seen molecules are kept
   and flagged (judge Mirror comparisons on `mirror_seen == False` only);
 * 1-16 spectra per molecule (truncated geometric, realised mean matched to the visible test's 3.0325), tier-ordered adduct draws as in SHADOW.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "experiments/exp018/scripts"))
import build_shadow as B18  # noqa: E402  (load_train_key_sets, keys_of, plain_key14, twin_components, sha256_file, paths)

from casmi_harness import identity, paths  # noqa: E402
from casmi_harness import packed as PK  # noqa: E402
from casmi_harness.adducts import HOST_TEN, host_name, neutral_from_mz  # noqa: E402
from casmi_harness.counts import count_distribution  # noqa: E402
from casmi_harness.design import QUERY_MASS, h32  # noqa: E402
from casmi_harness.entropy import entropy_sim, prep  # noqa: E402
from casmi_harness.spectra_flags import spectrum_flags  # noqa: E402

D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
S2 = D19 / "spectra_v2"
SEED = 19
MEAN_SPECTRA = 3.0325
TARGETS = {"LIB": 400, "POOL": 400, "PUBCHEM": 1000, "ABSENT": 400}  # caps; every stratum is taken whole when it has fewer (LIB, POOL, ABSENT all do)
PUBCHEM_WATERLOSS_CAP = 120  # PUBCHEM molecules whose drawn spectra are all water-loss adducts (5.4% reachable in SHADOW) are capped
EXCLUDE_MSG = False  # MassSpecGym structures stay (flagged `msg_seen`): only 83 LIB structures survive deduplication and 47 of them are MSG structures
QUERY_SOURCES = ("enveda180_zenodo", "massbank_2026.03", "mona_msnlib", "mona_casmi2012", "mona_casmi2016", "gnps_library")
HIGH_RES = ("timsTOF", "Orbitrap", "QTOF")
DUP_SIM = 0.99
VISIBLE_TEST_ADDUCTS = B18.VISIBLE_TEST_ADDUCTS
TIER = {a: (0 if a in ("[M+H]+", "[M-H]-") else (1 if a in VISIBLE_TEST_ADDUCTS else 2)) for a in HOST_TEN}
SPEC_COLS = ["spec_id", "source", "official_key", "smiles", "formula", "neutral_mass", "polarity", "adduct", "instrument_class", "precursor_mz",
             "ce_ev", "ce_units", "adduct_err_ppm", "adduct_alt", "flag_adduct_bad", "flag_isf", "flag_dup_conflict", "peak_hash", "shipped_key14"]


# ---------------------------------------------------------------------------------------------------- candidates ----
def load_candidates(log: dict) -> pd.DataFrame:
    """One row per candidate query spectrum (no peaks): usable, host adduct (numeric), >= 3 peaks, finite precursor, single component."""
    parts = []
    files = sorted(S2.glob("e180z_0*.parquet")) + [S2 / "massbank.parquet", S2 / "mona_msnlib.parquet", S2 / "mona_casmi2012.parquet",
                                                    S2 / "mona_casmi2016.parquet", S2 / "gnps.parquet"]
    for f in files:
        t = pq.read_table(f, columns=SPEC_COLS + ["mz"])
        df = t.select(SPEC_COLS).to_pandas()
        df["n_peaks"] = pc.list_value_length(t.column("mz")).to_numpy(zero_copy_only=False)
        df["file"] = f.name
        parts.append(df)
    cand = pd.concat(parts, ignore_index=True)
    log["candidate_rows_by_source"] = cand.source.value_counts().to_dict()
    fl = spectrum_flags(cand, cand.n_peaks.to_numpy())
    cand["adduct_used"] = fl["host_adduct"]
    cand["query_ok"] = fl["query_ok"]
    cand["neutral"] = fl["neutral"]
    cand["precursor_finite"] = np.isfinite(cand.precursor_mz.to_numpy(dtype=float))
    funnel = {"all": len(cand)}
    ok = cand.official_key.notna()
    funnel["with_official_key"] = int(ok.sum())
    ok &= cand.query_ok
    funnel["usable_host_adduct_ge3_peaks"] = int(ok.sum())
    ok &= cand.precursor_finite
    funnel["finite_precursor"] = int(ok.sum())
    ok &= cand.instrument_class.isin(HIGH_RES)
    funnel["high_res_instrument"] = int(ok.sum())
    ok &= ~cand.smiles.fillna("").str.contains(r"\.")
    funnel["single_component"] = int(ok.sum())
    log["spectrum_funnel_before_train_dedup"] = funnel
    log["spectrum_funnel_by_source"] = {s: int(n) for s, n in cand[ok].source.value_counts().items()}
    return cand[ok].reset_index(drop=True)


# ---------------------------------------------------------------------------------------------- train duplicates ----
def _clean_prep(mz, it):
    mz, it = PK._clean(mz, it)
    return prep(mz, it)


def _merge(specs, tol=0.005):
    """Max-merge of several (mz, intensity) spectra (each scaled to max 1): peaks within `tol` Da are one peak."""
    mz = np.concatenate([np.asarray(m, dtype=np.float64) for m, _ in specs])
    it = np.concatenate([np.asarray(i, dtype=np.float64) / max(float(np.max(i)), 1e-12) for _, i in specs])
    o = np.argsort(mz)
    mz, it = mz[o], it[o]
    cut = np.flatnonzero(np.diff(mz) > tol) + 1
    starts = np.concatenate([[0], cut])
    return np.add.reduceat(mz, starts) / np.diff(np.concatenate([starts, [len(mz)]])), np.maximum.reduceat(it, starts)


def train_duplicates(cand: pd.DataFrame, train: dict, P: PK.Packed, log: dict) -> pd.DataFrame:
    """Flag candidate spectra that duplicate a train spectrum. Adds dup_hash, dup_same_key_sim (max entropy sim to a train spectrum of the
    same key + adduct), dup_merge_sim (to the max-merge of those) and `dup`."""
    cand = cand.copy()
    cand["dup_hash"] = cand.peak_hash.isin(train["peak_hash"]).to_numpy()
    in_train = cand.official_key.isin(train["official"]).to_numpy()
    cand["in_train_official"] = in_train
    sim1 = np.zeros(len(cand))
    sim2 = np.zeros(len(cand))
    todo = np.flatnonzero(in_train & ~cand.dup_hash.to_numpy())
    meta = P.meta
    keys = set(cand.official_key.iloc[todo])
    tr = meta[meta.source.str.startswith("train/") & meta.official_key.isin(keys)]
    fl = spectrum_flags(tr.reset_index(drop=True), (P.off[1:] - P.off[:-1])[tr.index.to_numpy()])
    tr = tr.assign(host=fl["host_adduct"], row=tr.index.to_numpy())
    tr_by = {k: g for k, g in tr.groupby(["official_key", "host"])}
    log["train_spectra_of_lib_candidate_keys"] = int(len(tr))
    # raw peaks of the candidates to compare, read once per shard
    want = set(cand.spec_id.iloc[todo])
    peaks = {}
    for f in sorted(S2.glob("e180z_0*.parquet")) + [S2 / n for n in ("massbank.parquet", "mona_msnlib.parquet", "mona_casmi2012.parquet",
                                                                      "mona_casmi2016.parquet", "gnps.parquet")]:
        t = pq.read_table(f, columns=["spec_id", "mz", "inten"])
        sub = t.filter(pc.is_in(t.column("spec_id"), value_set=pa.array(sorted(want))))
        for sid, mz, it in zip(sub.column("spec_id").to_pylist(), sub.column("mz").to_pylist(), sub.column("inten").to_pylist()):
            peaks[sid] = _clean_prep(mz, it)
    merged_cache = {}
    for i in todo:
        r = cand.iloc[i]
        g = tr_by.get((r.official_key, r.adduct_used))
        if g is None:
            continue
        q = peaks[r.spec_id]
        best = 0.0
        for row in g.row:
            m, it = P.peaks(row)
            if len(m):
                best = max(best, entropy_sim(q, prep(m, it)))
        sim1[i] = best
        if len(g) >= 2:
            k = (r.official_key, r.adduct_used)
            if k not in merged_cache:
                merged_cache[k] = prep(*_merge([P.peaks(row) for row in g.row if len(P.peaks(row)[0])]))
            sim2[i] = entropy_sim(q, merged_cache[k])
    cand["dup_same_key_sim"], cand["dup_merge_sim"] = sim1, sim2
    cand["dup"] = cand.dup_hash | (cand.dup_same_key_sim >= DUP_SIM) | (cand.dup_merge_sim >= DUP_SIM)
    log["train_duplicate_spectra"] = {
        "byte_identical_peak_hash": int(cand.dup_hash.sum()),
        "same_key_adduct_sim_ge_.99": int(((cand.dup_same_key_sim >= DUP_SIM) & ~cand.dup_hash).sum()),
        "max_merge_sim_ge_.99_only": int(((cand.dup_merge_sim >= DUP_SIM) & (cand.dup_same_key_sim < DUP_SIM) & ~cand.dup_hash).sum()),
        "total_dropped": int(cand.dup.sum()),
        "candidates_of_train_structures": int(in_train.sum()),
        "by_source": {s: int(n) for s, n in cand[cand.dup].source.value_counts().items()}}
    return cand


# ------------------------------------------------------------------------------------------------------- strata ----
def pipeline_pool_keys() -> set:
    D14 = B18.D14_IN
    pool_meta = pd.read_parquet(D14 / "casmi26-v2-pool/pool_meta.parquet", columns=["key", "src"])
    pool_nontrain = set(pool_meta.key[pool_meta.src.isin([2, 3])])
    coco = pickle.load(open(D14 / "coconut-casmi26-candidates/coco_meta.pkl", "rb"))
    bio = pickle.load(open(D14 / "chebi-lipidmaps-casmi26/bio_meta.pkl", "rb"))
    bio_keys = set(bio["keys"]) if isinstance(bio, dict) and "keys" in bio else set()
    return pool_nontrain | set(coco["keys"]) | bio_keys


def stratum_of(r) -> str:
    """LIB: answer in train. GREY_TRAIN: reachable from train only by a non-official convention (excluded). POOL: not train, in the pipeline pool.
    GREY_NPDB: not pool but a COCONUT / LOTUS / NPAtlas member (the PubChem channel reaches it; excluded, reported). PUBCHEM / ABSENT otherwise."""
    if r.in_train_official:
        return "LIB"
    if r.train_other:
        return "GREY_TRAIN"
    if r.in_pipeline_pool:
        return "POOL"
    if r.np_db_member:
        return "GREY_NPDB"
    return "PUBCHEM" if r.in_pubchem else "ABSENT"


def build_structures(spec_ok: pd.DataFrame, train: dict, twins: dict, log: dict) -> pd.DataFrame:
    st = pd.read_parquet(D19 / "harness_v1.3/structures.parquet")
    st = st[st.key.isin(spec_ok.official_key)].copy()
    log["structures_with_surviving_spectra"] = int(st.key.nunique())
    st = st[st.mass.between(*QUERY_MASS)]
    log["after_mass_157_1159"] = int(len(st))
    all_train = train["official"] | train["shipped"] | train["pool_train"]
    train_comps = {twins[k] for k in all_train if k in twins}
    shipped = spec_ok.groupby("official_key").shipped_key14.first()
    st["shipped14"] = st.key.map(shipped)
    st["in_train_official"] = st.key.isin(train["official"])
    st["train_other"] = (~st.in_train_official) & (st.shipped14.isin(all_train) | st.key.map(lambda k: twins.get(k) in train_comps if k in twins else False))
    st["plain_key14"] = [B18.plain_key14(s) for s in st.smiles]
    ppk = pipeline_pool_keys()
    st["in_pipeline_pool"] = [(k in ppk) or (p in ppk) for k, p in zip(st.key, st.plain_key14)]
    st["in_pipeline_train_pool"] = [(k in train["pool_train"]) or (p in train["pool_train"]) for k, p in zip(st.key, st.plain_key14)]
    st["np_db_member"] = st[["in_coconut_2026", "in_lotus_2022", "in_npatlas"]].fillna(False).any(axis=1)
    st["in_pubchem"] = st.in_pubchem.fillna(False).astype(bool)
    # a non-train structure under a plain-key train hit is not clean either
    st.loc[(~st.in_train_official) & st.in_pipeline_train_pool, "train_other"] = True
    st["stratum"] = st.apply(stratum_of, axis=1)
    log["strata_before_filters"] = st.stratum.value_counts().to_dict()
    return st.reset_index(drop=True)


def attach_exclusions(st: pd.DataFrame, spec_ok: pd.DataFrame, log: dict) -> pd.DataFrame:
    """MassSpecGym / Mirror flags and the champion's processability (finite precursor, a pool structure within the engine-2 window)."""
    msg = pd.read_csv(B18.EXT / "massspecgym/MassSpecGym.tsv", sep="\t", usecols=["smiles"]).smiles.drop_duplicates().tolist()
    msg_keys = {k for k in B18.keys_of(msg) if k}
    mirror_keys = set(pd.read_parquet(B18.D16 / "arm_a/subset.parquet", columns=["key"]).key)
    st["msg_seen"] = st.key.isin(msg_keys)
    st["mirror_seen"] = st.key.isin(mirror_keys)
    log["massspecgym"] = {"official_keys": len(msg_keys), "overlap_by_stratum": st[st.msg_seen].stratum.value_counts().to_dict()}
    log["mirror_subset"] = {"keys": len(mirror_keys), "overlap_by_stratum": st[st.mirror_seen].stratum.value_counts().to_dict()}
    D14 = B18.D14_IN
    pm = np.sort(np.concatenate([
        np.load(D14 / "coconut-casmi26-candidates/coco_mass.npy").astype(float), np.load(D14 / "chebi-lipidmaps-casmi26/bio_mass.npy").astype(float),
        pd.read_parquet(D14 / "casmi26-v2-pool/train_structs.parquet", columns=["mass"]).mass.to_numpy(dtype=float)]))
    ok_sp = spec_ok[spec_ok.official_key.isin(st.key)]
    nm = ok_sp.groupby("official_key").neutral.median()
    nm = nm.reindex(st.key)
    lo = np.searchsorted(pm, nm.to_numpy() * (1 - 20e-6), "left")
    hi = np.searchsorted(pm, nm.to_numpy() * (1 + 20e-6), "right")
    st["has_pool_window"] = hi > lo
    log["empty_pool_window_by_stratum"] = st[~st.has_pool_window].stratum.value_counts().to_dict()
    return st


# -------------------------------------------------------------------------------------------------- selection ----
def select(st: pd.DataFrame, spec_ok: pd.DataFrame, log: dict) -> pd.DataFrame:
    vis = set(spec_ok[spec_ok.adduct_used.isin(VISIBLE_TEST_ADDUCTS)].official_key)
    tims = set(spec_ok[spec_ok.instrument_class == "timsTOF"].official_key)
    st = st.copy()
    st["has_visible_adduct"] = st.key.isin(vis)
    st["has_timstof"] = st.key.isin(tims)
    st["rank_hash"] = [h32(f"{SEED}:{k}") for k in st.key]
    elig = st[st.stratum.isin(TARGETS) & st.has_pool_window & ((~st.msg_seen) | (st.stratum == "LIB") if EXCLUDE_MSG else True)]
    log["eligible_by_stratum"] = elig.stratum.value_counts().to_dict()
    log["eligible_by_stratum_mirror_clean"] = elig[~elig.mirror_seen].stratum.value_counts().to_dict()
    log["eligible_by_stratum_visible_adduct_and_mirror"] = {s: {"visible_clean": int((g.has_visible_adduct & ~g.mirror_seen).sum()), "visible_seen": int((g.has_visible_adduct & g.mirror_seen).sum()),
                                                              "waterloss_only_clean": int((~g.has_visible_adduct & ~g.mirror_seen).sum()),
                                                              "waterloss_only_seen": int((~g.has_visible_adduct & g.mirror_seen).sum())} for s, g in elig.groupby("stratum")}
    picked = []
    for name, target in TARGETS.items():
        g = elig[elig.stratum == name].copy()
        # POOL prefers NP-like molecules (plan A1); every stratum then prefers molecules with a visible-test adduct, then Mirror-clean, then timsTOF
        g["_np"] = ~g.np_like if name == "POOL" else 0
        g["_v"] = ~g.has_visible_adduct
        g["_c"] = g.mirror_seen
        g["_t"] = ~g.has_timstof
        g = g.sort_values(["_np", "_v", "_c", "_t", "rank_hash"])
        if name == "PUBCHEM":
            vis_part = g[~g._v].head(target)
            wl_part = g[g._v].sort_values(["_c", "rank_hash"]).head(PUBCHEM_WATERLOSS_CAP)
            g = pd.concat([vis_part, wl_part])
        else:
            g = g.head(target)
        picked.append(g.drop(columns=["_np", "_c", "_v", "_t"]))
    sel = pd.concat(picked).sort_values("key").reset_index(drop=True)
    log["selected_by_stratum"] = sel.stratum.value_counts().to_dict()
    return sel


def draw_spectra(sel: pd.DataFrame, spec_ok: pd.DataFrame, log: dict):
    by_key = {k: g for k, g in spec_ok[spec_ok.official_key.isin(sel.key)].groupby("official_key")}

    def draw_all(target_mean):
        ks, pk = count_distribution(target_mean)
        out = []
        for k in sel.key:
            g = by_key[k]
            rng = np.random.default_rng(h32(f"{SEED}:draw:{k}"))
            n = int(min(rng.choice(ks, p=pk), len(g)))
            tiers = np.array([TIER.get(a, 2) for a in g.adduct_used])
            order = np.lexsort((rng.random(len(g)), tiers))
            out.append(g.iloc[np.sort(order[:n])])
        return out

    lo, hi = MEAN_SPECTRA, 10.0
    for _ in range(16):  # capping at the available spectra lowers the realised mean: bisect the requested mean
        mid = (lo + hi) / 2
        realised = float(np.mean([len(d) for d in draw_all(mid)]))
        lo, hi = (mid, hi) if realised < MEAN_SPECTRA else (lo, mid)
    draws = draw_all((lo + hi) / 2)
    log["draw_requested_mean"] = (lo + hi) / 2
    return pd.concat(draws)


def assign_halves(sel: pd.DataFrame, twins: dict) -> pd.Series:
    """T (tune) / C (confirm): generic-Murcko-scaffold + key-twin components, assigned greedily to balance every stratum and Mirror-clean counts."""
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
    cats = list(TARGETS) + ["clean"]
    vec = pd.DataFrame({c: (sel.stratum == c).astype(int) for c in TARGETS})
    vec["clean"] = (~sel.mirror_seen).astype(int)
    cvec = vec.groupby(comp).sum()
    tot = vec.sum().to_numpy().astype(float)
    order = sorted(cvec.index, key=lambda c: (-int(cvec.loc[c].sum()), h32(str(c))))
    load = {"T": np.zeros(len(cats)), "C": np.zeros(len(cats))}
    which = {}
    for c in order:
        v = cvec.loc[c].to_numpy().astype(float)
        cost = {h: float((((load[h] + v) - load["C" if h == "T" else "T"]) / np.maximum(tot, 1)) ** 2 @ np.ones(len(cats))) for h in ("T", "C")}
        h = "T" if cost["T"] <= cost["C"] else "C"
        which[c] = h
        load[h] += v
    return comp.map(which)


# ------------------------------------------------------------------------------------------------------ emit ----
def build(out: Path, receipts: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    receipts.mkdir(parents=True, exist_ok=True)
    identity.require_official_rdkit()
    log = {"seed": SEED, "targets": TARGETS, "exclude_msg": EXCLUDE_MSG, "mean_spectra_target": MEAN_SPECTRA, "host_ten": HOST_TEN,
           "high_res_instruments": list(HIGH_RES), "dup_entropy_threshold": DUP_SIM}
    train = B18.load_train_key_sets()
    log["train_key_counts"] = {k: len(v) for k, v in train.items()}
    P = PK.Packed(str(D19 / "packed_v2"))
    cand = load_candidates(log)
    cand = train_duplicates(cand, train, P, log)
    spec_ok = cand[~cand.dup].reset_index(drop=True)
    log["spectra_after_train_dedup"] = {"n": int(len(spec_ok)), "by_source": spec_ok.source.value_counts().to_dict()}
    meta = P.meta[["official_key", "shipped_key14"]]
    twins = B18.twin_components(meta)
    st = build_structures(spec_ok, train, twins, log)
    st = attach_exclusions(st, spec_ok, log)
    log["strata_table_all_candidates"] = {s: {"molecules": int(n), "mirror_clean": int(((st.stratum == s) & ~st.mirror_seen).sum()),
                                              "msg_seen": int(((st.stratum == s) & st.msg_seen).sum()),
                                              "np_like": int(((st.stratum == s) & st.np_like).sum())} for s, n in st.stratum.value_counts().items()}
    sel = select(st, spec_ok, log)
    drawn = draw_spectra(sel, spec_ok, log)

    # ---- ids and raw peaks of the drawn spectra -----------------------------------------------------------------------------
    visible = pd.read_parquet(B18.D14_COMP / "test.parquet", columns=["molecule_id", "spectrum_id"])
    vis_ids, vis_sids = set(visible.molecule_id), set(visible.spectrum_id)
    ids = {}
    for k in sel.key:
        mid = "m_" + hashlib.sha256(f"bench-v1:{SEED}:{k}".encode()).hexdigest()[:6]
        if mid in vis_ids or mid in ids.values():
            raise RuntimeError(f"molecule id collision {mid}")
        ids[k] = mid
    sel["molecule_id"] = sel.key.map(ids)
    wanted = set(drawn.spec_id)
    raw = []
    for f in sorted(S2.glob("e180z_0*.parquet")) + [S2 / n for n in ("massbank.parquet", "mona_msnlib.parquet", "mona_casmi2012.parquet", "mona_casmi2016.parquet", "gnps.parquet")]:
        t = pq.read_table(f, columns=["spec_id", "mz", "inten"])
        raw.append(t.filter(pc.is_in(t.column("spec_id"), value_set=pa.array(sorted(wanted)))).to_pandas())
    raw = pd.concat(raw).set_index("spec_id")
    if len(raw) != len(wanted):
        raise RuntimeError(f"raw spectra missing: {len(wanted) - len(raw)}")

    rows = []
    for r in drawn.itertuples(index=False):
        s = raw.loc[r.spec_id]
        ev = [float(x) for x in r.ce_ev] if r.ce_ev is not None else []
        neg = int(r.polarity) < 0
        if r.ce_units == "NCE" and ev:  # NCE rows: the original numbers are the normalised energies (eV = NCE * precursor_mz / 500)
            nce = [round(e * 500.0 / float(r.precursor_mz), 1) for e in ev]
            orig = ",".join(("-" if neg else "") + (str(int(c)) if float(c).is_integer() else str(c)) for c in nce)
        else:
            orig = ",".join(("-" if neg else "") + (str(int(c)) if float(c).is_integer() else str(c)) for c in ev)
        sid = "s_" + hashlib.sha256(f"bench-v1:{SEED}:{r.spec_id}".encode()).hexdigest()[:8]
        if sid in vis_sids:
            raise RuntimeError("spectrum id collision with the visible test")
        mz = np.asarray(s.mz, dtype=np.float64)
        it = np.asarray(s.inten, dtype=np.float64)
        rows.append({
            "molecule_id": ids[r.official_key], "spectrum_id": sid, "ms2_mzs": mz.tolist(),
            "ms2_normalized_intensities": (it / float(np.max(it))).tolist(), "base_peak_intensity": float("nan"),
            "adduct": r.adduct_used, "ionization_mode": "negative" if neg else "positive", "instrument_type": str(r.instrument_class),
            "precursor_mz": float(r.precursor_mz), "collision_energy_orig": orig, "collision_energy_ev": sorted(ev),
            "collision_energy_orig_units": str(r.ce_units) if r.ce_units and r.ce_units != "unknown" else ("eV" if ev else "unknown"),
            "_spec_id": r.spec_id, "_source": r.source})
    test = pd.DataFrame(rows)
    test["_o1"] = test.molecule_id.map(lambda m: h32(f"{SEED}:order:{m}"))
    test["_o2"] = test.spectrum_id.map(lambda m: h32(f"{SEED}:sorder:{m}"))
    test = test.sort_values(["_o1", "_o2"]).reset_index(drop=True)
    labels_spec = test[["molecule_id", "spectrum_id", "_spec_id", "_source"]].rename(columns={"_spec_id": "store_spec_id", "_source": "source"})
    test = test.drop(columns=["_spec_id", "_source", "_o1", "_o2"])
    visible_cols = list(pd.read_parquet(B18.D14_COMP / "test.parquet").columns)
    if list(test.columns) != visible_cols:
        raise RuntimeError(f"column mismatch: {list(test.columns)} vs {visible_cols}")
    test.to_parquet(out / "test.parquet", index=False)
    mol_order = list(dict.fromkeys(test.molecule_id))
    pd.DataFrame({"molecule_id": mol_order, "smiles": ["CCO;" * 24 + "CCO"] * len(mol_order)}).to_csv(out / "sample_submission.csv", index=False)

    # ---- per-molecule strata table ---------------------------------------------------------------------------------------------
    sel["n_spectra"] = sel.molecule_id.map(test.groupby("molecule_id").size())
    pol = test.groupby("molecule_id").ionization_mode.agg(lambda x: "both" if len(set(x)) > 1 else x.iloc[0])
    sel["polarity_stratum"] = sel.molecule_id.map(pol)
    ad = test.groupby("molecule_id").adduct.agg(set)
    sel["adduct_group"] = sel.molecule_id.map(ad).map(lambda a: "core" if a & {"[M+H]+", "[M-H]-"} else ("v7_other" if a & set(VISIBLE_TEST_ADDUCTS) else "waterloss_only"))
    sel["adducts"] = sel.molecule_id.map(ad).map(lambda a: "|".join(sorted(a)))
    inst = test.groupby("molecule_id").instrument_type.agg(lambda x: "|".join(sorted(set(x))))
    sel["instrument"] = sel.molecule_id.map(inst)
    spec_source = labels_spec.groupby("molecule_id").source.agg(lambda x: "|".join(sorted(set(x))))
    sel["spec_source"] = sel.molecule_id.map(spec_source)
    sel["half"] = assign_halves(sel, twins)
    rn = {"T": "T", "C": "C"}
    log["realised_spectra_per_molecule"] = {"mean": float(sel.n_spectra.mean()), "min": int(sel.n_spectra.min()), "max": int(sel.n_spectra.max()),
                                            "by_stratum": sel.groupby("stratum").n_spectra.mean().round(3).to_dict(), "visible_test_mean": MEAN_SPECTRA}
    log["adduct_mix_bench"] = test.adduct.value_counts(normalize=True).round(4).to_dict()
    log["polarity_mix_spectra"] = test.ionization_mode.value_counts().to_dict()
    log["instrument_mix_spectra"] = test.instrument_type.value_counts().to_dict()
    log["adduct_group_by_stratum"] = {s: g.adduct_group.value_counts().to_dict() for s, g in sel.groupby("stratum")}
    log["instrument_by_stratum"] = {s: g.instrument.value_counts().to_dict() for s, g in sel.groupby("stratum")}
    log["spec_source_by_stratum"] = {s: g.spec_source.value_counts().to_dict() for s, g in sel.groupby("stratum")}
    log["mass_range_selected"] = [float(sel.mass.min()), float(sel.mass.max())]
    log["halves"] = {h: {s: int(((sel.half == h) & (sel.stratum == s)).sum()) for s in TARGETS} for h in ("T", "C")}
    log["halves_mirror_clean"] = {h: {s: int(((sel.half == h) & (sel.stratum == s) & ~sel.mirror_seen).sum()) for s in TARGETS} for h in ("T", "C")}

    labels = sel[["molecule_id", "key", "smiles", "formula", "mass"]].rename(columns={"key": "truth_key", "smiles": "truth_smiles"})
    labels.to_parquet(out / "labels.parquet", index=False)
    labels_spec.to_parquet(out / "labels_spectra.parquet", index=False)
    strata_cols = ["molecule_id", "stratum", "half", "mirror_seen", "msg_seen", "np_like", "np_db_member", "np_likeness", "in_pubchem", "in_coconut_2026",
                   "in_pipeline_pool", "polarity_stratum", "adduct_group", "adducts", "instrument", "spec_source", "n_spectra", "scaffold", "has_timstof"]
    sel[strata_cols].to_parquet(out / "strata.parquet", index=False)
    (out / "twin_map.json").write_text(json.dumps({ids[k]: str(twins.get(k, "")) for k in sel.key}, sort_keys=True))
    recomputed = B18.keys_of(labels.truth_smiles)
    bad = int(sum(a != b for a, b in zip(recomputed, labels.truth_key)))
    if bad:
        raise RuntimeError(f"{bad} truth keys do not recompute from their SMILES")
    log["identity_recheck_mismatches"] = bad
    log["files"] = {n: {"bytes": (out / n).stat().st_size, "sha256": B18.sha256_file(out / n)}
                    for n in ("test.parquet", "sample_submission.csv", "labels.parquet", "labels_spectra.parquet", "strata.parquet", "twin_map.json")}
    log["rdkit"] = identity.EXPECTED_RDKIT
    (out / "manifest.json").write_text(json.dumps(log, indent=2, sort_keys=True, default=str) + "\n")
    keep = {k: v for k, v in log.items() if k != "files"}
    keep["files"] = {n: {"sha256": v["sha256"], "bytes": v["bytes"]} for n, v in log["files"].items() if n in ("test.parquet", "sample_submission.csv", "labels.parquet")}
    (receipts / "bench_v1_build.json").write_text(json.dumps(keep, indent=2, sort_keys=True, default=str) + "\n")
    return log


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=D19 / "bench_v1")
    p.add_argument("--receipts", type=Path, default=Path("experiments/exp019/manifests"))
    a = p.parse_args()
    log = build(a.out, a.receipts)
    print(json.dumps({k: v for k, v in log.items() if k != "files"}, indent=2, sort_keys=True, default=str))


if __name__ == "__main__":
    sys.exit(main())
