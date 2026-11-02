"""EXP027 Part F (MIRROR-W2 on A0): the text patches applied to A0's frozen E006 overlay cell (frozen cell 52, `_factorial_entry` / `rerank_row`) and the cell wrappers.

The arm is EXP024's B1 (the Mirror takes the GLACIER slot of the joint re-rank; EXP024 `arms.py`, public .471 at weight 2.0 on B0). Differences from EXP024's text, all intended:
  * B1 only (EXP024's B2 branches are not ported);
  * the Mirror branch requires `MIRROR_LAM > 0`: weight 0 leaves A0's code path untouched (byte-identical output), it is not "B1 with weight 0";
  * the report block is named `exp027_mw2`.
Anchors are the text of A0's frozen cell 52; `patch_overlay` asserts each occurs exactly once.
"""
from __future__ import annotations

import ast

OVERLAY_AUDIT_OLD = '''            "n1_proxy": mid in scope.get("N1_GL_MIDS", set()),
            "joint_ice_proxy_gl": False,
        }
'''
OVERLAY_AUDIT_NEW = '''            "n1_proxy": mid in scope.get("N1_GL_MIDS", set()),
            "joint_ice_proxy_gl": False,
            "mirror_rows": False,
            "mirror_finite_count": 0,
        }
'''
OVERLAY_BRANCH_OLD = '''        before = list(candidates)
        if ice and gl:
            # flexonafft v47: joint ICE + proxy GL only on N1 treatment rows.
'''
OVERLAY_BRANCH_NEW = '''        before = list(candidates)
        # ---- EXP027 Part F (MIRROR-W2): EXP024's B1 arm. A molecule the Mirror scored (no real [M+H]+, >= 1 Mirror-trained-adduct spectrum, >= 2 window candidates finitely covered) gets the Mirror in
        # the GLACIER slot of the joint re-rank: z(ranker) + ICE_LAM z(ICEBERG) + MIRROR_LAM z(Mirror) in the same-formula groups (the N1 proxy GLACIER is not used for it). Weight 0, the control
        # reconstruction (ice_fallback False) and every molecule the Mirror did not score never enter: they take A0's branches below unchanged.
        _ml = float(scope.get("MIRROR_LAM", 0.0))
        _mir = None
        if ice_fallback and _ml > 0.0 and mid in scope.get("MIRROR_MIDS", set()):
            _cand_mir = (scope.get("MIRROR_SCORES") or {}).get(mid) or {}
            if _finite_coverage(_cand_mir, candidates, keys) >= 2:
                _mir = _cand_mir
        if _mir is not None:
            order = scope["gl_fuse"].rerank_multi(
                candidates, keys, scores, [scope["_form2"](s) for s in candidates], [ice, _mir], [scope["ICE_LAM"], _ml], top_n=len(candidates))
            candidates = [candidates[i] for i in order]
            audit["branch"] = "mirror_b1"
            audit["mirror_rows"] = True
            audit["mirror_finite_count"] = _finite_coverage(_mir, candidates, keys)
        elif ice and gl:
            # flexonafft v47: joint ICE + proxy GL only on N1 treatment rows.
'''
OVERLAY_REPORT_OLD = '''            "provenance": provenance,
            "limitations": [
'''
OVERLAY_REPORT_NEW = '''            "exp027_mw2": {
                "mirror_lam": scope.get("MIRROR_LAM"),
                "mirror_rows": sum(a["mirror_rows"] for a in audits),
                "mirror_rows_changed": sum(a["mirror_rows"] and a["changed"] for a in audits),
                "mirror_rows_changed_top1": sum(a["mirror_rows"] and a["changed_top1"] for a in audits),
            },
            "provenance": provenance,
            "limitations": [
'''
PATCHES = (("audit", OVERLAY_AUDIT_OLD, OVERLAY_AUDIT_NEW), ("branch", OVERLAY_BRANCH_OLD, OVERLAY_BRANCH_NEW), ("report", OVERLAY_REPORT_OLD, OVERLAY_REPORT_NEW))


def patch_overlay(text: str) -> str:
    """A0's frozen cell 52 with the three Mirror edits; every anchor must occur exactly once; the result must parse."""
    if "exp027_mw2" in text:
        raise RuntimeError("overlay cell already patched")
    for name, old, _new in PATCHES:
        n = text.count(old)
        if n != 1:
            raise RuntimeError(f"overlay patch {name}: expected exactly one anchor match, got {n}")
    for _name, old, new in PATCHES:
        text = text.replace(old, new)
    ast.parse(text)
    return text


# The Mirror stage cell inserted before the overlay cell is EXP024's `arms.mirror_stage_cell('B1', lam)` (imported by build_mw2.py) with this preamble in front of it
# and the single substitution EXP012_STAGE_RECEIPTS -> EXP025_STAGE_RECEIPTS.
PREAMBLE = '''# EXP027 Part F: the Mirror root is the mount the driver's verification cell checked (size + sha256 of every file, manifest pin, source-checkpoint pin); no other mount is searched.
MIRROR_ROOT = Path(os.environ['EXP027_MIRROR_ROOT'])
if not (MIRROR_ROOT / 'gl_runner.py').is_file() or not (MIRROR_ROOT / 'MANIFEST.json').is_file():
    raise RuntimeError(f'EXP027 verified Mirror mount is not usable: {MIRROR_ROOT}')
'''
