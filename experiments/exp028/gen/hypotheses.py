"""EXP028 B4: the stage's formula hypotheses for the proxy sets (harness venv; labels never read).

    hypotheses.py g_abs|g_npx      -> CASMI_Experiment_028/hyp/hyp_<set>.json

EXP020's Part A scorer (`experiments/exp023/stage/mf_stage.py::formula_scores`, the frozen linear model `formula_score_T.json`): for each molecule the ±10 ppm
universe window around the median neutral mass, one row per formula, features from the explained fraction of the peaks and the votes of A0's own lists (BASE / PC / ENG
from the stage dump of A0's run on the proxy set: `CASMI_Experiment_027/runs/q4_{cat2abs,npx}/exp025_stage_dump.pkl`). The FPNet-logit half of `prepare` is not
used. Output per molecule: all hypotheses with their score and softmax probability (top 5), the first two are the stage's hypotheses (PLAN B4), `k99` = the number
the 99 % rule of `prepare` would take (<= 3). A molecule with no window or no eligible formula has an empty list (unreached, counted).
"""
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path("/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028")
sys.path.insert(0, str(REPO / "experiments/exp023/stage"))
sys.path.insert(0, str(REPO))
import mf_stage as M  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D28 = D / "CASMI_Experiment_028"
UNIVERSE = D / "CASMI_Experiment_020/kaggle/exp020-universe-v1"
V3CODE = D / "CASMI_Experiment_012/assets/casmi26-v3-models/code"
FORMULA_MODEL = REPO / "experiments/exp020/manifests/formula_score_T.json"
DUMPS = {"g_abs": D / "CASMI_Experiment_027/runs/q4_cat2abs/exp025_stage_dump.pkl", "g_npx": D / "CASMI_Experiment_027/runs/q4_npx/exp025_stage_dump.pkl"}


def main(name: str):
    t0 = time.time()
    sys.path.insert(0, str(V3CODE))
    from casmi import chem
    te = pd.read_parquet(D28 / f"evalsets/{name}/test.parquet")
    te["nm"] = chem.neutral_mass(te.precursor_mz.values.astype(float), te.adduct.values)
    spectra = {}
    for r in te.itertuples(index=False):
        spectra.setdefault(str(r.molecule_id), []).append(dict(mz=np.asarray(r.ms2_mzs, float), it=np.asarray(r.ms2_normalized_intensities, float), prec=float(r.precursor_mz),
                                                                 adduct=r.adduct, positive=(r.ionization_mode == "positive"), nm=float(r.nm)))
    dump = pickle.load(open(DUMPS[name], "rb"))
    base, pcd, eng = dump["BASE"], dump["PC"], dump["ENG"]
    lists = {mid: {"PC": (pcd.get(mid) or {}).get("pc", []), "ENG": ((eng.get(mid) or {}).get("smiles") or [])[:40], "BASE": list((base.get(mid) or [[]])[0][:60])} for mid in spectra}
    cfg = {"v3code": str(V3CODE), "formula_model": str(FORMULA_MODEL), "universe": str(UNIVERSE)}
    M._G.update(cfg=cfg, spectra=spectra, lists=lists, form_of=dump.get("FORM", {}), chem=chem, U=M.Universe(UNIVERSE), fm=json.loads(FORMULA_MODEL.read_text()))
    chem._rdkit()
    out, n_none = {}, 0
    for i, mid in enumerate(sorted(spectra)):
        try:
            r = M.formula_scores(mid)
        except Exception as e:
            r = None
            print("error", mid, repr(e)[:200], flush=True)
        if r is None:
            out[mid] = {"hyps": [], "target_mass": None}
            n_none += 1
            continue
        h, a, b, target = r
        s = h.fscore.to_numpy()
        order = np.argsort(-s, kind="stable")
        p = np.exp(s[order] - s[order].max()); p /= p.sum()
        k99 = int(min(3, np.searchsorted(np.cumsum(p), 0.99) + 1))
        out[mid] = {"target_mass": target, "k99": k99, "n_formulas": int(len(h)),
                    "hyps": [{"formula": h.formula.iat[j], "fscore": float(s[j]), "p": float(pp), "n_cand": int(h.n_cand.iat[j]), "err_ppm": float(h.err_ppm.iat[j])} for j, pp in zip(order[:5], p[:5])]}
        if (i + 1) % 50 == 0:
            print(f"{i + 1}/{len(spectra)} ({time.time() - t0:.0f}s)", flush=True)
    (D28 / "hyp").mkdir(exist_ok=True)
    (D28 / f"hyp/hyp_{name}.json").write_text(json.dumps(out))
    print(name, "molecules", len(out), "no hypotheses", n_none, "secs", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
