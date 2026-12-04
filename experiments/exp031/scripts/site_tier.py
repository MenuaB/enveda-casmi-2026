"""EXP031 SITE, tier form: the library step's candidates of a molecule, re-ordered by the measured spectrum of their parents.

Every row of the library is one transform of a parent structure of the candidate pool. When that parent has [M+H]+ TRAINING spectra, the parent's measured
spectrum can be transferred onto the row (site_transfer.py: a peak moves only when its fragment holds the changed position) and compared with the query.
The tier's own parent-spectrum evidence is a modified cosine, which cannot tell two positions of one group apart.

For a molecule with a positive [M+H]+ query spectrum:
  1. the rows of the step's record are looked up in the library (by mass window and SMILES) and given their parent (the parent file);
  2. each parent with training spectra gets a site-blind value (the query against its spectrum, every peak free to stay or move);
  3. the rows of the `top_parents` best parents get the site-aware cosine;
  4. the best row is promoted when its cosine is at least `min_score`, leads the runner-up row by at least `min_gap`, and leads by the same gap every one
     of the pipeline's own first `tower_n` answers that maps onto the same parent (an answer the pipeline already holds, scored on the same evidence,
     must lose clearly; a row whose structure is already in the pipeline's list is never promoted):
       pos 0        it becomes the record's first new candidate (its own tier score kept)
       pos 1        it becomes the second new candidate (the tier's own first keeps its place and its chance at ranks 1-2)
       'rank2'      first, with its tier score lifted to just under the merge rule's rank-1 threshold (it takes rank 2 where the rule allows); when the
                    tier's own first new candidate would itself enter rank 1 or 2 by the rule, that one stays first and the promoted row follows it
Nothing else in the record changes. No label is read. The function works on the record in memory, before the cell's merge."""
from __future__ import annotations

import os
import time

import numpy as np

CFG_BASE = {"top_parents": 10, "min_score": 0.5, "min_gap": 0.05, "pos": 1, "tower_n": 5, "cuts": 3, "max_atoms": 70, "min_peaks": 6, "max_query_spectra": 3,
            "max_parent_spectra": 3, "window_da": 0.02, "budget_s": 1500.0}
ORDERED = ("smiles", "keys", "fz", "prior", "pc", "s", "nb", "ps")      # the record's per-candidate lists (vt_core.nb_order's set)


def blind(ST, a_peaks, q_peaks, delta):
    pred = []
    for mz, i in a_peaks:
        pred.append((mz, i * 0.5))
        pred.append((mz + delta, i * 0.5))
    return ST.cosine(q_peaks, ST.merge_peaks(pred))


def query_spectra(test_path, ST, cfg):
    import pandas as pd
    te = pd.read_parquet(test_path, columns=["molecule_id", "adduct", "ionization_mode", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities"])
    te = te[(te.adduct.astype(str) == "[M+H]+") & te.ionization_mode.astype(str).str.lower().str.startswith("pos")]
    out = {}
    for mid, g in te.groupby("molecule_id"):
        pk = [ST.clean(r.ms2_mzs, r.ms2_normalized_intensities, float(r.precursor_mz)) for r in g.itertuples()]
        pk = sorted((p for p in pk if len(p) >= cfg["min_peaks"]), key=len, reverse=True)[:cfg["max_query_spectra"]]
        if pk:
            out[str(mid)] = pk
    return out


def train_spectra(train_path, keys, ST, cfg):
    """{inchikey14: [peak list, ...]} for the wanted keys: positive [M+H]+ rows, the spectra with the most peaks. Read in batches (the table is 3 GB)."""
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    keys = sorted(set(keys))
    out = {}
    if not keys:
        return out
    flt = (pc.field("adduct") == "[M+H]+") & (pc.field("ionization_mode") == "positive") & pc.field("inchikey14").isin(keys)
    sc = ds.dataset(str(train_path)).scanner(columns=["inchikey14", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities", "num_peaks"], filter=flt, batch_size=8192)
    n = cfg["max_parent_spectra"]
    for b in sc.to_batches():
        d = b.to_pydict()
        for k, pm, mz, it, npk in zip(d["inchikey14"], d["precursor_mz"], d["ms2_mzs"], d["ms2_normalized_intensities"], d["num_peaks"]):
            lst = out.setdefault(k, [])
            if len(lst) >= n and npk <= lst[-1][0]:
                continue
            pk = ST.clean(mz, it, float(pm))
            if len(pk) < cfg["min_peaks"]:
                continue
            lst.append((int(npk), pk))
            lst.sort(key=lambda x: -x[0])
            del lst[n:]
    return {k: [p for _, p in v] for k, v in out.items() if v}


def apply(R, test_path, tier_dir, pid_path, pool_path, train_path, ST, cfg, rule=None, tower=None, only=None, log=print):
    """Re-orders the records of R in place; returns the receipt. tower: {molecule id: the pipeline's own list (SMILES)}; rule: the cell's merge rule;
    only: the molecule ids the cell's merge will touch (its stratum; None = all): a record outside it is left alone and not counted."""
    import pandas as pd
    from rdkit import Chem
    from rdkit.Chem import Descriptors

    t0 = time.time()
    rec = {"molecules": len(R), "in_stratum": 0, "with_mh": 0, "with_parent_spectra": 0, "scored": 0, "fired": 0, "promoted": 0, "held_by_pipeline_answer": 0, "already_in_pipeline_list": 0,
           "budget_stop": False, "errors": 0, "details": []}
    tower = tower or {}
    qs = query_spectra(test_path, ST, cfg)
    vmass = np.load(os.path.join(tier_dir, "vt_mass.npy"), mmap_mode="r")
    voff = np.load(os.path.join(tier_dir, "vt_off.npy"), mmap_mode="r")
    vsmi = np.load(os.path.join(tier_dir, "vt_smiles.npy"), mmap_mode="r")
    vpid = np.load(pid_path, mmap_mode="r")
    assert len(vpid) == len(vmass) == len(voff) - 1, "the parent file is not in the library's row order"
    pool = pd.read_parquet(pool_path, columns=["pid", "key", "smiles"])
    pkey = dict(zip(pool.pid.astype(int), pool.key.astype(str)))
    psmi = dict(zip(pool.pid.astype(int), pool.smiles.astype(str)))
    del pool

    # 1. the parent of every record candidate
    par = {}
    for mid, d in R.items():
        mid = str(mid)
        if only is not None and mid not in only:
            continue
        rec["in_stratum"] += 1
        if mid not in qs or not d.get("smiles") or d.get("target") is None:
            continue
        tg = float(d["target"])
        lo, hi = int(np.searchsorted(vmass, tg - cfg["window_da"])), int(np.searchsorted(vmass, tg + cfg["window_da"]))
        off = np.asarray(voff[lo:hi + 1]).astype(np.int64)
        blob = bytes(vsmi[int(off[0]):int(off[-1])]) if hi > lo else b""
        row = {blob[off[i] - off[0]:off[i + 1] - off[0]].decode(): lo + i for i in range(hi - lo)}
        par[mid] = [int(vpid[row[s]]) if s in row else -1 for s in d["smiles"]]
    rec["with_mh"] = len(par)
    need = {pkey[p] for v in par.values() for p in v if p in pkey}
    spec = train_spectra(train_path, need, ST, cfg)
    log(f"[site] {len(par)} molecules with [M+H]+, {len(need)} parent structures, {len(spec)} with training [M+H]+ spectra, {time.time() - t0:.0f} s")

    # 2. the site-aware order
    cache, pmass = {}, {}
    for mid, plist in par.items():
        if time.time() - t0 > cfg["budget_s"]:
            rec["budget_stop"] = True
            break
        try:
            d = R[mid] if mid in R else R[next(k for k in R if str(k) == mid)]
            tg = float(d["target"])
            parents = sorted({p for p in plist if p in pkey and pkey[p] in spec})
            if not parents:
                continue
            rec["with_parent_spectra"] += 1
            bl = {}
            for p in parents:
                if p not in pmass:
                    m = Chem.MolFromSmiles(psmi[p])
                    pmass[p] = (float(Descriptors.ExactMolWt(m)), m.GetNumAtoms()) if m is not None else (None, 0)
                if pmass[p][0] is None or pmass[p][1] > cfg["max_atoms"] or abs(pmass[p][0] - tg) < 0.5:
                    continue
                bl[p] = max((blind(ST, ap, qp, tg - pmass[p][0]), qi, ai) for qi, qp in enumerate(qs[mid]) for ai, ap in enumerate(spec[pkey[p]]))
            site = {}
            for p in sorted(bl, key=lambda x: -bl[x][0])[:cfg["top_parents"]]:
                idx = [i for i, pp in enumerate(plist) if pp == p]
                if p not in cache:
                    cache[p] = ST.Analogue(psmi[p], max_cuts=cfg["cuts"])
                b, qi, ai = bl[p]
                res = ST.score_candidates(cache[p], spec[pkey[p]][ai], qs[mid][qi], [d["smiles"][i] for i in idx])
                for i, (s, _n) in zip(idx, res):
                    if s is not None:
                        site[i] = (float(s), p, float(b))
            if not site:
                continue
            rec["scored"] += 1
            order = sorted(site, key=lambda i: -site[i][0])
            x = order[0]
            sx, gap = site[x][0], site[x][0] - (site[order[1]][0] if len(order) > 1 else 0.0)
            det = {"molecule": mid, "candidate": x + 1, "score": round(sx, 4), "gap": round(gap, 4), "blind": round(site[x][2], 3), "parent": pkey[site[x][1]],
                   "scored_rows": len(site), "promoted": False}
            fire = sx >= cfg["min_score"] and gap >= cfg["min_gap"]
            have = set(k for k in (d.get("tower_keys") or []) if k)
            if fire and d["keys"][x] in have:                          # the pipeline's list holds this structure already: the merge never inserts it twice
                rec["already_in_pipeline_list"] += 1
                det["in_pipeline_list"] = True
                fire = False
            tw = [s for s in (tower.get(mid) or [])[:cfg["tower_n"]] if s and s != "C"]
            if fire and tw:                                            # the pipeline's own first answers on the same parent and the same pair of spectra
                p = site[x][1]
                b, qi, ai = bl[p]
                rt = [r[0] for r in ST.score_candidates(cache[p], spec[pkey[p]][ai], qs[mid][qi], tw)]
                best = max((r for r in rt if r is not None), default=None)
                if best is not None:
                    det["pipeline_best"] = round(float(best), 4)
                    if sx - best < cfg["min_gap"]:
                        rec["held_by_pipeline_answer"] += 1
                        fire = False
            if fire:
                rec["fired"] += 1
                new = [i for i, k in enumerate(d["keys"]) if k not in have]
                front, pos = new[0], cfg["pos"]
                tz = [((f - d["fz_mean"]) / (d.get("fz_sd") or 1.0) if f is not None else -50.0) for f in (d.get("tower_fz") or [])]
                lift = None
                if pos == "rank2" and rule and tz:
                    c1, c = float(rule.get("c1", rule["c"])), float(rule["c"])
                    sf = d["s"][front]
                    if x != front and (sf > tz[0] + c1 or (len(tz) > 1 and sf > tz[1] + c)):
                        to = "after"                                   # the tier's own first new candidate enters rank 1 or 2 by the rule: it stays first
                    else:
                        to, lift = "first", tz[0] + c1 - 1e-6
                else:
                    to = "after" if pos == 1 else "first"
                if lift is not None and d["s"][x] < lift:
                    d["s"][x] = float(lift)
                    det["lifted"] = True
                o = list(range(len(d["smiles"])))
                if x != front:                                         # the promoted row goes right before or right after the first new candidate
                    o.remove(x)
                    o.insert(o.index(front) + (1 if to == "after" else 0), x)
                if o != list(range(len(o))):
                    n = len(d["smiles"])
                    for k in ORDERED:
                        if len(d.get(k) or []) == n:
                            d[k] = [d[k][i] for i in o]
                    d.pop("sn", None)
                    rec["promoted"] += 1
                    det["moved_to"] = o.index(x) + 1
                det["promoted"] = True
            rec["details"].append(det)
        except Exception as e:                                         # one molecule's failure costs that molecule only
            rec["errors"] += 1
            rec.setdefault("error_examples", []).append((mid + ": " + repr(e))[:200])
            del rec["error_examples"][3:]
    rec["seconds"] = round(time.time() - t0, 1)
    return rec
