"""EXP023 class-3 generation stage (standalone; runs in the Kaggle notebook as a subprocess and locally on BENCH / dev sets).

For every molecule: formula hypotheses (EXP020 Part A score, frozen) -> seeds (variant) -> forward biosynthetic edits that land on a hypothesis formula -> ECFP4 f.z + edit-prior prefilter ->
official-key novelty filter (not in the structure universe, not in R's lists or the engines' lists) -> pool of <= N_GEN novel candidates -> per-spectrum Mirror scores (exp020-mirror-v2 runner)
-> scorer z(Mirror) + w_f z(f.z) + w_p z(NP prior) + w_e log(edit prior) -> optional GLACIER re-rank of the top K -> top lists.
Writes gen_lists.json (top lists per molecule) and gen_receipt.json. FAIL OPEN: a molecule that errors or is not reached before the stage budget simply has no entry (the probe then submits
the placeholder, R is untouched) and is counted in the receipt; the script never raises out of main(). Labels are never read.

    python gen_stage.py CONFIG.json
Variants: V1 forward edits of R top 10 / engine tops / analogues; V2 reverse-edit NP seeds; V3 V2 + PubChem seeds; V4 GA (genetic search, see ga.py) over V1 u V2 seeds; V5 V1 u V2 plus a second edit.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import pickle
import sys
import time
import traceback
import multiprocessing as mp
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import genlib as G  # noqa: E402
import mf_stage as MF  # noqa: E402  (EXP020: formula hypotheses, spectrum items, runner call, FPNet logits; same file as the EXP020 notebooks used)

T0 = time.time()
_W: dict = {}
VARIANTS = ("V1", "V2", "V3", "V4", "V5")
DEFAULTS = dict(variant="V1", n_gen=1000, n_pre=1500, seed_np_per_edit=60, seed_pc_per_edit=40, seed_pre_cap=2000, seed_pc_pre_cap=600, max_products=60000, key_timeout=5, topk_out=50,
                weights=dict(mirror=1.0, glacier=0.5, fz=0.5, np=0.25, edit=0.1), glacier_k=100, v5_second_top=50, analog_k=6, analog_min_sim=0.2, edits="v1.0", max_spectra=2, pre_edit_w=0.5,
                row_mask=None, record_pool=False, record_products=False, group=8, agg="mean", order="lib_max",
                np_floor=G.NP_FLOOR, ga_generations=4, ga_parents=20, ga_children=120, ga_n0=400, ga_crossover_pairs=6)


def log(*a):
    print(f"[gen {time.time() - T0:7.1f}s]", *a, flush=True)


# ------------------------------------------------------------------------------------------------------------------------------- worker side
def init_worker(cfg, spectra, lists, form_of, logits, dump_extra):
    """Pool initializer. An exception here would make multiprocessing respawn workers forever, so it is recorded and every molecule then fails open with that error."""
    try:
        _init_worker(cfg, spectra, lists, form_of, logits, dump_extra)
    except BaseException as e:   # noqa: BLE001
        _W["init_error"] = repr(e)[:300] + " | " + traceback.format_exc()[-500:]


def _init_worker(cfg, spectra, lists, form_of, logits, dump_extra):
    MF.init_a(cfg, spectra, lists, form_of, logits)
    chem = MF._G["chem"]
    edits = dict(G.EDITS_V10)
    if cfg["edits"] == "v1.1":
        edits.update(G.EDITS_V11)
    mask = np.load(cfg["row_mask"], mmap_mode="r") if cfg.get("row_mask") else None
    U = G.UniverseView(cfg["universe"], row_mask=mask, formulas=MF._G["U"].formulas)
    keys = np.load(cfg["keys_sorted"], mmap_mode="r")
    sys.path.insert(0, str(Path(cfg["np_model"])))
    import npscorer
    _W.update(cfg=cfg, spectra=spectra, logits=logits, chem=chem, edits=edits, U=U, K=G.KeySet(keys), extra=dump_extra, np_fs=npscorer.readNPModel(str(Path(cfg["np_model"]) / "publicnp.model.bin")),
              npscorer=npscorer, priors=json.loads(Path(cfg["edit_prior"]).read_text())["prior"])
    bits = _W["cfg_bits"] = MF._G["bits"]
    _W["sel_e"] = np.flatnonzero(bits < 4096)
    _W["raw_e"] = bits[_W["sel_e"]]


def fz_ecfp4(smiles, z_):
    """FPNet f.z restricted to the ECFP4 block (cheap): sum over the selected ECFP4 bits of fingerprint bit * logit."""
    chem = _W["chem"]
    Chem = chem._rdkit()["Chem"]
    gen = chem._fp_gens()["ecfp4"]
    z_e = z_[_W["sel_e"]]
    out = np.full(len(smiles), -np.inf, np.float32)
    for i, s in enumerate(smiles):
        m = Chem.MolFromSmiles(s)
        if m is not None:
            out[i] = float((gen.GetFingerprintAsNumPy(m)[_W["raw_e"]].astype(np.float32) * z_e).sum())
    return out


def fz_full(smiles, z_):
    chem, bits = _W["chem"], _W["cfg_bits"]
    out = np.full(len(smiles), -np.inf, np.float32)
    for i, s in enumerate(smiles):
        fp = chem.raw_fingerprint(s)
        if fp is not None:
            out[i] = float((fp[bits].astype(np.float32) * z_).sum())
    return out


def np_prior(smiles):
    out = np.full(len(smiles), np.nan, np.float32)
    ns, fs = _W["npscorer"], _W["np_fs"]
    for i, s in enumerate(smiles):
        m = G.Chem.MolFromSmiles(s)
        if m is not None:
            try:
                out[i] = ns.scoreMol(m, fs)
            except Exception:
                pass
    return out


def select_hypotheses(h):
    """Part A rule: cumulative posterior >= .99, at most 3 formulas (as mf_stage.prepare)."""
    s = h.fscore.to_numpy()
    order = np.argsort(-s, kind="stable")
    p = np.exp(s[order] - s[order].max())
    p /= p.sum()
    k = int(min(3, np.searchsorted(np.cumsum(p), 0.99) + 1))
    return [(h.formula.iat[i], G.parse_formula(h.formula.iat[i]), float(p[j])) for j, i in enumerate(order[:k])]


def forward_seeds(mid, cfg):
    """V1 seeds: R's final top 10, engine 1's top 20, engine 2's top 20, engine 1's analogue-library structures (sim >= analog_min_sim, at most analog_k)."""
    ex = _W["extra"]
    seeds, seen = [], set()

    def add(items, tag):
        for s in items:
            if s and s not in seen:
                seen.add(s)
                seeds.append((s, tag, 0.0))

    add((ex["R"].get(mid) or [])[:10], "R")
    add([s.split("|")[0] for s in (ex["BASE"].get(mid) or [[]])[0][:20]], "E1")
    add((ex["ENG"].get(mid) or {}).get("smiles", [])[:20], "E2")
    an = [(sim, s) for sim, s in (ex["AN"].get(mid) or []) if sim >= cfg["analog_min_sim"]][: cfg["analog_k"]]
    add([s for _, s in an], "AN")
    return seeds


def blocked_keys(mid, cfg):
    """Official keys of everything R and the engines already list for this molecule: a generated candidate with one of these keys is not new."""
    ex = _W["extra"]
    smis = list((ex["R"].get(mid) or [])[:25]) + [s.split("|")[0] for s in (ex["BASE"].get(mid) or [[]])[0][:60]] + list((ex["ENG"].get(mid) or {}).get("smiles", [])[:40]) \
        + list(((ex["PC"].get(mid) or {}).get("pc") or [])[:25])
    out = set()
    for s in dict.fromkeys(smis):
        k = G.official_key(s, cfg["key_timeout"])
        if k:
            out.add(k)
    return out


def build_pool(mid):
    """Phase A for one molecule -> dict(mid, smiles, features...) or dict(mid, error)."""
    t0 = time.time()
    if "init_error" in _W:
        return dict(mid=mid, error="worker init failed: " + _W["init_error"])
    cfg = _W["cfg"]
    try:
        if cfg.get("oracle_formulas"):      # DEV DIAGNOSTIC ONLY (never in a probe): the formula hypotheses are given, isolating the generator and scorer from Part A's recall
            hyps = [(f, G.parse_formula(f), 1.0) for f in cfg["oracle_formulas"].get(mid, [])]
            if not hyps:
                return dict(mid=mid, error="no oracle formula")
        else:
            r = MF.formula_scores(mid)
            if r is None:
                return dict(mid=mid, error="no window / formulas")
            h, _a, _b, _target = r
            hyps = select_hypotheses(h)
        targets = {hf: c for hf, c, _p in hyps}
        z_ = _W["logits"].get(mid)
        if z_ is None:
            return dict(mid=mid, error="no logits")
        deadline = t0 + cfg.get("mol_budget_s", 240)
        v = cfg["variant"]
        edits, priors, U = _W["edits"], _W["priors"], _W["U"]
        stats = {"formulas": [hf for hf, _c, _p in hyps]}
        seeds = []
        tags = {}
        if v in ("V1", "V4", "V5"):
            f_seeds = forward_seeds(mid, cfg)
            seeds += f_seeds
            stats["fwd_seeds"] = len(f_seeds)
        fz_seed = lambda smis: fz_ecfp4(smis, z_)    # noqa: E731
        if v in ("V2", "V3", "V4", "V5"):
            rs, rst = G.reverse_seeds(U, hyps, edits, "np", fz_seed, cfg["seed_np_per_edit"], cfg["seed_pre_cap"], "RN", deadline)
            seeds += rs
            stats["rev_np"] = rst
        if v == "V3":
            rs, rst = G.reverse_seeds(U, hyps, edits, "pubchem", fz_seed, cfg["seed_pc_per_edit"], cfg["seed_pc_pre_cap"], "RP", deadline)
            seeds += rs
            stats["rev_pubchem"] = rst
        products = G.expand_seeds(seeds, targets, priors, edits, deadline, limit=60)
        stats["seeds"] = len(seeds)
        stats["products_1edit"] = len(products)
        if v == "V5":
            for smi, rec in second_edit(f_seeds, targets, hyps, z_, edits, priors, cfg, deadline, stats).items():
                if smi not in products:
                    products[smi] = rec
        if not products:
            return dict(mid=mid, error="no products", stats=stats)
        smis = list(products)
        if len(smis) > cfg["max_products"]:
            smis = smis[: cfg["max_products"]]
        fz1 = fz_ecfp4(smis, z_)
        lp = np.array([products[s]["lp"] for s in smis], np.float64)
        pre = G.z(np.where(np.isfinite(fz1), fz1, np.nan)) + cfg["pre_edit_w"] * G.z(lp)
        order = np.argsort(-pre, kind="stable")
        ordered = [smis[i] for i in order]
        blocked = blocked_keys(mid, cfg)
        kept, nstats = G.novelty_pass(ordered, _W["K"], blocked, cfg["n_gen"], cfg["n_pre"], cfg["key_timeout"])
        stats["novelty"] = nstats
        if not kept:
            return dict(mid=mid, error="no novel candidates", stats=stats)
        ksmi = [s for s, _ in kept]
        npp = np_prior(ksmi)
        keep_np = G.np_floor_mask(npp, cfg["np_floor"])
        stats["np_floor_dropped"] = int((~keep_np).sum())
        if not keep_np.all():
            kept = [kp for kp, ok in zip(kept, keep_np) if ok]
            ksmi = [s for s, _ in kept]
            npp = npp[keep_np]
        if not kept:
            return dict(mid=mid, error="no candidates above the NP-likeness floor", stats=stats)
        fz = fz_full(ksmi, z_)
        recs = [products[s] for s in ksmi]
        return dict(mid=mid, smiles=ksmi, keys=[k for _, k in kept], fz=fz, np=npp, edit_lp=np.array([r_["lp"] for r_ in recs], np.float32), edit=[r_["edit"] for r_ in recs],
                    tags=["+".join(sorted(r_["tags"])) for r_ in recs], seed=[r_["seed"] for r_ in recs], formulas=stats["formulas"], n_products=len(products), stats=stats, secs=round(time.time() - t0, 2),
                    products=(list(products)[:60000] if cfg.get("record_products") else None), r_smiles=list((_W["extra"]["R"].get(mid) or [])[:3]))
    except Exception as e:
        return dict(mid=mid, error=repr(e)[:300], tb=traceback.format_exc()[-800:])


def second_edit(f_seeds, targets, hyps, z_, edits, priors, cfg, deadline, stats):
    """V5: two forward edits from the forward seeds (R / engine / analogue structures). For every hypothesis formula F and edit e2, first-edit products of formula F - delta_e2
    (the top v5_second_top per intermediate formula by ECFP4 f.z + edit prior) get edit e2 applied; only edits that land on F produce candidates."""
    inter = {}
    for hf, counts, _p in hyps:
        for name, (_fw, _rv, delta) in edits.items():
            g = G.shift_formula(counts, delta, -1)
            if g is not None and sum(g.values()):
                inter[G.hill(g)] = g
    first = G.expand_seeds(f_seeds, inter, priors, edits, deadline, limit=60)
    by_formula = {}
    for smi, rec in first.items():
        by_formula.setdefault(rec["formula"], []).append(smi)
    second_seeds = []
    for hf, smis in by_formula.items():
        fz1 = fz_ecfp4(smis, z_)
        lp = np.array([first[x]["lp"] for x in smis], np.float64)
        sc = G.z(np.where(np.isfinite(fz1), fz1, np.nan)) + cfg["pre_edit_w"] * G.z(lp)
        for i in np.argsort(-sc, kind="stable")[: cfg["v5_second_top"]]:
            second_seeds.append((smis[i], "T2", first[smis[i]]["lp"]))
    out = G.expand_seeds(second_seeds, targets, priors, edits, deadline, limit=60)
    stats["v5_intermediates"] = len(first)
    stats["v5_second_seeds"] = len(second_seeds)
    stats["v5_products_2edit"] = len(out)
    return out


def ga_task(args):
    """One GA generation for one molecule (worker side): mutate / cross the parents, novelty-filter, featurise. Returns children as a pool-like dict, or dict(mid, error)."""
    mid, parents, parent_lp, existing, n_children, seed, formulas = args
    t0 = time.time()
    if "init_error" in _W:
        return dict(mid=mid, error="worker init failed")
    cfg = _W["cfg"]
    try:
        z_ = _W["logits"].get(mid)
        targets = {hf: G.parse_formula(hf) for hf in formulas}
        rng = np.random.default_rng(int(hashlib.md5(f"{mid}:{seed}".encode()).hexdigest()[:8], 16))
        edits, priors = _W["edits"], _W["priors"]
        deadline = t0 + cfg.get("mol_budget_s", 240)
        kids: dict = {}
        per_parent = max(2, int(np.ceil(1.5 * n_children / max(len(parents), 1))))
        for ps in parents:
            for c, rec in G.mutate(ps, targets, priors, rng, edits, max_children=per_parent, deadline=deadline).items():
                if c not in existing and c not in kids:
                    rec["lp"] = parent_lp.get(ps, 0.0)
                    kids[c] = rec
        npairs = cfg["ga_crossover_pairs"]
        top = parents[:8]
        for _ in range(npairs):
            if len(top) < 2:
                break
            a, b = rng.choice(len(top), 2, replace=False)
            for c, rec in G.crossover(top[a], top[b], targets, rng).items():
                if c not in existing and c not in kids:
                    rec["lp"] = 0.5 * (parent_lp.get(top[a], 0.0) + parent_lp.get(top[b], 0.0))
                    kids[c] = rec
        if not kids:
            return dict(mid=mid, error="no children")
        smis = list(kids)
        fz1 = fz_ecfp4(smis, z_)
        lp = np.array([kids[x]["lp"] for x in smis], np.float64)
        pre = G.z(np.where(np.isfinite(fz1), fz1, np.nan)) + cfg["pre_edit_w"] * G.z(lp)
        ordered = [smis[i] for i in np.argsort(-pre, kind="stable")]
        blocked = blocked_keys(mid, cfg)
        kept, nstats = G.novelty_pass(ordered, _W["K"], blocked | set(existing_keys_of(existing)), n_children, 2 * n_children, cfg["key_timeout"])
        if not kept:
            return dict(mid=mid, error="no novel children", stats=nstats)
        ksmi = [x for x, _ in kept]
        npp = np_prior(ksmi)
        keep_np = G.np_floor_mask(npp, cfg["np_floor"])
        kept = [kp for kp, ok in zip(kept, keep_np) if ok]
        if not kept:
            return dict(mid=mid, error="no children above the NP-likeness floor", stats=nstats)
        ksmi = [x for x, _ in kept]
        npp = npp[keep_np]
        recs = [kids[x] for x in ksmi]
        return dict(mid=mid, smiles=ksmi, keys=[k for _, k in kept], fz=fz_full(ksmi, z_), np=npp, edit_lp=np.array([r_["lp"] for r_ in recs], np.float32), edit=[r_["edit"] for r_ in recs],
                    tags=["+".join(sorted(r_["tags"])) for r_ in recs], stats=nstats, secs=round(time.time() - t0, 2))
    except Exception as e:
        return dict(mid=mid, error=repr(e)[:300], tb=traceback.format_exc()[-800:])


def existing_keys_of(existing):
    """Keys of already pooled candidates are passed through `existing` as a dict {smiles: key}; the novelty pass must not return them again."""
    return [k for k in existing.values() if k] if isinstance(existing, dict) else []


# ------------------------------------------------------------------------------------------------------------------------------- main process side
def new_state(p):
    n = len(p["smiles"])
    return dict(mid=p["mid"], smiles=list(p["smiles"]), keys=list(p["keys"]), fz=np.asarray(p["fz"], np.float64), np=np.asarray(p["np"], np.float64), edit_lp=np.asarray(p["edit_lp"], np.float64),
                edit=list(p["edit"]), tags=list(p["tags"]), mir=np.full(n, np.nan), formulas=p["formulas"], n_products=p["n_products"], stats=p["stats"], n_sp=0, n_sp_cov=0, ga=[],
                products=p.get("products"), r_smiles=p.get("r_smiles") or [], r_mir=np.full(len(p.get("r_smiles") or []), np.nan))


def extend_state(st, c):
    st["smiles"] += c["smiles"]
    st["keys"] += c["keys"]
    st["fz"] = np.concatenate([st["fz"], np.asarray(c["fz"], np.float64)])
    st["np"] = np.concatenate([st["np"], np.asarray(c["np"], np.float64)])
    st["edit_lp"] = np.concatenate([st["edit_lp"], np.asarray(c["edit_lp"], np.float64)])
    st["edit"] += c["edit"]
    st["tags"] += c["tags"]
    st["mir"] = np.concatenate([st["mir"], np.full(len(c["smiles"]), np.nan)])


def mirror_into(states, new_idx, te, cfg, work, budget_s, with_r=False):
    """Mirror-score candidates new_idx[mid] (index lists) of the given states in one runner call; fills st['mir'] in place. with_r also scores R's top 3 (st['r_smiles']) in the same call
    (detector feature: R's forward fit against the best generated candidate's). Returns (meta, tail)."""
    prep = {mid: {"mid": mid, "smiles": [states[mid]["smiles"][i] for i in idx] + (list(states[mid]["r_smiles"]) if with_r else [])} for mid, idx in new_idx.items() if idx}
    if not prep:
        return {"status": "ok", "n_pred": 0}, ""
    items, sids = MF.spectrum_items(te[te.molecule_id.astype(str).isin(list(prep))], prep, cfg["max_spectra"], None)
    if cfg.get("forward", True):
        scores, meta, tail = MF.run_runner(dict(cfg, workers=cfg.get("runner_workers", cfg["workers"])), items, work / "work", budget_s)
    else:                               # no-forward rehearsal: the scorer drops the Mirror term (all NaN)
        scores, meta, tail = {}, {"status": "ok", "n_pred": 0}, ""
    for mid, pr in prep.items():
        st, idx = states[mid], new_idx[mid]
        ss = sids.get(mid, [])
        S = np.full((len(pr["smiles"]), len(ss)), np.nan)
        for j, sid in enumerate(ss):
            row = scores.get(f"{mid}|{sid}", {})
            S[:, j] = [np.nan if row.get(sm) is None else row[sm] for sm in pr["smiles"]]
        with np.errstate(all="ignore"):
            mir = np.nanmean(S, axis=1) if cfg["agg"] == "mean" else np.nanmax(S, axis=1)
        st["mir"][np.asarray(idx)] = mir[: len(idx)]
        if with_r and len(mir) > len(idx):
            st["r_mir"] = mir[len(idx):]
        st["n_sp"] = max(st["n_sp"], len(ss))
        st["n_sp_cov"] = max(st["n_sp_cov"], int((~np.isnan(S).all(axis=0)).sum()) if S.size else 0)
    return meta, tail


def rank_state(st, cfg):
    parts = {"mirror": st["mir"], "fz": np.where(np.isfinite(st["fz"]), st["fz"], np.nan), "np": st["np"], "edit": st["edit_lp"]}
    total = G.combine_scores(parts, dict(cfg["weights"]))
    return total, np.argsort(-total, kind="stable")


def result_of(st, cfg, glacier=None):
    """The molecule's output: top lists after the scorer and the optional GLACIER re-rank of the top K."""
    total, order = rank_state(st, cfg)
    gl_used = False
    if glacier is not None and cfg["weights"].get("glacier") and glacier.get(st["mid"]):
        top = order[: cfg["glacier_k"]]
        g = np.array([glacier[st["mid"]].get(st["smiles"][i], np.nan) for i in top], np.float64)
        if np.isfinite(g).mean() >= 0.5:
            zz = G.z(g)
            zz[~np.isfinite(g)] = float(np.nanmin(zz[np.isfinite(g)]))
            total2 = total[top] + cfg["weights"]["glacier"] * zz
            order = np.concatenate([top[np.argsort(-total2, kind="stable")], order[cfg["glacier_k"]:]])
            total = total.copy()
            total[top] = total2
            gl_used = True
    top = order[: cfg["topk_out"]]
    out = dict(smiles=[st["smiles"][i] for i in top], keys=[st["keys"][i] for i in top], score=[float(total[i]) for i in top], edit=[st["edit"][i] for i in top], tags=[st["tags"][i] for i in top],
               n_pool=int(len(st["smiles"])), n_sp=int(st["n_sp"]), n_sp_covered=int(st["n_sp_cov"]), mirror_cov=round(float(np.isfinite(st["mir"]).mean()), 4), glacier_used=gl_used,
               formulas=st["formulas"], n_products=st["n_products"], stats=st["stats"], ga=st["ga"], r_mirror=[None if not np.isfinite(x) else float(x) for x in st["r_mir"]],
               gen_mirror_top=[None if not np.isfinite(st["mir"][i]) else float(st["mir"][i]) for i in top[:5]],
               gen_fz_top=[None if not np.isfinite(st["fz"][i]) else float(st["fz"][i]) for i in top[:5]], pool_mirror_mean=(None if not np.isfinite(st["mir"]).any() else float(np.nanmean(st["mir"]))),
               pool_mirror_std=(None if not np.isfinite(st["mir"]).any() else float(np.nanstd(st["mir"]))))
    if cfg.get("record_products") and st.get("products") is not None:
        out["products"] = st["products"]
    if cfg.get("record_pool"):
        fin = lambda a: [None if not np.isfinite(x) else float(x) for x in a]    # noqa: E731
        out["pool"] = dict(smiles=st["smiles"], keys=st["keys"], mirror=fin(st["mir"]), fz=fin(st["fz"]), np=fin(st["np"]), edit_lp=[float(x) for x in st["edit_lp"]], edit=st["edit"], tags=st["tags"])
    return out


def run_glacier(cfg, te, states, work, budget_s):
    """GLACIER ([M+H]+ / [M+Na]+ spectra only) on each molecule's top glacier_k pre-ranked candidates. Returns {mid: {smiles: mean score}}."""
    sub = {}
    for mid, st in states.items():
        _t, order = rank_state(st, cfg)
        sub[mid] = dict(mid=mid, smiles=[st["smiles"][i] for i in order[: cfg["glacier_k"]]])
    items, sids = MF.spectrum_items(te[te.molecule_id.astype(str).isin(list(sub))], sub, cfg.get("max_spectra_glacier", 3), ["[M+H]+", "[M+Na]+"])
    if not items:
        return {}
    gcfg = dict(cfg, runner_ckpt=cfg["glacier_ckpt"], runner_adducts=["[M+H]+", "[M+Na]+"])
    scores, meta, _tail = MF.run_runner(dict(gcfg, workers=cfg.get("runner_workers", cfg["workers"])), items, work / "work_glacier", budget_s)
    out = {}
    for mid, ss in sids.items():
        arr = {}
        for sm in sub[mid]["smiles"]:
            vals = [scores.get(f"{mid}|{sid}", {}).get(sm) for sid in ss]
            vals = [x for x in vals if x is not None]
            if vals:
                arr[sm] = float(np.mean(vals))
        out[mid] = arr
    return out


def main(cfg: dict) -> dict:
    cfg = {**DEFAULTS, **cfg}
    if cfg["variant"] == "V4" and "n_gen_set" not in cfg:
        cfg["n_gen"] = cfg["ga_n0"]
    out_dir = Path(cfg["out"])
    out_dir.mkdir(parents=True, exist_ok=True)
    receipt = dict(stage="exp023-gen-stage", variant=cfg["variant"], started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), budget_s=cfg["budget_s"], n_gen=cfg["n_gen"], n_pre=cfg["n_pre"],
                   weights=cfg["weights"], molecules=0, pooled=0, scored=0, failed_open=0, not_reached=0, errors={}, phases={}, genlib_version=G.GENLIB_VERSION, edits=cfg["edits"], ga={})
    deadline = T0 + cfg["budget_s"]
    results: dict = {}
    try:
        te = pd.read_parquet(cfg["test"])
        sys.path.insert(0, cfg["v3code"])
        from casmi import chem
        te = te.copy()
        te["nm"] = chem.neutral_mass(te.precursor_mz.values.astype(float), te.adduct.values)
        spectra = {}
        for r in te.itertuples(index=False):
            spectra.setdefault(str(r.molecule_id), []).append(dict(mz=np.asarray(r.ms2_mzs, float), it=np.asarray(r.ms2_normalized_intensities, float), prec=float(r.precursor_mz), adduct=r.adduct,
                                                                     positive=(r.ionization_mode == "positive"), nm=float(r.nm)))
        dump = pickle.load(open(cfg["dump"], "rb"))
        base, pcd, eng = dump["BASE"], dump["PC"], dump["ENG"]
        extra = dict(BASE=base, PC=pcd, ENG=eng, R=dump["R"], AN=dump.get("AN", {}))
        lists = {mid: {"PC": (pcd.get(mid) or {}).get("pc", []), "ENG": ((eng.get(mid) or {}).get("smiles") or [])[:40], "BASE": list((base.get(mid) or [[]])[0][:60])} for mid in spectra}
        form_of = dump.get("FORM", {})
        mids = sorted(spectra)
        if cfg["order"] == "lib_max":
            mids = sorted(mids, key=lambda m: (base.get(m) or [None, None, 1.0])[2])
        if cfg.get("only"):
            keep = set(cfg["only"])
            mids = [m for m in mids if m in keep]
        if cfg.get("max_molecules"):
            mids = mids[: cfg["max_molecules"]]
        receipt["molecules"] = len(mids)
        t = time.time()
        logits = MF.logits_for(cfg, te, mids)
        receipt["phases"]["logits_s"] = round(time.time() - t, 1)
        log("logits", len(logits), "molecules")
        states: dict = {}
        group = cfg["group"]
        t_prep = t_run = t_gl = 0.0
        stopped = False
        wcfg = {**cfg, "mol_budget_s": cfg.get("mol_budget_s", 240)}

        def drain(it, handle, label):
            """Consume a pool iterator in groups of `group`; handle(batch) scores a group. Returns True when the stage budget stopped it."""
            nonlocal t_prep
            batch = []
            while True:
                t = time.time()
                try:
                    p = it.next(timeout=30)         # unordered, bounded wait: a worker stuck in a non-interruptible RDKit call loses its molecule, not the stage
                except StopIteration:
                    p = None
                except mp.TimeoutError:
                    if time.time() > deadline - 60:
                        return True
                    continue
                if p is not None:
                    t_prep += time.time() - t
                    if "error" in p:
                        receipt["errors"][f"{label}:{p['mid']}"] = p["error"]
                        receipt["failed_open"] += int(label == "pool")
                    else:
                        batch.append(p)
                if (p is None and batch) or len(batch) >= group:
                    if time.time() > deadline - 60:
                        return True
                    if handle(batch):
                        return True
                    batch = []
                if p is None:
                    return False

        def handle_pool(batch):
            nonlocal t_run
            new = {}
            for p in batch:
                st = new_state(p)
                new[p["mid"]] = st
                receipt["pooled"] += 1
            t = time.time()
            meta, tail = mirror_into(new, {m: list(range(len(s["smiles"]))) for m, s in new.items()}, te, cfg, out_dir, deadline - time.time() - 10, with_r=True)
            t_run += time.time() - t
            if meta.get("status") not in ("ok",) and not np.isfinite(next(iter(new.values()))["mir"]).any():
                receipt["errors"]["runner"] = (meta.get("status"), tail[-300:])
            states.update(new)
            receipt["scored"] += len(new)
            log(f"scored {receipt['scored']}/{len(mids)}  prep {t_prep:.0f}s run {t_run:.0f}s runner status {meta.get('status')} n_pred {meta.get('n_pred')}")
            return meta.get("status") == "budget"

        with Pool(cfg["workers"], initializer=init_worker, initargs=(wcfg, spectra, lists, form_of, logits, extra)) as pool:
            stopped = drain(pool.imap_unordered(build_pool, mids, chunksize=1), handle_pool, "pool")
            if cfg["variant"] == "V4" and states and not stopped:
                for gen in range(1, cfg["ga_generations"] + 1):
                    if time.time() > deadline - 300:
                        stopped = True
                        break
                    tasks = []
                    for mid, st in states.items():
                        total, order = rank_state(st, cfg)
                        top = [st["smiles"][i] for i in order[: cfg["ga_parents"]]]
                        tasks.append((mid, top, {st["smiles"][i]: float(st["edit_lp"][i]) for i in order[: cfg["ga_parents"]]}, dict(zip(st["smiles"], st["keys"])), cfg["ga_children"], gen, st["formulas"]))
                    added = [0]

                    def handle_ga(batch):
                        nonlocal t_run
                        new_idx = {}
                        for c in batch:
                            st = states[c["mid"]]
                            n0 = len(st["smiles"])
                            extend_state(st, c)
                            new_idx[c["mid"]] = list(range(n0, len(st["smiles"])))
                            st["ga"].append({"gen": gen, "children": len(c["smiles"]), "novelty": c.get("stats")})
                            added[0] += len(c["smiles"])
                        t = time.time()
                        meta, _tail = mirror_into(states, new_idx, te, cfg, out_dir, deadline - time.time() - 10)
                        t_run += time.time() - t
                        return meta.get("status") == "budget"

                    stopped = drain(pool.imap_unordered(ga_task, tasks, chunksize=1), handle_ga, f"ga{gen}")
                    receipt["ga"][f"gen{gen}"] = {"children": added[0], "molecules": len(tasks)}
                    log(f"GA generation {gen}: {added[0]} children over {len(tasks)} molecules, run {t_run:.0f}s")
                    if stopped:
                        break
            pool.terminate()
        glacier = None
        if cfg.get("glacier_ckpt") and cfg["weights"].get("glacier") and states and time.time() < deadline - 120:
            t = time.time()
            glacier = run_glacier(cfg, te, states, out_dir, max(60.0, deadline - time.time() - 30))
            t_gl = time.time() - t
        for mid, st in states.items():
            try:
                results[mid] = result_of(st, cfg, glacier)
            except Exception as e:
                receipt["errors"][f"final:{mid}"] = repr(e)[:200]
        receipt["not_reached"] = len(mids) - receipt["scored"] - receipt["failed_open"]
        receipt["phases"].update(prep_wait_s=round(t_prep, 1), runner_s=round(t_run, 1), glacier_s=round(t_gl, 1))
        receipt["stopped_by_budget"] = stopped
        receipt["glacier_molecules"] = sum(1 for r in results.values() if r.get("glacier_used"))
        (out_dir / "gen_lists.json").write_text(json.dumps(results))
    except BaseException as e:   # never raise out of the stage: R's lists stay, the probe submits placeholders
        receipt["fatal"] = repr(e)[:400]
        receipt["tb"] = traceback.format_exc()[-1500:]
        log("FATAL (fail open):", receipt["fatal"])
        if results:
            try:
                (out_dir / "gen_lists.json").write_text(json.dumps(results))
            except Exception:
                pass
    receipt["total_s"] = round(time.time() - T0, 1)
    (out_dir / "gen_receipt.json").write_text(json.dumps(receipt, indent=1, default=str))
    return receipt


if __name__ == "__main__":
    cfg_in = json.loads(Path(sys.argv[1]).read_text())
    r = main(cfg_in)
    log("done", {k: r.get(k) for k in ("variant", "molecules", "pooled", "scored", "failed_open", "not_reached", "total_s", "fatal")})
