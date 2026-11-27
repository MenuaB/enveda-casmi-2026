"""EXP031 N2M2B: the one expression `variants.mirror_port(..., keep_gl=True)` changes in EXP027's patched overlay cell, on EXP027's synthetic world.
A Mirror molecule with both ICEBERG and GLACIER evidence must get EXP024's B2 result (ICEBERG + GLACIER + Mirror); every other molecule must get EXP027's (B1) result."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp027/tests"))
import test_mw2 as T  # noqa: E402

B1 = '[ice, _mir], [scope["ICE_LAM"], _ml], top_n=len(candidates))'
B2 = ('([ice, gl, _mir] if (ice and gl) else [ice, _mir]), ([scope["ICE_LAM"], scope["GL_LAM"], _ml] if (ice and gl) else [scope["ICE_LAM"], _ml]), '
      'top_n=len(candidates))')


def test_keep_gl_expression_is_the_builders():
    src = (REPO / "experiments/exp031/scripts/variants.py").read_text()
    assert src.count(B1) == 1 and src.count(B2[:B2.index("top_n")]) == 1 and src.count("'top_n=len(candidates))')") == 1


@T.needs_a0
@T.needs_mirror
def test_keep_gl_equals_exp024_b2_where_both_sources_exist():
    base = T.cell_with("def _factorial_entry")
    patched = T.L.patch_overlay(base)
    assert patched.count(B1) == 1
    kept = patched.replace(B1, B2).replace('audit["mirror_rows"] = True\n', 'audit["mirror_rows"] = True\n            audit["mirror_keep_gl"] = bool(ice and gl)\n', 1)
    import ast
    ast.parse(kept)
    import arms as A
    exp024 = base
    for old, new in ((A.OVERLAY_AUDIT_OLD, A.OVERLAY_AUDIT_NEW), (A.OVERLAY_BRANCH_OLD, A.OVERLAY_BRANCH_NEW), (A.OVERLAY_REPORT_OLD, A.OVERLAY_REPORT_NEW)):
        exp024 = exp024.replace(old, new)
    names = ("_finite_coverage", "rerank_row")
    f_b1 = T.extract_defs(patched, "_factorial_entry", names)["rerank_row"]
    f_keep = T.extract_defs(kept, "_factorial_entry", names)["rerank_row"]
    f_024 = T.extract_defs(exp024, "_factorial_entry", names)["rerank_row"]
    w = T.World(n=200, seed=11)
    r_b1 = T.run_all(w, f_b1, w.scope(2.0))
    r_keep = T.run_all(w, f_keep, w.scope(2.0))
    r_024 = T.run_all(w, f_024, w.scope(2.0, arm="B2"))
    both = other = moved = 0
    for mid in w.mids:
        res, audit = r_keep[mid]
        if audit.get("mirror_keep_gl"):
            both += 1
            assert res == r_024[mid][0], mid            # ICEBERG + GLACIER + Mirror, as EXP024's B2
            moved += res != r_b1[mid][0]
        else:
            other += 1
            assert res == r_b1[mid][0], mid             # everything else: EXP027's result, unchanged
    assert both >= 10 and other >= 10 and moved >= 3, (both, other, moved)
    print("both", both, "other", other, "lists that differ from B1", moved)
