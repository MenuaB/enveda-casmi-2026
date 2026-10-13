"""EXP020 C: EXP019's fusion replay (fusion_replay19, itself exact against the G1/P runs) extended with a third engine in the stage-3 fusion and helpers to build the states
that Mirror-first integrations I1-I4 need. With every new field off, `replay20` equals `FR.replay` exactly (tests/test_replay20_regression.py).

  Settings20.eng3          {molecule_id: (smiles list, keys list)}: an extra reciprocal-rank engine (the Mirror-first list), weight eng3_w, truncated to eng3_k
  replace_pubchem(state, mf)  I1: the channel's list (`pc`, `pc_keys`, `pc_fz`) replaced by the Mirror-first non-pool list; the gating quantities (fz_top, S, top_pop, best_pool_fz) stay the channel's
"""
from __future__ import annotations

import copy
import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path

HERE19 = Path(__file__).resolve().parents[2] / "exp019/replay"
sys.path.insert(0, str(HERE19))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


import bench_variants as BV  # noqa: E402  (loads fusion_replay19 itself; use ITS module object so multiprocessing can pickle Resolver helpers)
FR = BV.FR

ice_fuse, gl_fuse = FR.ice_fuse, FR.gl_fuse


@dataclass
class Settings20(FR.Settings):
    eng3: object = None
    eng3_w: float = 0.0
    eng3_k: int = 25


def settings20(overrides: dict | None = None, base: dict | None = None) -> Settings20:
    s = Settings20()
    for k, v in {**BV.G1_OVERRIDES, **(base or {}), **(overrides or {})}.items():
        setattr(s, k, v)
    return s


def _metric_fusion3(R, first, second, third, alpha, w3, offset, limit):
    """FR._metric_fusion with an optional third list (one vote per metric identity per engine, ranks compacted over unique identities)."""
    scores, reps = {}, {}
    for candidates, weight in ((first, 1.0), (second, alpha), (third, w3)):
        if not candidates or weight == 0:
            continue
        seen = set()
        for cand in candidates:
            key = R.mid(cand)
            if key is None or key in seen:
                continue
            seen.add(key)
            scores[key] = scores.get(key, 0.0) + weight / (offset + len(seen))
            reps.setdefault(key, cand)
    ordered = sorted(scores, key=lambda k: -scores[k])[:limit]
    return [reps[k] for k in ordered], [scores[k] for k in ordered]


def _fuse2_3(R, S, v_smis, e_smis, e_keys, third, n):
    sc, smi_of = {}, {}
    for r, s in enumerate(v_smis, 1):
        k = R.sk(s) or s
        sc[k] = sc.get(k, 0.0) + 1.0 / (S.krr + r)
        smi_of.setdefault(k, s)
    for r, (s, k) in enumerate(zip(e_smis, e_keys), 1):
        if not k:
            continue
        sc[k] = sc.get(k, 0.0) + S.alpha / (S.krr + r)
        smi_of.setdefault(k, s)
    if third and S.eng3_w:
        for r, s in enumerate(third[0][: S.eng3_k], 1):
            k = (third[1][r - 1] if third[1] else None) or R.sk(s) or s
            sc[k] = sc.get(k, 0.0) + S.eng3_w / (S.krr + r)
            smi_of.setdefault(k, s)
    order = sorted(sc, key=lambda k: -sc[k])[:n]
    return [smi_of[k] for k in order], order, [sc[k] for k in order]


def stage3(v4: dict, state, S: Settings20, R, state_pc_lists: dict | None = None):
    """FR.stage3 with the third engine. Identical to it when S.eng3 is None."""
    if getattr(S, "eng3", None) is None or not S.eng3_w:
        return FR.stage3(v4, state, S, R, state_pc_lists=state_pc_lists)
    out, stats = {}, dict(fused=0, ice_fallback=0, reordered=0, top1_changed=0, eng3=0)
    for mid in state.mids:
        vs = [x for x in v4[mid] if x and x != "CCO"]
        e = state.eng.get(str(mid))
        original = list(v4[mid])
        third = S.eng3.get(str(mid))
        third_smis = list(third[0][: S.eng3_k]) if third else []
        have_e = bool(e and e["smiles"])
        if have_e or third_smis:
            stats["fused"] += 1
            stats["eng3"] += int(bool(third_smis))
            e_smis = e["smiles"] if have_e else []
            e_keys = e["keys"] if have_e else []
            if S.metric_fusion:
                fsm, fsc = _metric_fusion3(R, vs, e_smis, third_smis, S.alpha, S.eng3_w, S.krr, S.window)
                fk = [R.sk(s) or s for s in fsm]
            else:
                fsm, fk, fsc = _fuse2_3(R, S, vs, e_smis, e_keys, third, S.window)
            ice = state.ice.get(str(mid), {}) if isinstance(state.ice, dict) else {}
            if ice:
                try:
                    g = FR._gl_of(state.gl, mid)
                    use_ice = S.cell19_ice or (S.ice_fallback == "blind" and not g)
                    forms = [R.form(x) for x in fsm]
                    o = ice_fuse.rerank(fsm, fk, fsc, forms, (ice if use_ice else {}), lam=S.ice_lam, top_n=len(fsm))
                    if g:
                        o = gl_fuse.rerank_multi(fsm, fk, fsc, forms, [(ice if S.cell19_ice else {}), g], [S.ice_lam, S.gl_lam], top_n=len(fsm))
                    if S.ice_fallback == "blind" and not g:
                        stats["ice_fallback"] += 1
                    stats["reordered"] += int(o[:25] != list(range(min(25, len(o)))))
                    fsm = [fsm[i] for i in o]
                except Exception:
                    pass
            stats["top1_changed"] += int(bool(vs) and fsm[:1] != vs[:1])
            overflow = fsm[25:]
            vs = fsm[:25]
            if S.safe_tail:
                pcl = (state_pc_lists.get(mid) or {}).get("pc", []) if state_pc_lists else []
                vs = FR.safe_extend(R, vs[:25], overflow + original + list(e_smis) + list(pcl))
        elif S.safe_tail and vs:
            vs = FR.safe_extend(R, vs, [])
        out[mid] = vs[:25] if vs else ["CCO"]
    return out, stats


def replay20(state, S: Settings20, R, from_post: bool = False):
    if from_post:
        base_post, pc_post = state.base_pre, state.pc_pre
    else:
        base_post, pc_post = FR.stage1(state, S, R)
    v4, st2 = FR.stage2(base_post, pc_post, state.mids, S)
    if S.u2 is not None:
        v4 = {mid: S.u2(mid, v4[mid], state, S, R) for mid in state.mids}
    final, st3 = stage3(v4, state, S, R, state_pc_lists=pc_post)
    return final, {"stage2": st2, "stage3": st3}, v4


def replace_pubchem(state, mf: dict, scores_gl: dict | None = None):
    """I1: new State whose PubChem lists are the Mirror-first non-pool lists.

    mf: {molecule_id: dict(smiles=[...], keys=[...], score=[...])} (non-pool, ordered, <= 25). Molecules without an entry keep the channel's list.
    `pc_fz` becomes the Mirror-first score (the quantity the stage-1 same-formula re-rank and `fz0` use); fz_top / S / top_pop / best_pool_fz (the gates) stay the channel's.
    scores_gl: {molecule_id: {smiles: forward score}} to merge into the GL slot (the Mirror scored these candidates in the Mirror-first stage).
    """
    st = FR.State(state.base_pre, copy.deepcopy(state.pc_pre), state.eng, state.ice, copy.deepcopy(state.gl) if scores_gl else state.gl, state.mids, state.overflow)
    st.gl2 = state.gl2
    for mid, m in mf.items():
        p = st.pc_pre.get(mid)
        if p is None or not m.get("smiles"):
            continue
        p["pc"], p["pc_keys"], p["pc_fz"] = list(m["smiles"]), list(m["keys"]), [float(x) for x in m["score"]]
        p.pop("pc_form", None)
    if scores_gl:
        for mid, d in scores_gl.items():
            cur = st.gl.setdefault(str(mid), {})
            for smi, v in d.items():
                cur.setdefault(smi, v)
    return st
