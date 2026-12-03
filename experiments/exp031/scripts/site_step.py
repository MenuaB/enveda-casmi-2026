"""EXP031: the SITE step = a rank-1 decision inside the leading formula group of a final list, from the measured spectrum of a known one-step relative.

For a molecule with a positive [M+H]+ query spectrum, the candidates of the first `top_n` ranks that share rank 1's formula form the group. A relative is a
TRAINING structure with [M+H]+ spectra that one transform of the pipeline's own table (casmi/derive.py) makes from a group member (so the member is the
relative plus or minus one group). For every relative, each group member that maps onto it gets the cosine of the query with the relative's spectrum
transferred onto the member (site_transfer.py: a peak moves only when its fragment holds the changed position). A member takes rank 1 when, on one relative,
it beats the current rank 1 by at least `margin`; the others keep their order. Everything else stays as it is.

No label is read: the inputs are the final lists, the query spectra, the competition's training table and the transform table. The module is written to be
embedded into a notebook cell (site_port.py) and run on local replay lists (site_local.py) by the same function."""
from __future__ import annotations

import time


def blind(ST, a_peaks, q_peaks, delta):
    """Cosine of the query with the relative's spectrum when every peak may stay or move by the whole mass difference (no site knowledge)."""
    pred = []
    for mz, i in a_peaks:
        pred.append((mz, i * 0.5))
        pred.append((mz + delta, i * 0.5))
    return ST.cosine(q_peaks, ST.merge_peaks(pred))


CFG_BASE = {"top_n": 5, "margin": 0.05, "min_blind": 0.30, "max_relatives": 6, "max_query_spectra": 3, "max_relative_spectra": 4, "cuts": 3, "max_atoms": 70,
            "min_peaks": 6, "budget_s": 2400.0}


def run_step(lists, queries, train_path, ST, DV, CH, cfg, log=print):
    """lists: {molecule id: [smiles, ...]}; queries: DataFrame of the query spectra (molecule_id, adduct, ionization_mode, precursor_mz, ms2_mzs,
    ms2_normalized_intensities). Returns (new lists, receipt). A molecule that cannot be decided keeps its list."""
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    from rdkit import Chem
    from rdkit.Chem import Descriptors, rdMolDescriptors

    t0 = time.time()
    rec = {"molecules": len(lists), "with_mh": 0, "groups": 0, "with_relative": 0, "compared": 0, "promoted": 0, "budget_stop": False, "details": []}
    q = queries[(queries.adduct.astype(str) == "[M+H]+") & queries.ionization_mode.astype(str).str.lower().str.startswith("pos")]
    qspec = {}
    for mid, g in q.groupby("molecule_id"):
        pk = [ST.clean(r.ms2_mzs, r.ms2_normalized_intensities, float(r.precursor_mz)) for r in g.itertuples()]
        pk = sorted((p for p in pk if len(p) >= cfg["min_peaks"]), key=len, reverse=True)[:cfg["max_query_spectra"]]
        if pk:
            qspec[str(mid)] = pk
    rec["with_mh"] = len(qspec)
    names = list(DV._TRANSFORMS)

    def mol_formula(s):
        m = Chem.MolFromSmiles(s) if s and s != "C" else None
        return (m, rdMolDescriptors.CalcMolFormula(m)) if m is not None else (None, None)

    # 1. the groups, and the structures one transform away from their members
    groups, want = {}, {}
    for mid, lst in lists.items():
        if str(mid) not in qspec or len(lst) < 2:
            continue
        m1, f1 = mol_formula(lst[0])
        if m1 is None:
            continue
        g = [0] + [i for i in range(1, min(len(lst), cfg["top_n"])) if mol_formula(lst[i])[1] == f1]
        if len(g) < 2:
            continue
        groups[str(mid)] = g
        ks = set()
        for i in g:
            m = Chem.MolFromSmiles(lst[i])
            for t in names:
                for p in DV.apply_transform(m, t):
                    k = CH.raw_key(Chem.MolToSmiles(p))
                    if k:
                        ks.add(k)
        want[str(mid)] = ks
        if time.time() - t0 > cfg["budget_s"] * 0.5:
            rec["budget_stop"] = True
            break
    rec["groups"] = len(groups)
    log(f"[site] {rec['with_mh']} molecules with [M+H]+, {len(groups)} groups, {time.time() - t0:.0f} s")

    # 2. which of those structures are training structures with [M+H]+ spectra
    data = ds.dataset(str(train_path))
    flt = (pc.field("adduct") == "[M+H]+") & (pc.field("ionization_mode") == "positive")
    allk = sorted(set().union(*want.values())) if want else []
    rel = {}
    if allk:
        raw = pc.utf8_slice_codeunits(pc.field("inchikey"), 0, 14)
        tab = data.to_table(columns=["inchikey", "inchikey14", "normalized_smiles", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities", "num_peaks"],
                            filter=flt & (raw.isin(allk) | pc.field("inchikey14").isin(allk))).to_pandas()
        for r in tab.sort_values("num_peaks", ascending=False).itertuples():
            pk = ST.clean(r.ms2_mzs, r.ms2_normalized_intensities, float(r.precursor_mz))
            if len(pk) < cfg["min_peaks"]:
                continue
            for k in {str(r.inchikey)[:14], str(r.inchikey14)}:
                e = rel.setdefault(k, {"smiles": r.normalized_smiles, "spectra": []})
                if len(e["spectra"]) < cfg["max_relative_spectra"]:
                    e["spectra"].append(pk)
    log(f"[site] {len(allk)} one-step structures, {len(rel)} keys with training [M+H]+ spectra, {time.time() - t0:.0f} s")

    # 3. the decision
    out = {mid: list(l) for mid, l in lists.items()}
    cache = {}
    for mid, g in groups.items():
        if time.time() - t0 > cfg["budget_s"]:
            rec["budget_stop"] = True
            break
        lst = lists[mid]
        ks = [k for k in want.get(mid, ()) if k in rel]
        if not ks:
            continue
        rec["with_relative"] += 1
        m1 = Chem.MolFromSmiles(lst[0])
        mass = Descriptors.ExactMolWt(m1)
        cands = []
        for k in ks:                                   # the relatives closest to the query by the site-blind value
            e = rel[k]
            am = Chem.MolFromSmiles(e["smiles"])
            if am is None or am.GetNumAtoms() > cfg["max_atoms"] or abs(Descriptors.ExactMolWt(am) - mass) < 0.5:
                continue
            d = mass - Descriptors.ExactMolWt(am)
            b, qi, ai = max((blind(ST, ap, qp, d), qi, ai) for qi, qp in enumerate(qspec[mid]) for ai, ap in enumerate(e["spectra"]))
            if b >= cfg["min_blind"]:
                cands.append((b, k, qi, ai))
        cands.sort(reverse=True)
        best = None
        for b, k, qi, ai in cands[:cfg["max_relatives"]]:
            e = rel[k]
            if k not in cache:
                cache[k] = ST.Analogue(e["smiles"], max_cuts=cfg["cuts"])
            res = ST.score_candidates(cache[k], e["spectra"][ai], qspec[mid][qi], [lst[i] for i in g])
            if res[0][0] is None:
                continue
            for j in range(1, len(g)):
                if res[j][0] is None:
                    continue
                dlt = float(res[j][0] - res[0][0])
                if best is None or dlt > best[0]:
                    best = (dlt, g[j], k, round(float(b), 3), round(float(res[0][0]), 3), round(float(res[j][0]), 3), int(res[0][1]))
        if best is None:
            continue
        rec["compared"] += 1
        det = {"molecule": mid, "margin": round(best[0], 4), "rank": best[1] + 1, "relative": best[2], "blind": best[3], "rank1_score": best[4], "score": best[5],
               "annotated_peaks": best[6], "promoted": bool(best[0] >= cfg["margin"])}
        rec["details"].append(det)
        if best[0] >= cfg["margin"]:
            i = best[1]
            out[mid] = [lst[i]] + lst[:i] + lst[i + 1:]
            rec["promoted"] += 1
    rec["seconds"] = round(time.time() - t0, 1)
    return out, rec
