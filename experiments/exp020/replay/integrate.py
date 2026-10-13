"""EXP020 C: integrations I1-I4 of the Mirror-first lists into R, by replay (labels are read only by evaluate_exp020).

  I1  replace R's PubChem-channel list by the Mirror-first non-pool list (same merge / promotion code, channel gates kept); `stage1` = keep (I1a) or skip (I1b) the ICEBERG / Mirror
      same-formula re-rank of the replaced list
  I2  the Mirror-first list (pool and non-pool) as a third reciprocal-rank engine with weight w3
  I3  I1 / I2 only for molecules with no confident pool candidate (rule on half T)
  I4  U2-style insertion: at most k Mirror-first candidates enter R's list after rank 1 when their forward score beats the pool/list by a margin
Every variant returns {molecule_id: [smiles]} for all molecules; molecules without Mirror-first data keep R's list exactly.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fusion_replay20 as F20  # noqa: E402
import state20 as S20  # noqa: E402

FR = F20.FR


def r_settings(**over):
    return F20.settings20({**S20.R_OVERRIDES, **over})


def pool_confidence(state, mid: str) -> float | None:
    """best Mirror (GL-slot) mean score among the base list's top-25 pool candidates; None when the Mirror scored none of them."""
    smis = state.base_pre.get(mid, ([],))[0][:25]
    g = state.gl.get(mid, {}) if isinstance(state.gl, dict) else {}
    vals = [g[s] for s in smis if g.get(s) is not None]
    return max(vals) if vals else None


def mf_for(mf: dict, mids) -> dict:
    return {m: mf[m] for m in mids if m in mf}


def run_i1(state, R, mf: dict, keep_stage1: bool = True, only: set | None = None, S=None):
    sel = {m: v["nonpool"] for m, v in mf.items() if v.get("nonpool", {}).get("smiles") and (only is None or m in only)}
    fwd = {m: mf[m]["fwd"] for m in sel}
    st = F20.replace_pubchem(state, sel, fwd)
    if not keep_stage1:
        for m in sel:
            p = st.pc_pre.get(m)
            if p is not None:
                p["pc_form"] = []
    lists, stats, _ = F20.replay20(st, S or r_settings(), R)
    return lists, stats


def run_i2(state, R, mf: dict, w3: float, k: int = 25, only: set | None = None, use_all: bool = True):
    S = r_settings(eng3_w=w3, eng3_k=k)
    eng3, fwd = {}, {}
    for m, v in mf.items():
        if only is not None and m not in only:
            continue
        src = v["all"] if use_all else v["nonpool"]
        if src.get("smiles"):
            eng3[m] = (list(src["smiles"][:k]), list(src["keys"][:k]))
            fwd[m] = v["fwd"]
    S.eng3 = eng3
    st = F20.replace_pubchem(state, {}, fwd)
    lists, stats, _ = F20.replay20(st, S, R)
    return lists, stats
