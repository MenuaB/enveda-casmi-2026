"""EXP023 Part D1: label-free "R is probably wrong here" features, computed identically offline (BENCH and dev dumps) and inside the probe notebook (cell 25).

Every feature comes from what the pipeline already holds for a molecule: R's final rows, engine 1's list (BASE), engine 2's list (ENG), the PubChem channel's summary (PC), the forward-model fit of R's own
candidates (FWD: ICEBERG / GLACIER similarity) and the generation stage's receipt (R top-1's Mirror fit against the best generated candidate's). No label is read.

    features(mid, dump, keyof, stage=None) -> dict
`keyof(smiles)` is the official identity (tautomer-canonical InChIKey14); `stage` is the molecule's entry of gen_lists.json (or None).
"""
from __future__ import annotations

import math

FEATURES = ["lib_max", "e1_agree", "e2_agree", "e1_e2_agree", "r1_in_e1_top5", "r1_in_e2_top5", "r1_ice", "r1_gl", "ice_margin", "gl_margin", "pc_gap", "pc_S", "n_pc", "gen_gap", "has_gen", "r_rank_fit"]


def _nz(x, default=0.0):
    return default if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)


def features(mid, dump, keyof, stage=None) -> dict:
    r = (dump["R"].get(mid) or [])
    base = dump["BASE"].get(mid) or ([], [], 0.0)
    eng = dump["ENG"].get(mid) or {}
    pc = dump["PC"].get(mid) or {}
    fwd = (dump.get("FWD") or {}).get(mid) or {}
    f = {k: 0.0 for k in FEATURES}
    f["lib_max"] = _nz(base[2])
    r1 = keyof(r[0]) if r else None
    e1 = [keyof(s.split("|")[0]) for s in base[0][:5]]
    e2 = [keyof(s) for s in (eng.get("smiles") or [])[:5]]
    f["e1_agree"] = float(bool(r1) and bool(e1) and e1[0] == r1)
    f["e2_agree"] = float(bool(r1) and bool(e2) and e2[0] == r1)
    f["e1_e2_agree"] = float(bool(e1) and bool(e2) and e1[0] == e2[0])
    f["r1_in_e1_top5"] = float(bool(r1) and r1 in e1)
    f["r1_in_e2_top5"] = float(bool(r1) and r1 in e2)
    ice = [(fwd.get(s) or (None, None))[0] for s in r[:5]]
    gl = [(fwd.get(s) or (None, None))[1] for s in r[:5]]
    f["r1_ice"] = _nz(ice[0] if ice else None)
    f["r1_gl"] = _nz(gl[0] if gl else None)
    rest_i = [x for x in ice[1:] if x is not None]
    rest_g = [x for x in gl[1:] if x is not None]
    f["ice_margin"] = f["r1_ice"] - (max(rest_i) if rest_i else f["r1_ice"])
    f["gl_margin"] = f["r1_gl"] - (max(rest_g) if rest_g else f["r1_gl"])
    f["pc_gap"] = _nz(pc.get("fz_top")) - _nz(pc.get("best_pool_fz"))
    f["pc_S"] = _nz(pc.get("S"))
    f["n_pc"] = float(len(pc.get("pc") or []))
    if stage and stage.get("smiles"):
        rm = [x for x in (stage.get("r_mirror") or []) if x is not None]
        gm = [x for x in (stage.get("gen_mirror_top") or []) if x is not None]
        f["has_gen"] = 1.0
        if rm and gm:
            f["gen_gap"] = gm[0] - rm[0]
            f["r_rank_fit"] = float(sum(1 for x in rm[1:] if x > rm[0]))
    return f
