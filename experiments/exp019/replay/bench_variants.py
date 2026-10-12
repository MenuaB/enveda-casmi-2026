"""EXP019 B/C: G1's replay settings, the audit grid, and the states (native dump scores, or observation-stage scores) the variants run on.

Everything here produces ranked LISTS only; no label is read. Scoring happens in evaluate_bench.py / run_audit.py, which enforce the half-C ledger.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


FR = _load("fusion_replay19", HERE / "fusion_replay19.py")
import obs_scores as O  # noqa: E402

# G1 = EXP017 F3 + window 80 + ICEBERG fallback + metric fusion + safe tail (EXP018 package_g1.json). Every other Settings field keeps its F3 default:
# base_ice False, cell19_ice False, promotion on (s_tau 6, pop_tau 5, rel_promote 250), lib_tau .9, rel_th 600, alpha .6, k 3, ice_pc on.
G1_OVERRIDES = dict(window=80, ice_fallback="blind", metric_fusion=True, safe_tail=True)


def settings(overrides: dict | None = None, base: dict | None = None) -> "FR.Settings":
    s = FR.Settings()
    for k, v in {**G1_OVERRIDES, **(base or {}), **(overrides or {})}.items():
        setattr(s, k, v)
    return s


# name -> (component, kind, overrides, state_mode). kind: removal (eligible for R), addition (a G1-off component switched on), sensitivity (+-30% / alternatives).
# state_mode: which GL-slot source the variant uses ("mirror" = G1's slot; "none"; "glacier").
GRID = {
    "G1": ("reference", "reference", {}, "mirror"),
    # ---- V18 promotion
    "promotion_off": ("V18 promotion", "removal", dict(promotion=False), "mirror"),
    "S_tau-30%": ("V18 promotion", "sensitivity", dict(s_tau=4.2), "mirror"),
    "S_tau+30%": ("V18 promotion", "sensitivity", dict(s_tau=7.8), "mirror"),
    "pop_tau-30%": ("V18 promotion", "sensitivity", dict(pop_tau=3.5), "mirror"),
    "pop_tau+30%": ("V18 promotion", "sensitivity", dict(pop_tau=6.5), "mirror"),
    "rel_promote-30%": ("V18 promotion", "sensitivity", dict(rel_promote=175.0), "mirror"),
    "rel_promote+30%": ("V18 promotion", "sensitivity", dict(rel_promote=325.0), "mirror"),
    "promo_all-30%": ("V18 promotion", "sensitivity", dict(s_tau=4.2, pop_tau=3.5, rel_promote=175.0), "mirror"),
    "promo_all+30%": ("V18 promotion", "sensitivity", dict(s_tau=7.8, pop_tau=6.5, rel_promote=325.0), "mirror"),
    # ---- ICEBERG
    "ice_pc_off": ("ICEBERG re-rank of the PubChem list", "removal", dict(ice_pc=False), "mirror"),
    "ice_base_on": ("ICEBERG on the base list (off in G1)", "addition", dict(base_ice=True), "mirror"),
    "ice_postfusion_on": ("ICEBERG after fusion (off in G1)", "addition", dict(cell19_ice=True), "mirror"),
    "ice_fallback_off": ("ICEBERG fallback", "removal", dict(ice_fallback="off"), "mirror"),
    # ---- window, fusion, tail
    "window_40": ("GLACIER/Mirror window 80", "removal", dict(window=40), "mirror"),
    "metric_fusion_off": ("Metric fusion", "removal", dict(metric_fusion=False), "mirror"),
    "safe_tail_off": ("Safe tail", "removal", dict(safe_tail=False), "mirror"),
    "alpha-30%": ("Fusion alpha / k", "sensitivity", dict(alpha=0.42), "mirror"),
    "alpha+30%": ("Fusion alpha / k", "sensitivity", dict(alpha=0.78), "mirror"),
    "k-30%": ("Fusion alpha / k", "sensitivity", dict(krr=2.1), "mirror"),
    "k+30%": ("Fusion alpha / k", "sensitivity", dict(krr=3.9), "mirror"),
    # ---- library gate, relative gate, slots
    "lib_gate_.85": ("Library gate", "sensitivity", dict(lib_tau=0.85), "mirror"),
    "lib_gate_.95": ("Library gate", "sensitivity", dict(lib_tau=0.95), "mirror"),
    "lib_gate_off": ("Library gate", "removal", dict(lib_tau=1e9), "mirror"),
    "rel_th-30%": ("Relative gate / slots", "sensitivity", dict(rel_th=420.0), "mirror"),
    "rel_th+30%": ("Relative gate / slots", "sensitivity", dict(rel_th=780.0), "mirror"),
    "rel_gate_off_all_gentle": ("Relative gate / slots", "removal", dict(rel_th=1e18), "mirror"),
    "slots_all_aggressive": ("Relative gate / slots", "sensitivity", dict(rel_th=-1e18), "mirror"),
    # ---- forward-model slot (ours; informational, not a borrowed component)
    "forward_slot_none": ("Mirror in the GL slot (ours)", "removal_ours", {}, "none"),
    "forward_slot_glacier": ("Mirror in the GL slot (ours)", "removal_ours", {}, "glacier"),
}
BORROWED_REMOVALS = [n for n, (_, kind, _, _) in GRID.items() if kind == "removal"]


class Scores:
    """The observation-stage scores of one instrumented run, aggregated once."""

    def __init__(self, te, ice_path, gl_path, mirror_path):
        self.te = te
        self.spectra = O.spectra_index(te)
        self.ice = O.load(ice_path)
        gl_ps, mir_ps = O.load(gl_path), O.load(mirror_path)
        self.gl_ps, self.mir_ps = gl_ps, mir_ps
        self.mirror = O.mean_scores(mir_ps, self.spectra)
        self.glacier = O.mean_scores(gl_ps, self.spectra)
        self.u1 = O.routed_scores(gl_ps, mir_ps, self.spectra)
        self.u1b1, self.u1b2 = O.u1b_scores(gl_ps, mir_ps, self.spectra)
        self.coverage = O.coverage(self.spectra, gl_ps, mir_ps)


def make_state(raw_state: "FR.State", scores: Scores | None, gl_mode: str = "mirror") -> "FR.State":
    """A copy of the pre-rerank state whose forward-model scores come from `scores` (observation stage) in the requested GL-slot mode."""
    st = FR.State(raw_state.base_pre, raw_state.pc_pre, raw_state.eng, raw_state.ice, raw_state.gl, raw_state.mids, raw_state.overflow)
    if scores is None:
        return st
    st.ice = scores.ice
    if gl_mode == "mirror":
        st.gl = scores.mirror
    elif gl_mode == "none":
        st.gl = {}
    elif gl_mode == "glacier":
        st.gl = scores.glacier
    elif gl_mode == "u1":
        st.gl = scores.u1
    elif gl_mode == "u1b":
        st.gl, st.gl2 = scores.u1b1, scores.u1b2
    else:
        raise ValueError(gl_mode)
    return st
