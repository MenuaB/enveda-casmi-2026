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


def alias_scores(state, new_smiles: dict, R):
    """Observation-stage ICEBERG / Mirror scores are keyed by the SMILES STRING the pipeline listed (PubChem-store strings). The Mirror-first lists carry universe SMILES (stereo-free)
    for the same structures: copy a structure's score to the new string when the molecule's score dict holds that structure (same official key) under another string.
    (In the deployed notebook ICEBERG / Mirror score the strings of the final lists directly; this only repairs the replay.) Mutates state.ice / state.gl copies."""
    import copy as _copy
    n = dict(ice=0, gl=0)
    for name in ("ice", "gl"):
        d = getattr(state, name)
        if not isinstance(d, dict):
            continue
        d = _copy.copy(d)
        for mid, smis in new_smiles.items():
            row = d.get(mid)
            if not row:
                continue
            row = dict(row)
            bykey = {}
            for sm, v in row.items():
                if v is not None:
                    k = R.sk(sm)
                    if k is not None:
                        bykey.setdefault(k, v)
            for sm in smis:
                if sm not in row or row[sm] is None:
                    k = R.sk(sm)
                    if k in bykey:
                        row[sm] = bykey[k]; n[name] += 1
            d[mid] = row
        setattr(state, name, d)
    return n


def add_ice(state, ice_extra: dict | None):
    """merge observation-stage ICEBERG scores of Mirror-first candidates ({molecule_id: {smiles: score}}) into the state (setdefault: never overwrite)."""
    if not ice_extra:
        return
    import copy as _copy
    d = _copy.copy(state.ice)
    for mid, row in ice_extra.items():
        cur = dict(d.get(mid, {}))
        for smi, v in row.items():
            if cur.get(smi) is None and v is not None:
                cur[smi] = v
        d[mid] = cur
    state.ice = d


def restrict(st, mids):
    """limit the replay to a molecule subset (per-molecule independent: lists equal those of a full replay)."""
    if mids is not None:
        keep = set(mids)
        st.mids = [m for m in st.mids if m in keep]
    return st


def base_lists(state, R, mids=None):
    import copy as _copy
    st = restrict(_copy.copy(state), mids)
    return F20.replay20(st, r_settings(), R)[0]


def mf_for(mf: dict, mids) -> dict:
    return {m: mf[m] for m in mids if m in mf}


def run_i1(state, R, mf: dict, keep_stage1: bool = True, only: set | None = None, S=None, ice_extra: dict | None = None, mids=None):
    sel = {m: v["nonpool"] for m, v in mf.items() if v.get("nonpool", {}).get("smiles") and (only is None or m in only)}
    fwd = {m: mf[m]["fwd"] for m in sel}
    st = F20.replace_pubchem(state, sel, fwd)
    alias_scores(st, {m: v["smiles"] for m, v in sel.items()}, R)
    add_ice(st, ice_extra)
    restrict(st, mids)
    if not keep_stage1:
        for m in sel:
            p = st.pc_pre.get(m)
            if p is not None:
                p["pc_form"] = []
    lists, stats, _ = F20.replay20(st, S or r_settings(), R)
    return lists, stats


def run_i2(state, R, mf: dict, w3: float, k: int = 25, only: set | None = None, use_all: bool = True, ice_extra: dict | None = None, mids=None):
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
    alias_scores(st, {m: list(eng3[m][0]) for m in eng3}, R)
    add_ice(st, ice_extra)
    restrict(st, mids)
    lists, stats, _ = F20.replay20(st, S, R)
    return lists, stats


def run_i4(state, R, mf: dict, rule, only: set | None = None, ice_extra: dict | None = None, base_i: str = "R", mids=None):
    """I4: U2-style guarded insertion of Mirror-first candidates into R's stage-2 list. rule: exp019 u2.Rule (gate on lib_max, c_max confidence cap on the best pool Mirror score, tau
    absolute forward floor, delta margin over max(best pool, best channel-top-25 forward score), k insertions, placement after rank 1)."""
    sys.path.insert(0, str(HERE.parents[1] / "exp019/replay"))
    import u2 as U2
    sel = {m: v for m, v in mf.items() if v.get("nonpool", {}).get("smiles") and (only is None or m in only)}
    fwd = {m: dict(v["fwd"]) for m, v in sel.items()}
    st = F20.replace_pubchem(state, {}, fwd)
    alias_scores(st, {m: list(v["nonpool"]["smiles"]) for m, v in sel.items()}, R)
    add_ice(st, ice_extra)
    restrict(st, mids)
    lib_max = {m: t[2] for m, t in state.base_pre.items()}
    ctx_fwd = {}
    for m in sel:
        g = dict(st.gl.get(m, {}) if isinstance(st.gl, dict) else {})
        g.update({k: v for k, v in fwd[m].items() if v is not None})
        ctx_fwd[m] = g
    deep = {m: list(v["nonpool"]["smiles"]) for m, v in sel.items()}
    base = {m: list(state.base_pre[m][0][:25]) for m in sel}
    pc25 = {m: list(state.pc_pre.get(m, {}).get("pc", [])[:25]) for m in sel}
    hook = U2.U2Hook(rule, U2.Context(lib_max, deep, ctx_fwd, base, pc25))
    S = r_settings()
    S.u2 = hook
    lists, stats, _ = F20.replay20(st, S, R)
    stats["u2"] = dict(hook.stats)
    return lists, stats


def guard_insertions(lists_i: dict, lists_r: dict, R, k_ins: int, fwd: dict | None = None, min_fwd: float | None = None) -> dict:
    """I4 guardrail on top of an integration (I2 / I3): at most `k_ins` structures that R's own list does not hold may enter the 25-long list (the first ones in the integration's order,
    optionally only those with Mirror forward score >= min_fwd); every other new entry is dropped and the list is back-filled from R's list in R's order."""
    out = {}
    for mid, li in lists_i.items():
        lr = lists_r.get(mid, [])
        rk = {R.sk(s) or s for s in lr}
        kept, n_new = [], 0
        for s in li:
            k = R.sk(s) or s
            if k in rk:
                kept.append(s)
            else:
                ok = n_new < k_ins and (min_fwd is None or ((fwd or {}).get(mid, {}).get(s) is not None and fwd[mid][s] >= min_fwd))
                if ok:
                    kept.append(s); n_new += 1
        seen = {R.sk(s) or s for s in kept}
        for s in lr:
            if len(kept) >= 25:
                break
            k = R.sk(s) or s
            if k not in seen:
                kept.append(s); seen.add(k)
        out[mid] = kept[:25] if kept else ["CCO"]
    return out
