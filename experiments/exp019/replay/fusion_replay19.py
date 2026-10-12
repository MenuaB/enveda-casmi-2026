"""EXP019: EXP018's fusion replay (experiments/exp018/replay/fusion_replay.py), extended. EXP018 A3 docstring follows.

EXP019 additions (defaults reproduce EXP018 exactly; tests/test_replay_regression.py):
  * Settings.gl2_weight > 0 : a second re-scorer dict (State.gl2) enters rerank_multi next to ICEBERG and the GL slot, the GL slot weight split
    (1 - gl2_weight, gl2_weight). Used by U1b (z-average of GLACIER and Mirror).
  * Settings.u2 : an optional hook (callable) applied to the stage-2 lists before fusion (the gated deeper PubChem channel).
EXP018 A3: CPU replay of the post-forward-model stages of the F/P notebooks.

The notebooks' cells after the forward-model scoring are, in order:
  stage 1  (forward rerank loop)   base list re-rank (P only: BASE_ICE) and PubChem-list same-formula re-rank
  stage 2  (gated PubChem merge)   interleave / promote PubChem proposals into the base list
  stage 3  (two-engine fusion)     reciprocal-rank fusion with engine 2, then same-formula forward re-rank
This module re-implements those three loops against the dumped state and calls the pinned `fuse.py` / `gl_fuse.py`
arithmetic unchanged. `Settings` default to the arm being replayed; every deviation from the notebook is an explicit
named field so a setting can be scored on SHADOW without a GPU. Proof of exactness: `verify.py` / the A3 report.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import math
import pickle
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

D14 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/inputs/full")
ICE_PKG = D14 / "casmi26-iceberg"
GL_PKG = D14 / "casmi26-glacier"
CHEM_PY = D14 / "casmi26-v4b-models/code/casmi/chem.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


ice_fuse = _load("ice_fuse_pinned", ICE_PKG / "fuse.py")
gl_fuse = _load("gl_fuse_pinned", GL_PKG / "gl_fuse.py")
chem = _load("casmi_chem_pinned", CHEM_PY)


# ------------------------------------------------------------------------------------------------ resolver ----
def compute_sk(smiles: str):
    return chem.score_key(smiles)


def compute_form(smiles: str):
    """CalcMolFormula, falling back to the SMILES itself (the notebooks' _form / _form2)."""
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    try:
        return CalcMolFormula(Chem.MolFromSmiles(smiles))
    except Exception:
        return smiles


def compute_mid(smiles: str):
    """Metric identity of the public V1.1 tail: (official IK14 after stereo strip, heavy-atom composition)."""
    from rdkit import Chem
    key = comp = None
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is not None:
            comp = {}
            for atom in mol.GetAtoms():
                if atom.GetSymbol() != "H":
                    comp[atom.GetSymbol()] = comp.get(atom.GetSymbol(), 0) + 1
            comp = tuple(sorted(comp.items()))
            Chem.RemoveStereochemistry(mol)
            ik = Chem.MolToInchiKey(_TAUT().Canonicalize(mol))
            key = ik[:14] if ik else None
    except (ValueError, RuntimeError, TypeError):
        key = None
    return (key, comp) if key else None


def _all3(smiles: str):
    return smiles, compute_sk(smiles), compute_form(smiles), compute_mid(smiles)


class Resolver:
    """Cached score_key (the notebook's fuse2 identity), formula and metric identity per SMILES."""

    def __init__(self, cache_path: Path | None = None):
        self.cache_path = cache_path
        self.score_key: dict = {}
        self.formula: dict = {}
        self.metric_id: dict = {}
        if cache_path and cache_path.exists():
            blob = pickle.load(open(cache_path, "rb"))
            self.score_key, self.formula, self.metric_id = blob["score_key"], blob["formula"], blob["metric_id"]

    def save(self) -> None:
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.cache_path.with_suffix(".tmp")
            pickle.dump({"score_key": self.score_key, "formula": self.formula, "metric_id": self.metric_id}, open(tmp, "wb"))
            tmp.replace(self.cache_path)

    def prefill(self, smiles, procs: int = 8) -> None:
        """Compute score key, formula and metric identity for every missing SMILES in parallel."""
        from multiprocessing import Pool
        missing = sorted({x for x in smiles if x not in self.score_key or x not in self.formula or x not in self.metric_id})
        if not missing:
            return
        with Pool(procs) as pool:
            for sm, sk, fo, mi in pool.map(_all3, missing, chunksize=128):
                self.score_key[sm], self.formula[sm], self.metric_id[sm] = sk, fo, mi

    def sk(self, smiles: str):
        if smiles not in self.score_key:
            self.score_key[smiles] = compute_sk(smiles)
        return self.score_key[smiles]

    def form(self, smiles: str):
        if smiles not in self.formula:
            self.formula[smiles] = compute_form(smiles)
        return self.formula[smiles]

    def mid(self, smiles: str):
        if smiles not in self.metric_id:
            self.metric_id[smiles] = compute_mid(smiles)
        return self.metric_id[smiles]


_taut_cache: list = []


def _TAUT():
    if not _taut_cache:
        from rdkit import RDLogger
        from rdkit.Chem.MolStandardize import rdMolStandardize
        RDLogger.DisableLog("rdApp.*")
        _taut_cache.append(rdMolStandardize.TautomerEnumerator())
    return _taut_cache[0]


# ------------------------------------------------------------------------------------------------ settings ----
@dataclass
class Settings:
    # ---- stage 1 (cell 18 loop)
    base_ice: bool = False            # P: True. ICEBERG(+forward) re-rank of the 60-long base list inside same-formula groups
    ice_pc: bool = True               # same-formula re-rank of the PubChem list (needs pc_form)
    ice_lam: float = 1.0
    gl_lam: float = 1.0
    topn: int = 60
    lib_tau: float = 0.9
    # ---- stage 2 (gated merge)
    rel_th: float = 600.0
    slots_agg: tuple = (2, 4, 6, 8, 10)
    slots_gentle: tuple = (4, 8, 12, 16, 20)
    promotion: bool = True            # V18 CLAW promotion rule; P has none
    s_tau: float = 6.0
    pop_tau: float = 5.0
    rel_promote: float = 250.0
    # ---- stage 3 (fusion)
    alpha: float = 0.6
    krr: float = 3.0
    window: int = 40                  # fuse2 shortlist size (public .438 notebook: 80)
    cell19_ice: bool = False          # P: True (ICEBERG term next to the forward model after fusion)
    ice_fallback: str = "off"         # off | blind: ICEBERG-only re-rank for molecules with no forward scores (public .438)
    metric_fusion: bool = False       # nursrijan: one vote per metric identity per engine, compact ranks
    safe_tail: bool = False           # public V1.1: metric-identity dedup + overflow backfill (no DreaMS)
    gl2_weight: float = 0.0           # EXP019 U1b: share of the GL-slot weight given to State.gl2 (0 = off, EXACTLY EXP018)
    u2: object = None                 # EXP019 U2: hook(mid, final_list, state, S, R) -> list, applied to the stage-2 list of every molecule
    extras: dict = field(default_factory=dict)

    @staticmethod
    def for_arm(arm: str) -> "Settings":
        if arm == "P":
            return Settings(base_ice=True, promotion=False, cell19_ice=True)
        if arm in ("F1", "F3"):
            return Settings()
        raise ValueError(arm)


# --------------------------------------------------------------------------------------------------- state ----
@dataclass
class State:
    """Everything the post-forward stages read."""
    base_pre: dict            # mid -> (smis, keys, lib_max, scs, forms)   (60-long) or (smis[:25], keys[:25], lib_max)
    pc_pre: dict              # mid -> dict(pc, pc_keys, pc_fz, fz_top, S, top_pop, best_pool_fz, ...)
    eng: dict
    ice: dict
    gl: dict
    mids: list                # output order (sample_submission order)
    overflow: dict = field(default_factory=dict)
    gl2: dict = field(default_factory=dict)   # EXP019: second GL-slot scorer (U1b)


def load_state(run: Path, arm: str, sample_ids: list[str], pc_truncate: int | None = None) -> State:
    """From a run directory: P uses the pre-rerank dump; F1/F3 use the post-rerank dump + pc_lists.json (their base list
    is not re-ranked, BASE_ICE is off) so stage 1 can be replayed from the raw PubChem lists."""
    if (run / "exp018_pre_dump.pkl").exists():
        d = pickle.load(open(run / "exp018_pre_dump.pkl", "rb"))
        return State(d["BASE_PRE"], d["PC_PRE"], d["ENG"], d["ICE_SCORES"], d["GL_SCORES"], sample_ids)
    d = pickle.load(open(run / "exp017_stage_dump.pkl", "rb"))
    pc_raw = json.load(open(run / "pc_lists.json"))
    if pc_truncate:  # G2: the notebook keeps the deep list for the join and truncates what every later stage sees
        for p in pc_raw.values():
            for k in ("pc", "pc_fz", "pc_keys"):
                p[k] = p[k][:pc_truncate]
    return State(d["BASE"], pc_raw, d["ENG"], d["ICE_SCORES"], d["GL_SCORES"], sample_ids)


def load_post_state(run: Path, sample_ids: list[str]) -> State:
    """Post-rerank dump as written (stage 1 already applied by the notebook): replay stages 2-3 only."""
    d = pickle.load(open(run / "exp017_stage_dump.pkl", "rb"))
    return State(d["BASE"], d["PC"], d["ENG"], d["ICE_SCORES"], d["GL_SCORES"], sample_ids)


# --------------------------------------------------------------------------------------------------- stages ----
def _gl_of(gl: dict, mid) -> dict:
    g = gl.get(str(mid), {}) if isinstance(gl, dict) else {}
    return g if isinstance(g, dict) and any(v is not None for v in g.values()) else {}


def _gl_rerank(S: Settings, order0, smis, keys, scs, forms, ice, gl, top_n, gl2=None):
    if not gl:
        return order0
    try:
        if S.gl2_weight > 0 and gl2:
            return gl_fuse.rerank_multi(smis, keys, scs, forms, [ice, gl, gl2], [S.ice_lam, S.gl_lam * (1 - S.gl2_weight), S.gl_lam * S.gl2_weight], top_n=top_n)
        return gl_fuse.rerank_multi(smis, keys, scs, forms, [ice, gl], [S.ice_lam, S.gl_lam], top_n=top_n)
    except Exception:
        return order0


def stage1(state: State, S: Settings, R: Resolver):
    """Cell-18 loop. Returns (base_post, pc_post) without mutating the state."""
    base_post, pc_post = {}, copy.deepcopy(state.pc_pre)
    for m, tup in state.base_pre.items():
        if len(tup) == 5:
            smis, keys, lib_max, scs, forms = tup
        else:  # post-dump style: 25-long list, no scores/forms (only valid when base_ice is off)
            smis, keys, lib_max = tup
            scs = forms = None
        ice = state.ice.get(str(m), {}) if state.ice else {}
        gl = _gl_of(state.gl, m)
        gl2 = _gl_of(state.gl2, m) if state.gl2 else {}
        if S.base_ice and ice and any(v is not None for v in ice.values()):
            if scs is None:
                raise ValueError("base_ice replay needs the pre-rerank base list with scores and forms")
            order = ice_fuse.rerank(smis, keys, scs, forms, ice, lam=S.ice_lam, top_n=S.topn)
            order = _gl_rerank(S, order, smis, keys, scs, forms, ice, gl, S.topn, gl2)
            smis, keys = [smis[i] for i in order], [keys[i] for i in order]
        base_post[m] = (list(smis[:25]), list(keys[:25]), lib_max)
        p = pc_post.get(m) if (S.ice_pc and isinstance(pc_post, dict)) else None
        if p is not None and p.get("pc") and lib_max < S.lib_tau and "pc_form" not in p:
            p["pc_form"] = [R.form(x) for x in p["pc"]]
        if p and p.get("pc_form") and ice:
            o = ice_fuse.rerank(p["pc"], p["pc_keys"], p["pc_fz"], p["pc_form"], ice, lam=S.ice_lam, top_n=25)
            o = _gl_rerank(S, o, p["pc"], p["pc_keys"], p["pc_fz"], p["pc_form"], ice, gl, 25, gl2)
            fz0 = p["pc_fz"][0]
            p["pc"] = [p["pc"][i] for i in o]
            p["pc_keys"] = [p["pc_keys"][i] for i in o]
            p["pc_fz"] = [fz0] + [p["pc_fz"][i] for i in o][1:]
    return base_post, pc_post


def merge(base, base_keys, pc, pc_keys, slots, n=25):
    bk = set(base_keys)
    pcs = [s for s, k in zip(pc, pc_keys) if k not in bk]
    out, bi, pj = [], 0, 0
    for pos in range(1, n + 1):
        if pos in slots and pj < len(pcs):
            out.append(pcs[pj])
            pj += 1
        elif bi < len(base):
            out.append(base[bi])
            bi += 1
        elif pj < len(pcs):
            out.append(pcs[pj])
            pj += 1
    return out


def promote(base, base_keys, pc, pc_keys, slots, n=25):
    usual = merge(base, base_keys, pc, pc_keys, slots, n=n)
    if not pc:
        return usual
    top = pc[0]
    return ([top] + [x for x in usual if x != top])[:n]


def stage2(base_post: dict, pc_post: dict, mids: list, S: Settings):
    """Cell-20 gated merge. Returns {mid: [smiles]} exactly as written to submission.csv at that point."""
    out, stats = {}, dict(untouched=0, gentle=0, aggressive=0, no_pc=0, promoted=0)
    for mid in mids:
        smis, keys, lib_max = base_post.get(mid, ([], [], 0.0))
        p = pc_post.get(mid)
        if p is None or not p["pc"]:
            stats["no_pc"] += 1
            final = smis
        elif lib_max >= S.lib_tau:
            stats["untouched"] += 1
            final = smis
        else:
            rel = (p["fz_top"] if p.get("fz_top") is not None else p["pc_fz"][0]) - p["best_pool_fz"] if np.isfinite(p["best_pool_fz"]) else 1e9
            slots = S.slots_agg if rel > S.rel_th else S.slots_gentle
            stats["aggressive" if rel > S.rel_th else "gentle"] += 1
            s_val = p.get("S")
            pop_top = float(p.get("top_pop") or 0.0)
            if S.promotion and ((s_val is not None and float(s_val) > S.s_tau and pop_top >= S.pop_tau) or (rel > S.rel_promote)):
                stats["promoted"] += 1
                final = promote(smis, keys, p["pc"], p["pc_keys"], slots)
            else:
                final = merge(smis, keys, p["pc"], p["pc_keys"], slots)
        if not final:
            final = ["CCO"]
        out[mid] = list(final[:25])
    return out, stats


def _fuse2(R: Resolver, S: Settings, v_smis, e_smis, e_keys, n):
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
    order = sorted(sc, key=lambda k: -sc[k])[:n]
    return [smi_of[k] for k in order], order, [sc[k] for k in order]


def _metric_fusion(R: Resolver, first, second, alpha, offset, limit):
    """nursrijan's metric_identity_fusion: one vote per metric identity per engine, ranks compacted over unique identities."""
    scores, reps = {}, {}
    for candidates, weight in ((first, 1.0), (second, alpha)):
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


def safe_extend(R: Resolver, original, extra, limit=25):
    out, seen = [], set()
    for smi in list(original) + list(extra):
        smi = str(smi).strip()
        ident = R.mid(smi)
        if ident is not None and ident not in seen:
            seen.add(ident)
            out.append(smi)
            if len(out) == limit:
                break
    return out


def stage3(v4: dict, state: State, S: Settings, R: Resolver, state_pc_lists: dict | None = None):
    """Cell-22 fusion. v4 = stage-2 lists. Returns ({mid: [smiles]}, stats). `state_pc_lists` (post-rerank PubChem lists) feeds the safe tail."""
    out, stats = {}, dict(fused=0, ice_fallback=0, reordered=0, top1_changed=0)
    for mid in state.mids:
        vs = [x for x in v4[mid] if x and x != "CCO"]
        e = state.eng.get(str(mid))
        original = list(v4[mid])
        if e and e["smiles"]:
            stats["fused"] += 1
            if S.metric_fusion:
                fsm, fsc = _metric_fusion(R, vs, e["smiles"], S.alpha, S.krr, S.window)
                fk = [R.sk(s) or s for s in fsm]
            else:
                fsm, fk, fsc = _fuse2(R, S, vs, e["smiles"], e["keys"], S.window)
            ice = state.ice.get(str(mid), {}) if isinstance(state.ice, dict) else {}
            if ice:
                try:
                    g = _gl_of(state.gl, mid)
                    use_ice = S.cell19_ice or (S.ice_fallback == "blind" and not g)
                    forms = [R.form(x) for x in fsm]
                    o = ice_fuse.rerank(fsm, fk, fsc, forms, (ice if use_ice else {}), lam=S.ice_lam, top_n=len(fsm))
                    if g:
                        g2 = _gl_of(state.gl2, mid) if (S.gl2_weight > 0 and state.gl2) else {}
                        if g2:
                            o = gl_fuse.rerank_multi(fsm, fk, fsc, forms, [(ice if S.cell19_ice else {}), g, g2],
                                                     [S.ice_lam, S.gl_lam * (1 - S.gl2_weight), S.gl_lam * S.gl2_weight], top_n=len(fsm))
                        else:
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
                # public V1.1 tail: first occurrence of every metric identity in order, then fill vacant ranks from the fused
                # overflow, the stage-2 list, engine 2 and the PubChem list. (The base list beyond rank 25 is not in the F1/F3
                # dumps; it matters only for molecules with fewer than 25 unique identities.)
                pcl = (state_pc_lists.get(mid) or {}).get("pc", []) if state_pc_lists else []
                vs = safe_extend(R, vs[:25], overflow + original + list(e["smiles"]) + list(pcl))
        elif S.safe_tail and vs:
            vs = safe_extend(R, vs, [])
        out[mid] = vs[:25] if vs else ["CCO"]
    return out, stats


def replay(state: State, S: Settings, R: Resolver, from_post: bool = False):
    """Full replay. `from_post=True` skips stage 1 (state already holds the notebook's post-rerank BASE/PC)."""
    if from_post:
        base_post, pc_post = state.base_pre, state.pc_pre
    else:
        base_post, pc_post = stage1(state, S, R)
    v4, st2 = stage2(base_post, pc_post, state.mids, S)
    if S.u2 is not None:
        v4 = {mid: S.u2(mid, v4[mid], state, S, R) for mid in state.mids}
    final, st3 = stage3(v4, state, S, R, state_pc_lists=pc_post)
    return final, {"stage2": st2, "stage3": st3}, v4


def read_submission(path: Path) -> dict:
    import pandas as pd
    df = pd.read_csv(path)
    return {str(m): [x for x in str(s).split(";")] for m, s in zip(df.molecule_id, df.smiles)}


def compare(replayed: dict, submission: dict) -> dict:
    """Exact comparison of ranked SMILES lists (strings, order)."""
    mismatched = [m for m in submission if replayed.get(m) != submission[m]]
    return {"molecules": len(submission), "exact": len(submission) - len(mismatched), "mismatched": mismatched[:10],
            "n_mismatched": len(mismatched)}
