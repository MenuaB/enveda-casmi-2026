"""EXP031 AGR: where does the public analog channel lose a molecule it could generate? The defining measurement before any parent-selection model.

Question (an outside note supplied by the user, 12-04): the channel takes the six brightest query scans, searches same-adduct library spectra one or two
biotransformations away and keeps the EIGHT best parent structures by modified cosine; its ranker never sees the products of a parent it did not keep. Would
parents 9 to 32 reach molecules the first eight do not, and would choosing the six scans among supported adducts first change that?

Panel: the 250 natural products of the host's own example library in train.parquet (`ingest_lib == 'enveda-np-examples'`, the host's instrument). Each is
queried with its own example spectra while its structure is masked in the library (`exclude_struct`: every library spectrum of the same structure, the
examples included), which is the channel's own leave-one-out. Labels are used for scoring only. Structures and spectra only; no test data.

Per molecule: the direct-match score; the 32 best parents (the public order); for each parent, whether the public edit rules turn it into the masked structure;
the same with the scans chosen among supported adducts first; the masked structure's place after the public ranker (no fingerprint features) with 8 and with
32 parents.

    agr_parent_ceiling.py --module-dir DIR(pinned files) --lib-prefix DIR/analog_lib --train FILE --out FILE.json [--limit N] [--work DIR] [--pylib DIR]

The pinned module is public code: imported from a private copy, as the notebook does it. CPU, one process.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np
import pandas as pd

PANEL = "enveda-np-examples"
WIDE = 32


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--module-dir", required=True)
    ap.add_argument("--lib-prefix", required=True)
    ap.add_argument("--train", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--work", default=None)
    ap.add_argument("--pylib", default=None, help="a folder with lightgbm (the harness interpreter has none; -I ignores PYTHONPATH)")
    a = ap.parse_args()
    if a.pylib:
        sys.path.append(a.pylib)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(a.work or (out.parent / "_ceiling_work")); work.mkdir(parents=True, exist_ok=True)
    src = work / "analog_src"
    shutil.copytree(a.module_dir, src, dirs_exist_ok=True)
    sys.path.insert(0, str(src))
    import analog_core as ac
    import lightgbm as lgb

    t0 = time.time()
    lib = ac.library_from_npz(a.lib_prefix)
    model = lgb.Booster(model_file=str(src / "analog_ranker3.txt"))
    feats = model.feature_name()
    sidx = {k: i for i, k in enumerate(lib.structs.ik14)}
    cols = ["ingest_lib", "inchikey14", "normalized_smiles", "adduct", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities", "base_peak_intensity"]
    tr = pd.read_parquet(Path(a.train).resolve(), columns=cols, filters=[("ingest_lib", "==", PANEL)])
    tr = tr.sort_values("base_peak_intensity", ascending=False)                       # the public cell's order of a molecule's scans
    supported = lambda ad: ad in ac.ADDUCT_MASS and lib.add_codes.get(ad) in lib.by_adduct
    ac.TOP_NEIGHBOURS = WIDE                                                          # the function cuts its sorted list at this module constant
    cache, rows = {}, []
    mols = list(tr.groupby("inchikey14", sort=False))
    if a.limit:
        mols = mols[:a.limit]
    for n, (key, g) in enumerate(mols):
        q = []
        for r in g.itertuples(index=False):
            m, i = ac.top_peaks(r.ms2_mzs, r.ms2_normalized_intensities, r.precursor_mz)
            if len(m) >= 3:
                q.append((r.adduct, float(r.precursor_mz), m, i))
        ex = sidx.get(key, -1)
        row = {"key": key, "scans": len(q), "scans_supported": sum(supported(x[0]) for x in q), "first6_supported": sum(supported(x[0]) for x in q[:ac.MAX_QUERY_SPECTRA]),
               "masked_in_library": ex >= 0}
        try:
            row["direct"] = float(ac.direct_match(lib, q, exclude_struct=ex)[0]) if q else None
            reach = {}                                                                # parent structure -> the edit rules produce the masked structure

            def reaches(parent):
                s = int(parent[0])
                if s not in reach:
                    c = ac.generate_candidates(lib, [parent])
                    reach[s] = bool(len(c)) and key in set(c.ik14)
                return reach[s]

            def ranked(nb, tag):
                """Place of the masked structure after the public ranker over the candidates of these parents (no fingerprint features)."""
                if not nb:
                    return
                c = ac.generate_candidates(lib, nb)
                row[f"cands_{tag}"] = int(c.ik14.nunique()) if len(c) else 0
                if not len(c) or key not in set(c.ik14):
                    return
                f = ac.add_fp_features(ac.features(c, q, frag_cache=cache), None, None, None)
                f["pred"] = model.predict(f[feats])
                order = f.sort_values("pred", ascending=False).drop_duplicates("ik14").ik14.tolist()
                row[f"place_{tag}"] = order.index(key) + 1

            for tag, qq in (("pub", q), ("sup", [x for x in q if supported(x[0])])):
                nb = ac.neighbours(lib, qq, exclude_struct=ex) if qq else []
                hits = [k + 1 for k, p in enumerate(nb) if reaches(p)]
                row[f"parents_{tag}"] = len(nb)
                row[f"first_parent_{tag}"] = hits[0] if hits else None
                row[f"reaching_parents_{tag}"] = len(hits)
                if tag == "pub":
                    ranked(nb[:8], "8")
                    ranked(nb, "32")
                elif row.get("first_parent_pub") != row.get("first_parent_sup"):
                    ranked(nb[:8], "sup8")
        except Exception as e:  # noqa: BLE001 - one molecule must not stop the measurement
            row["error"] = repr(e)[:200]
        rows.append(row)
        if len(cache) > 20000:
            cache.clear()
        if (n + 1) % 25 == 0:
            print(f"{n + 1}/{len(mols)} molecules, {time.time() - t0:.0f}s", flush=True)
    d = pd.DataFrame(rows)
    d.to_parquet(out.with_suffix(".parquet"), index=False)
    ok = d[d.get("error").isna()] if "error" in d else d
    n = len(ok)
    fp, fs = ok.first_parent_pub, ok.first_parent_sup
    share = lambda x: round(float(x) / n, 4) if n else None
    rec = {"panel": PANEL, "molecules": int(len(d)), "errors": int(len(d) - n), "masked_in_library": int(ok.masked_in_library.sum()),
           "with_a_supported_scan": int((ok.scans_supported > 0).sum()), "first_six_scans_hold_no_supported_adduct_though_one_exists": int(((ok.first6_supported == 0) & (ok.scans_supported > 0)).sum()),
           "direct_match_ge_0.80_after_masking": int((ok.direct.fillna(0) >= 0.80).sum()),
           "public_order": {"with_a_parent": int((ok.parents_pub > 0).sum()), "reached_by_parents_1_8": int((fp <= 8).sum()), "reached_only_by_parents_9_32": int(((fp > 8) & (fp <= WIDE)).sum()),
                            "share_1_8": share((fp <= 8).sum()), "share_9_32": share(((fp > 8) & (fp <= WIDE)).sum()),
                            "first_reaching_parent_histogram": {str(int(k)): int(v) for k, v in fp.dropna().astype(int).value_counts().sort_index().items()}},
           "supported_adducts_first": {"with_a_parent": int((ok.parents_sup > 0).sum()), "reached_by_parents_1_8": int((fs <= 8).sum()), "reached_only_by_parents_9_32": int(((fs > 8) & (fs <= WIDE)).sum()),
                                       "gained_at_8_parents_vs_public_order": int(((fs <= 8) & ~(fp <= 8)).sum()), "lost_at_8_parents_vs_public_order": int(((fp <= 8) & ~(fs <= 8)).sum())},
           "ranker_place_of_the_masked_structure": {}, "seconds": round(time.time() - t0, 1),
           "note": "ranker without the four fingerprint features; the public ranker's own training rows are said to be held-out library molecules and may include this panel, so its places here are optimistic"}
    for tag in ("8", "32"):
        col = f"place_{tag}"
        if col in ok:
            p = ok[col].dropna()
            rec["ranker_place_of_the_masked_structure"][f"{tag}_parents"] = {"in_candidates": int(len(p)), "place_1": int((p == 1).sum()), "place_le_5": int((p <= 5).sum()), "place_le_25": int((p <= 25).sum()),
                                                                              "place_le_200": int((p <= 200).sum()), "median_candidates": float(ok[f"cands_{tag}"].dropna().median()) if f"cands_{tag}" in ok else None}
    if "direct" in ok:
        nd = ok[ok.direct.fillna(0) < 0.80]
        rec["without_a_direct_match"] = {"molecules": int(len(nd)), "reached_by_parents_1_8": int((nd.first_parent_pub <= 8).sum()), "reached_only_by_parents_9_32": int(((nd.first_parent_pub > 8) & (nd.first_parent_pub <= WIDE)).sum()),
                                         "place_1_with_8_parents": int((nd.get("place_8") == 1).sum()) if "place_8" in nd else None}
    out.write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1), flush=True)


if __name__ == "__main__":
    main()
