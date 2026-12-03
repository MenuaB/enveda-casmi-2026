"""EXP031 GEN67: is membership in the public generated natural-product-like set (gen67_keys.py) evidence that a library row is a real natural product?

The defining measurement, before anything is built (structures only; no spectra, no test data):
  positives  = the 8,419 pool structures catalogued as natural products only after the generator's training snapshot (moat/timesplit_new.parquet: in COCONUT
               2026, in no pre-2023 catalogue we hold, no training spectra); `reached` = a one-step product of an older catalogued structure (the kind of
               molecule our library holds as a row)
  background = the rows of our own library (vt_own/v1, 47.7 M one-step products that are in no catalogue we hold), all of them and those at a positive's mass
Reported: P(member | positive) by group, P(member | library row), their ratio at equal mass, and where a member positive would stand among the library rows of
its mass if membership alone ordered them. Also the share of the positives our one-step library does NOT reach that the generated set holds (new coverage).

    gen67_measure.py --keys DIR/gen67_keys.npy --out FILE.json [--ppm 5]
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np
import pandas as pd

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")


def member(G, keys):
    keys = np.asarray(keys, dtype="S14")
    i = np.searchsorted(G, keys)
    i[i == len(G)] = len(G) - 1
    return G[i] == keys


def raw_keys(smiles):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    out = []
    for s in smiles:
        try:
            m = Chem.MolFromSmiles(s)
            k = Chem.MolToInchiKey(m) if m is not None else None
        except Exception:
            k = None
        out.append((k or "")[:14])
    return np.array(out, dtype="S14")


def rate(x):
    x = np.asarray(x, bool)
    return {"n": int(len(x)), "members": int(x.sum()), "share": round(float(x.mean()), 4) if len(x) else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keys", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ppm", type=float, default=5.0)
    a = ap.parse_args()
    G = np.load(a.keys)
    assert G.dtype == np.dtype("S14") and (G[1:] > G[:-1]).all()
    rec = {"generated_keys": int(len(G)), "ppm": a.ppm}

    # positives: recently catalogued natural products
    pos = pd.read_parquet(D31 / "moat/timesplit_new.parquet").reset_index(drop=True)
    pk = raw_keys(pos.smiles)
    pos["member"] = member(G, pk)
    rec["positives"] = {"all": rate(pos.member), "reached_by_one_step": rate(pos.member[pos.reached]), "not_reached": rate(pos.member[~pos.reached]),
                        "not_in_pubchem": rate(pos.member[~pos.in_pubchem.astype(bool)]), "in_pubchem": rate(pos.member[pos.in_pubchem.astype(bool)]),
                        "by_np_likeness": {str(lo): rate(pos.member[(pos.np_likeness >= lo) & (pos.np_likeness < hi)]) for lo, hi in ((-9, 0), (0, 1), (1, 2), (2, 9))},
                        "by_mass": {str(lo): rate(pos.member[(pos.mass >= lo) & (pos.mass < hi)]) for lo, hi in ((0, 250), (250, 400), (400, 600), (600, 2000))}}
    nr = pos[~pos.reached]
    rec["new_coverage"] = {"not_reached": int(len(nr)), "of_them_in_generated_set": int(nr.member.sum()),
                           "share_of_all_positives": round(float(nr.member.sum()) / len(pos), 4),
                           "not_reached_and_not_in_pubchem_in_generated_set": int((nr.member & ~nr.in_pubchem.astype(bool)).sum())}

    # reference: older catalogued structures (the generator's own training domain) and the rest of the pool
    pf = pd.read_parquet(D31 / "moat/pool_flags.parquet", columns=["smiles", "in_coconut_2021", "in_coconut_2022", "in_coconut_2026", "in_pubchem", "has_spectra"])
    pkey = np.load(D31 / "vt_own/v1_aux/pool_rawkey.npy")
    assert len(pkey) == len(pf)
    pm = member(G, pkey)
    old = pf.in_coconut_2021.fillna(False).astype(bool).to_numpy() | pf.in_coconut_2022.fillna(False).astype(bool).to_numpy()
    rec["reference"] = {"pool_in_coconut_2021_or_2022": rate(pm[old]), "pool_not_in_any_coconut": rate(pm[~old & ~pf.in_coconut_2026.fillna(False).astype(bool).to_numpy()]),
                        "pool_all": rate(pm)}

    # background: our library's rows
    vk = np.load(D31 / "vt_own/v1_aux/vt_key.npy", mmap_mode="r")
    vm = np.load(D31 / "vt_own/v1/vt_mass.npy", mmap_mode="r")
    vpc = np.load(D31 / "vt_own/v1/vt_pc.npy", mmap_mode="r")
    N = len(vk)
    lib = np.zeros(N, bool)
    for s in range(0, N, 4_000_000):
        lib[s:s + 4_000_000] = member(G, np.asarray(vk[s:s + 4_000_000]))
    np.save(Path(a.out).with_suffix(".lib_member.npy"), lib)
    pc = np.asarray(vpc).astype(bool)
    rec["library"] = {"all": rate(lib), "pubchem_rows": rate(lib[pc]), "not_pubchem_rows": rate(lib[~pc]),
                      "by_mass": {str(lo): rate(lib[(np.asarray(vm) >= lo) & (np.asarray(vm) < hi)]) for lo, hi in ((0, 250), (250, 400), (400, 600), (600, 2000))}}

    # at equal mass: the rows a positive competes with
    order = np.argsort(np.asarray(vm), kind="stable"); ms = np.asarray(vm)[order]; ls = lib[order]
    cum = np.concatenate([[0], np.cumsum(ls)])
    rows = []
    for m, mem, reached in zip(pos.mass.to_numpy(), pos.member.to_numpy(), pos.reached.to_numpy()):
        w = m * a.ppm * 1e-6
        lo, hi = np.searchsorted(ms, [m - w, m + w])
        n, nm = int(hi - lo), int(cum[hi] - cum[lo])
        # the positive's expected place among the n rows of its mass plus itself, if membership alone ordered them (members first, random inside a group)
        place = (nm + 2) / 2 if mem else nm + (n - nm + 2) / 2
        rows.append((n, nm, bool(mem), bool(reached), place, (n + 2) / 2))
    r = pd.DataFrame(rows, columns=["n", "n_member", "member", "reached", "place_by_membership", "place_random"])
    r.to_parquet(Path(a.out).with_suffix(".same_mass.parquet"), index=False)
    def block(q):
        q = q[q.n > 0]
        bg = q.n_member.sum() / max(1, q.n.sum())
        return {"positives": int(len(q)), "median_rows_at_mass": float(q.n.median()), "median_member_rows_at_mass": float(q.n_member.median()),
                "background_member_share": round(float(bg), 4), "positive_member_share": round(float(q.member.mean()), 4),
                "ratio": round(float(q.member.mean() / bg), 2) if bg > 0 else None,
                "median_place_random": float(q.place_random.median()), "median_place_by_membership": float(q.place_by_membership.median()),
                "median_place_by_membership_if_member": float(q.place_by_membership[q.member].median()) if q.member.any() else None,
                "share_within_25_by_membership": round(float((q.place_by_membership <= 25).mean()), 4), "share_within_25_random": round(float((q.place_random <= 25).mean()), 4),
                "share_within_8_by_membership": round(float((q.place_by_membership <= 8).mean()), 4), "share_within_8_random": round(float((q.place_random <= 8).mean()), 4)}
    rec["same_mass"] = {"reached_positives": block(r[r.reached]), "all_positives": block(r)}
    Path(a.out).write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
