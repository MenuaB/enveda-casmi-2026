"""EXP026 NC stage = the EXP025 NOH stage (EXP020 mf_stage) restricted to CATALOGUE candidates, for molecules WITH NO CORE ADDUCT (no [M+H]+ and no [M-H]- spectrum).

Per molecule (label-free): formula hypotheses (frozen EXP020 model; votes from A0's own engine lists) -> same-formula candidates of the universe view restricted to the tier CAT (pipeline pool | train library |
COCONUT | LOTUS / NPAtlas | ChEBI / LIPID MAPS) or CAT+ (+ PubChemLite) -> preselection to N_max (prior only for MIR; fingerprint + prior for FPM) -> per-spectrum Mirror scores on the native adducts ->
final = z(Mirror) + 0.5 z(prior) [+ 4 z(fingerprint) for FPM]; prior = log1p(SID) + log1p(PMID) + 1.0 for COCONUT / LOTUS / NPAtlas membership. Never PubChem-only structures.
Writes nc_lists.json (top 60 per molecule + counts) and nc_receipt.json. FAIL OPEN: a molecule that errors or is not reached before the budget has no entry (the caller keeps A0's row); the script never raises out
of main().

    python nc_stage.py CONFIG.json
CONFIG keys (absolute paths): mids, test, dump (pickle BASE / PC / ENG), universe, tier (tier.npy aligned to the universe rows), tier_mode ("CAT" | "CATPLUS"), scorer ("MIR" | "FPM"), fp_bits, v3code, v3models,
probe_core, runner_pkg, site, wheels, formula_model, out, budget_s, nmax, a0 (preselection prior weight), prior_w (0.5), cat_bonus (1.0), fp_w (4.0, FPM only), agg, workers, order, device, max_spectra, group.
Labels are never read.
"""
from __future__ import annotations

import json
import math
import os
import pickle
import re
import subprocess
import sys
import time
import traceback
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

T0 = time.time()
_G: dict = {}
MIRROR_ADDUCTS = {"[M+Cl]-", "[M+H]+", "[M+K]+", "[M+NH4]+", "[M+Na]+", "[M-H2O+H]+", "[M-H]-", "[M]+"}
FLAG_NEUTRAL, FLAG_COCONUT, FLAG_PUBCHEM, FLAG_NP, FLAG_POOL, FLAG_TRAIN, FLAG_ELIG = 1, 2, 4, 8, 16, 32, 64
FLAG_CATALOGUE = FLAG_COCONUT | FLAG_NP                      # COCONUT / LOTUS / NPAtlas membership (the prior bonus)
FLAG_CAT_VIEW = FLAG_COCONUT | FLAG_NP | FLAG_POOL | FLAG_TRAIN   # catalogue tier CAT, view part (ChEBI / LIPID MAPS = tier.npy bit 0; PubChemLite = bit 1 for CAT+)
VOTE_OFFSET = 3.0
MAX_EXPLAIN = 400


def log(*a):
    print(f"[nc {time.time() - T0:7.1f}s]", *a, flush=True)


# ------------------------------------------------------------------------------------------------------------- formulas
def delta(spec: str) -> dict:
    out: dict = {}
    for sign, body in re.findall(r"([+-])([A-Za-z0-9]+)", spec):
        s = 1 if sign == "+" else -1
        for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", body):
            out[el] = out.get(el, 0) + s * (int(n) if n else 1)
    return {e: n for e, n in out.items() if n}


ADDUCT_ATOMS = {"[M+H]+": delta("+H"), "[M+NH4]+": delta("+N+H4"), "[M+Na]+": delta("+Na"), "[M+K]+": delta("+K"), "[M-H2O+H]+": delta("-H2O+H"), "[M-2H2O+H]+": delta("-H4O2+H"),
                "[M]+": {}, "[M-H]-": delta("-H"), "[M-H2O-H]-": delta("-H2O-H"), "[M+CH2O2-H]-": delta("+CH2O2-H"), "[M+Cl]-": delta("+Cl")}


def ion_counts(fc: dict, adduct: str):
    d = ADDUCT_ATOMS.get(adduct)
    if d is None:
        return None
    out = dict(fc)
    for el, n in d.items():
        out[el] = out.get(el, 0) + n
        if out[el] < 0:
            return None
        if out[el] == 0:
            del out[el]
    return out


def group_sums(counts: dict, elems, mass) -> np.ndarray:
    tot = np.zeros(1)
    for el in elems:
        n = counts.get(el, 0)
        if n:
            tot = (tot[:, None] + (np.arange(n + 1) * mass[el])[None, :]).ravel()
    return tot


class SubIdx:
    def __init__(self, ion: dict, mass):
        self.ch = np.sort(group_sums(ion, ("C", "H"), mass))
        self.rest = group_sums(ion, [e for e in sorted(ion) if e not in ("C", "H")], mass)

    def explained(self, targets, tol):
        ok = np.zeros(len(targets), bool)
        for j, (t, tl) in enumerate(zip(targets, tol)):
            need = t - self.rest
            ok[j] = bool((np.searchsorted(self.ch, need + tl, "right") > np.searchsorted(self.ch, need - tl, "left")).any())
        return ok


def explained_fraction(fc: dict, spectra: list, ppm: float, abs_da: float, chem, top_peaks: int = 30, min_rel: float = 0.01):
    fi, fcnt, n, bad = [], [], 0, 0
    cache: dict = {}
    for s in spectra:
        ion = ion_counts(fc, s["adduct"])
        if ion is None:
            bad += 1
            continue
        key = tuple(sorted(ion.items()))
        sub = cache.get(key) or cache.setdefault(key, SubIdx(ion, chem.MASS))
        mz, it = np.asarray(s["mz"], float), np.asarray(s["it"], float)
        if len(mz) == 0:
            continue
        keep = it >= min_rel * it.max()
        mz, it = mz[keep], it[keep]
        if len(mz) > top_peaks:
            o = np.argsort(-it)[:top_peaks]
            mz, it = mz[o], it[o]
        shift = chem.ELECTRON if s["positive"] else -chem.ELECTRON
        ok = sub.explained(mz + shift, np.maximum(mz * ppm * 1e-6, abs_da))
        w = it / it.sum()
        fi.append(float((w * ok).sum())); fcnt.append(float(ok.mean())); n += 1
    if n == 0:
        return None, None, bad
    return float(np.mean(fi)), float(np.mean(fcnt)), bad


# ------------------------------------------------------------------------------------------------------------- universe
class Universe:
    def __init__(self, root: Path):
        self.root = root
        self.mass = np.load(root / "mass.npy", mmap_mode="r")
        self.fid = np.load(root / "fid.npy", mmap_mode="r")
        self.flags = np.load(root / "flags.npy", mmap_mode="r")
        self.pop = np.load(root / "pop.npy", mmap_mode="r")
        self.off = np.load(root / "smiles_off.npy", mmap_mode="r")
        self.bin = np.memmap(root / "smiles.bin", dtype="u1", mode="r")
        self.formulas = json.loads((root / "formulas.json").read_text())
        self._fid_of = None

    def fid_of(self, f: str):
        if self._fid_of is None:
            self._fid_of = {s: i for i, s in enumerate(self.formulas)}
        return self._fid_of.get(f)

    def window(self, target: float, ppm: float):
        tol = target * ppm * 1e-6
        return int(np.searchsorted(self.mass, target - tol, "left")), int(np.searchsorted(self.mass, target + tol, "right"))

    def smiles(self, rows: np.ndarray) -> list:
        return [bytes(self.bin[self.off[r]:self.off[r + 1]]).decode("ascii") for r in rows]


# ------------------------------------------------------------------------------------------------------------- phase A (CPU pool)
def init_a(cfg, spectra, lists, form_of, logits):
    sys.path.insert(0, cfg["v3code"])
    from casmi import chem
    _G.update(cfg=cfg, spectra=spectra, lists=lists, form_of=form_of, logits=logits, chem=chem, U=Universe(Path(cfg["universe"])), tier=np.load(cfg["tier"], mmap_mode="r"))
    fm = json.loads(Path(cfg["formula_model"]).read_text())
    _G["fm"] = fm
    bits = np.load(cfg["fp_bits"])
    off = np.cumsum([0, 4096, 4096, 2048, 2048, 2048, 2048, 167])
    _G["bits"] = bits
    chem._rdkit()


def formula_of(smiles: str):
    f = _G["form_of"].get(smiles)
    if f is None:
        try:
            from rdkit import Chem
            from rdkit.Chem.rdMolDescriptors import CalcMolFormula
            f = CalcMolFormula(Chem.MolFromSmiles(smiles))
        except Exception:
            f = None
        _G["form_of"][smiles] = f
    return f


def formula_scores(mid: str):
    """-> (DataFrame of hypotheses with features, window rows a, b, target) or None."""
    U, chem, spectra = _G["U"], _G["chem"], _G["spectra"][mid]
    nms = np.array([s["nm"] for s in spectra], float)
    nms = nms[np.isfinite(nms)]
    if not len(nms):
        return None
    target = float(np.median(nms))
    ppm = 10.0
    a, b = U.window(target, ppm)
    if b <= a:
        ppm = 30.0
        a, b = U.window(target, ppm)
    if b <= a:
        return None
    fid = np.asarray(U.fid[a:b]); fl = np.asarray(U.flags[a:b]); mass = np.asarray(U.mass[a:b]); pop = np.asarray(U.pop[a:b])
    ok = (fl & FLAG_ELIG) > 0
    if not ok.any():
        return None
    df = pd.DataFrame(dict(fid=fid[ok], fl=fl[ok], mass=mass[ok], pop=pop[ok]))
    g = df.groupby("fid")
    h = pd.DataFrame(dict(n_cand=g.size(), n_train=g.fl.apply(lambda x: int(((x & FLAG_TRAIN) > 0).sum())), n_pool=g.fl.apply(lambda x: int(((x & FLAG_POOL) > 0).sum())),
                          n_coco=g.fl.apply(lambda x: int(((x & FLAG_COCONUT) > 0).sum())), n_np=g.fl.apply(lambda x: int(((x & FLAG_NP) > 0).sum())), mass=g.mass.first(), pop_max=g.pop.max()))
    h["err_ppm"] = (h.mass - target) / target * 1e6
    h = h.reset_index()
    h["formula"] = [U.formulas[i] for i in h.fid]
    pos = {f: i for i, f in enumerate(h.formula)}
    for name, lst in _G["lists"][mid].items():
        v = np.zeros(len(h))
        for r, smi in enumerate(lst, 1):
            j = pos.get(formula_of(smi))
            if j is not None:
                v[j] += 1.0 / (VOTE_OFFSET + r)
        h[f"v_{name}"] = v
    for c in ("expl_int5", "expl_cnt5", "expl_int10", "n_adduct_impossible"):
        h[c] = np.nan
    order = np.lexsort((-h.n_cand.values, -(h.v_PC + h.v_ENG + h.v_BASE).values))[:MAX_EXPLAIN]
    for i in order:
        cnt = chem.parse_formula(h.formula.iat[i])
        if cnt is None:
            continue
        fi5, fc5, bad = explained_fraction(cnt, spectra, 5.0, 0.001, chem)
        fi10, _, _ = explained_fraction(cnt, spectra, 10.0, 0.002, chem)
        h.iloc[i, h.columns.get_loc("expl_int5")] = np.nan if fi5 is None else fi5
        h.iloc[i, h.columns.get_loc("expl_cnt5")] = np.nan if fc5 is None else fc5
        h.iloc[i, h.columns.get_loc("expl_int10")] = np.nan if fi10 is None else fi10
        h.iloc[i, h.columns.get_loc("n_adduct_impossible")] = bad
    # features exactly as scripts/a2_formula_rank.py::build
    h["log_ncand"] = np.log(h.n_cand.clip(lower=1))
    h["has_train"] = (h.n_train > 0).astype(float)
    h["has_np"] = ((h.n_np + h.n_coco + (h.n_pool - h.n_train)) > 0).astype(float)
    h["log_pop_max"] = h.pop_max.fillna(0.0)
    h["expl_miss"] = h.expl_int5.isna().astype(float)
    for c in ("expl_int5", "expl_cnt5", "expl_int10"):
        h[c] = h[c].fillna(h[c].min()).fillna(0.0)
    h["n_imp"] = (h.n_adduct_impossible.fillna(0) > 0).astype(float)
    h["abs_err"] = h.err_ppm.abs().clip(upper=30.0) / 10.0
    h["abs_err2"] = h.abs_err ** 2
    for c in ("PC", "ENG", "BASE"):
        h[f"v_{c}"] = h[f"v_{c}"] * 10.0
    fm = _G["fm"]
    X = (h[fm["features"]].to_numpy(float) - np.array(fm["mu"])) / np.array(fm["sd"])
    h["fscore"] = X @ np.array(fm["w"])
    return h, a, b, target


def z(x: np.ndarray) -> np.ndarray:
    x = np.where(np.isfinite(x), x, np.nan)
    if np.isnan(x).all():
        return np.zeros(len(x))
    return np.nan_to_num((x - np.nanmean(x)) / (np.nanstd(x) + 1e-9), nan=-10.0)


def tier_masks(fl: np.ndarray, tr: np.ndarray):
    cat = ((fl & FLAG_CAT_VIEW) > 0) | ((tr & 1) > 0)
    return cat, cat | ((tr & 2) > 0)


def prepare(mid: str):
    """phase A for one molecule -> dict(mid, smiles (preselected, order), prior, ...) or dict(mid, error)."""
    t0 = time.time()
    try:
        cfg, U, chem = _G["cfg"], _G["U"], _G["chem"]
        r = formula_scores(mid)
        if r is None:
            return dict(mid=mid, error="no window / formulas")
        h, a, b, target = r
        s = h.fscore.to_numpy()
        order = np.argsort(-s, kind="stable")
        p = np.exp(s[order] - s[order].max()); p /= p.sum()
        k = int(min(3, np.searchsorted(np.cumsum(p), 0.99) + 1))
        sel = h.iloc[order[:k]]
        fid = np.asarray(U.fid[a:b]); fl = np.asarray(U.flags[a:b]); tr = np.asarray(_G["tier"][a:b])
        okm = ((fl & FLAG_ELIG) > 0) & np.isin(fid, sel.fid.values)
        cat, catp = tier_masks(fl, tr)
        n_all, n_cat, n_catp = int(okm.sum()), int((okm & cat).sum()), int((okm & catp).sum())
        use = okm & (catp if cfg["tier_mode"] == "CATPLUS" else cat)
        rows = a + np.flatnonzero(use)
        if not len(rows):
            return dict(mid=mid, error="no catalogue candidates", n_all=n_all, n_cat=n_cat, n_cat_plus=n_catp)
        smis = U.smiles(rows)
        flr = np.asarray(U.flags[rows])
        prior = np.asarray(U.pop[rows]).astype(float) + cfg["cat_bonus"] * ((flr & FLAG_CATALOGUE) > 0)
        fz = np.full(len(rows), -np.inf, np.float32)
        fpm = cfg["scorer"] == "FPM"
        if fpm:
            z_ = _G["logits"].get(mid)
            if z_ is None:
                return dict(mid=mid, error="no logits", n_all=n_all, n_cat=n_cat, n_cat_plus=n_catp)
            bits = _G["bits"]
            for i, sm in enumerate(smis):
                fp = chem.raw_fingerprint(sm)
                if fp is not None:
                    fz[i] = float((fp[bits].astype(np.float32) * z_).sum())
        if len(rows) > cfg["nmax"]:
            pre = (z(fz.astype(float)) if fpm else 0.0) + cfg["a0"] * z(prior)
            top = np.argsort(-pre, kind="stable")[: cfg["nmax"]]
        else:
            top = np.arange(len(rows))
        return dict(mid=mid, smiles=[smis[i] for i in top], fz=fz[top], prior=prior[top], n_formulas=int(k), n_all=n_all, n_cat=n_cat, n_cat_plus=n_catp, n_scored=int(len(top)),
                    formulas=sel.formula.tolist(), secs=round(time.time() - t0, 2))
    except Exception as e:
        return dict(mid=mid, error=repr(e)[:300], tb=traceback.format_exc()[-600:])


# ------------------------------------------------------------------------------------------------------------- phase B (runner)
ADDUCT_PRIORITY = {"[M+H]+": 0, "[M+NH4]+": 1, "[M-H]-": 2, "[M+Na]+": 3, "[M-H2O+H]+": 4, "[M+K]+": 5, "[M+Cl]-": 6, "[M]+": 7}


def spectrum_items(te: pd.DataFrame, prep: dict, max_spectra: int = 4, adducts=None):
    """one runner item per (molecule, spectrum); at most `max_spectra` Mirror-supported spectra per molecule, chosen by adduct priority then spectrum order (deterministic)."""
    items, sids = [], {}
    te = te[te.adduct.isin(set(adducts) if adducts else MIRROR_ADDUCTS)].copy()
    te["_pri"] = te.adduct.map(ADDUCT_PRIORITY).fillna(9)
    te["_ord"] = np.arange(len(te))
    te = te.sort_values(["molecule_id", "_pri", "_ord"], kind="mergesort").groupby("molecule_id", sort=False).head(max_spectra) if max_spectra else te
    for r in te.sort_values("_ord").itertuples(index=False):
        mid = str(r.molecule_id)
        p = prep.get(mid)
        if p is None or "smiles" not in p:
            continue
        sp = dict(mz=[float(x) for x in r.ms2_mzs], it=[float(x) for x in r.ms2_normalized_intensities], prec=float(r.precursor_mz), adduct=r.adduct, mode=r.ionization_mode,
                  instrument=r.instrument_type, ce_ev=[float(x) for x in r.collision_energy_ev] if r.collision_energy_ev is not None else None,
                  ce_orig=r.collision_energy_orig, ce_units=r.collision_energy_orig_units)
        items.append(dict(mid=f"{mid}|{r.spectrum_id}", spectra=[sp], cands=p["smiles"]))
        sids.setdefault(mid, []).append(str(r.spectrum_id))
    return items, sids


def run_runner(cfg: dict, items: list, work: Path, budget_s: float):
    work.mkdir(parents=True, exist_ok=True)
    fin, fout = work / "in.json", work / "out.json"
    fin.write_text(json.dumps(items))
    for f in (fout, Path(str(fout) + ".meta.json")):
        if f.exists():
            f.unlink()
    pkg = cfg["runner_pkg"]
    cmd = [sys.executable, os.path.join(pkg, "gl_runner.py"), pkg, str(fin), str(fout), "--device", cfg.get("device", "cuda"), "--site", cfg["site"], "--wheels", cfg["wheels"],
           "--adducts", ",".join(cfg["runner_adducts"]) if cfg.get("runner_adducts") else "trained", "--quiet", "--workers", str(cfg["workers"]), "--bs", "32", "--budget", str(max(30.0, budget_s))]
    if cfg.get("runner_ckpt"):          # the frozen-GLACIER variant: same runner and semantics, glacier.pt, [M+H]+ / [M+Na]+ only
        cmd += ["--ckpt", cfg["runner_ckpt"]]
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=max(60.0, budget_s) + 300)
        tail = r.stdout[-1500:]
    except subprocess.TimeoutExpired as e:
        tail = "TIMEOUT " + str(e.stdout or "")[-800:]
    meta = json.loads(Path(str(fout) + ".meta.json").read_text()) if Path(str(fout) + ".meta.json").exists() else {}
    out = json.loads(fout.read_text()) if fout.exists() else {}
    return out, meta, tail


def combine(prep: dict, scores: dict, sids: list, cfg: dict) -> dict:
    smiles = prep["smiles"]
    S = np.full((len(smiles), len(sids)), np.nan)
    for j, sid in enumerate(sids):
        row = scores.get(f"{prep['mid']}|{sid}", {})
        S[:, j] = [np.nan if row.get(sm) is None else row[sm] for sm in smiles]
    covered = int((~np.isnan(S).all(axis=0)).sum())
    with np.errstate(all="ignore"):
        fwd = np.nanmean(S, axis=1) if cfg["agg"] == "mean" else np.nanmax(S, axis=1)
    cov = float(np.isfinite(fwd).mean()) if len(fwd) else 0.0
    forward_ok = cov >= 0.95                      # a budget stop can leave a molecule half scored; a molecule with no Mirror-scorable spectrum gets the prior order (PLAN A3)
    s = (z(fwd) if forward_ok else np.zeros(len(fwd))) + cfg["prior_w"] * z(prep["prior"].astype(float))
    if cfg["scorer"] == "FPM":
        s = s + cfg["fp_w"] * z(prep["fz"].astype(float))
    o = np.argsort(-s, kind="stable")[:60]
    return dict(smiles=[smiles[i] for i in o], score=[float(s[i]) for i in o], n_scored=int(len(smiles)), n_sp=int(len(sids)), n_sp_covered=covered, has_fwd=bool(forward_ok), fwd_coverage=round(cov, 4),
                formulas=prep["formulas"], n_all=prep["n_all"], n_cat=prep["n_cat"], n_cat_plus=prep["n_cat_plus"])


# ------------------------------------------------------------------------------------------------------------- main
def logits_for(cfg: dict, te: pd.DataFrame, mids: list) -> dict:
    sys.path.insert(0, cfg["v3code"])
    sys.path.insert(0, os.path.dirname(cfg["probe_core"]))
    import glob
    import torch
    from casmi import chem, fpnet
    import probe_core2 as pc
    models = sorted(glob.glob(os.path.join(cfg["v3models"], "fpnet_*.pt")))
    dev = cfg.get("device", "cuda") if torch.cuda.is_available() else "cpu"
    bank = fpnet.ModelBank(models, device=dev)
    te = te.sort_values(["molecule_id", "spectrum_id"], kind="mergesort")
    want = set(mids)
    out = {}
    for mid, sub in te.groupby("molecule_id", sort=False):
        mid = str(mid)
        if mid not in want:
            continue
        spectra = []
        for row in sub.itertuples():
            ce = row.collision_energy_ev
            arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
            spectra.append(dict(mz=np.asarray(row.ms2_mzs, np.float64), it=np.asarray(row.ms2_normalized_intensities, np.float64), mode=1 if row.ionization_mode == "positive" else -1,
                                adduct=row.adduct, prec=float(row.precursor_mz), ce=float(arr.mean()) if len(arr) else np.nan, ce_n=int(len(arr)) if len(arr) else 1))
        try:
            z_ = pc.molecule_logits(bank, spectra[:16])
        except Exception:
            z_ = None
        if z_ is not None:
            out[mid] = z_.astype(np.float32)
    del bank
    return out


def main(cfg: dict) -> dict:
    out_dir = Path(cfg["out"]); out_dir.mkdir(parents=True, exist_ok=True)
    receipt = dict(stage="exp026-nc-stage", started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), budget_s=cfg["budget_s"], nmax=cfg["nmax"], scorer=cfg["scorer"], tier_mode=cfg["tier_mode"], agg=cfg["agg"],
                   prior_w=cfg["prior_w"], cat_bonus=cfg["cat_bonus"], fp_w=cfg.get("fp_w"), molecules=0, prepared=0, scored=0, failed_open=0, not_reached=0, errors={}, phases={}, per_molecule={})
    deadline = T0 + cfg["budget_s"]
    try:
        te = pd.read_parquet(cfg["test"])
        sys.path.insert(0, cfg["v3code"])
        from casmi import chem
        te = te.copy()
        te["nm"] = chem.neutral_mass(te.precursor_mz.values.astype(float), te.adduct.values)
        spectra = {}
        for r in te.itertuples(index=False):
            spectra.setdefault(str(r.molecule_id), []).append(dict(mz=np.asarray(r.ms2_mzs, float), it=np.asarray(r.ms2_normalized_intensities, float), prec=float(r.precursor_mz),
                                                                     adduct=r.adduct, positive=(r.ionization_mode == "positive"), nm=float(r.nm)))
        dump = pickle.load(open(cfg["dump"], "rb"))
        base, pcd, eng = dump["BASE"], dump["PC"], dump["ENG"]
        lists = {mid: {"PC": (pcd.get(mid) or {}).get("pc", []), "ENG": ((eng.get(mid) or {}).get("smiles") or [])[:40], "BASE": list((base.get(mid) or [[]])[0][:60])} for mid in spectra}
        form_of = dump.get("FORM", {})
        mids = sorted(spectra)
        if cfg.get("order") == "lib_max":
            mids = sorted(mids, key=lambda m: (base.get(m) or [None, None, 1.0])[2])
        if cfg.get("mids") is not None:             # EXP025: an explicit molecule list (the notebook passes the molecules without an [M+H]+ spectrum)
            keep = set(map(str, cfg["mids"]))
            mids = [m for m in mids if m in keep]
        if cfg.get("lib_gate") is not None:        # library-confident molecules (lib_max >= gate) are left to R: no candidates, no GPU time
            mids = [m for m in mids if (base.get(m) or [None, None, 0.0])[2] < cfg["lib_gate"]]
        if cfg.get("max_molecules"):
            mids = mids[: cfg["max_molecules"]]
        receipt["molecules"] = len(mids)
        t = time.time()
        logits = logits_for(cfg, te, mids) if cfg["scorer"] == "FPM" else {}
        receipt["phases"]["logits_s"] = round(time.time() - t, 1)
        log("logits", len(logits), "molecules")
        prep_all, results = {}, {}
        group = cfg.get("group", 8)
        t_prep = t_run = 0.0
        stopped = False
        with Pool(cfg["workers"], initializer=init_a, initargs=(cfg, spectra, lists, form_of, logits)) as pool:
            it = pool.imap(prepare, mids, chunksize=1)
            batch = []
            done = 0
            while True:
                t = time.time()
                try:
                    p = next(it)
                except StopIteration:
                    p = None
                if p is not None:
                    t_prep += time.time() - t
                    if "error" in p:
                        receipt["errors"][p["mid"]] = p["error"]
                        receipt["failed_open"] += 1
                        receipt["per_molecule"][p["mid"]] = {k_: p.get(k_) for k_ in ("error", "n_all", "n_cat", "n_cat_plus")}
                    else:
                        batch.append(p); receipt["prepared"] += 1
                if (p is None and batch) or len(batch) >= group:
                    if time.time() > deadline - 30:
                        stopped = True
                        break
                    pr = {b_["mid"]: b_ for b_ in batch}
                    items, sids = spectrum_items(te[te.molecule_id.astype(str).isin(list(pr))], pr, cfg.get("max_spectra", 4), cfg.get("runner_adducts"))
                    t = time.time()
                    if True:                                # the NC stage always runs the Mirror
                        scores, meta, tail = run_runner(cfg, items, out_dir / "work", deadline - time.time() - 10)
                    else:                                   # FP-first variant: the list is ordered by fingerprint + prior only (no Mirror stage here; the notebook's own forward stages score the list)
                        scores, meta, tail = {}, {"status": "ok", "n_pred": 0}, ""
                    t_run += time.time() - t
                    if meta.get("status") not in ("ok",) and not scores:
                        receipt["errors"]["runner"] = (meta.get("status"), tail[-300:])
                    for mid, b_ in pr.items():
                        try:
                            results[mid] = combine(b_, scores, sids.get(mid, []), cfg)
                            receipt["scored"] += 1
                            receipt["per_molecule"][mid] = {k_: results[mid][k_] for k_ in ("n_all", "n_cat", "n_cat_plus", "n_scored", "n_sp", "n_sp_covered", "has_fwd", "fwd_coverage")}
                        except Exception as e:
                            receipt["errors"][mid] = "combine " + repr(e)[:200]; receipt["failed_open"] += 1
                    batch = []
                    log(f"scored {receipt['scored']}/{len(mids)}  prep {t_prep:.0f}s run {t_run:.0f}s runner status {meta.get('status')} n_pred {meta.get('n_pred')}")
                    if meta.get("status") == "budget":
                        stopped = True
                        break
                if p is None:
                    break
            pool.terminate()
        receipt["not_reached"] = len(mids) - receipt["scored"] - receipt["failed_open"]
        receipt["phases"].update(prep_wait_s=round(t_prep, 1), runner_s=round(t_run, 1))
        receipt["stopped_by_budget"] = stopped
        (out_dir / "nc_lists.json").write_text(json.dumps(results))
    except BaseException as e:   # never raise out of the stage: R's lists stay
        receipt["fatal"] = repr(e)[:400]; receipt["tb"] = traceback.format_exc()[-1500:]
        log("FATAL (fail open):", receipt["fatal"])
    receipt["total_s"] = round(time.time() - T0, 1)
    (out_dir / "nc_receipt.json").write_text(json.dumps(receipt, indent=1, default=str))
    return receipt


if __name__ == "__main__":
    cfg = json.loads(Path(sys.argv[1]).read_text())
    r = main(cfg)
    log("done", {k: r.get(k) for k in ("molecules", "prepared", "scored", "failed_open", "not_reached", "total_s", "fatal")})
