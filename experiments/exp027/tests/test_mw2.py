"""EXP027 Part F (MIRROR-W2 on A0) tests.

Pure-python logic only (no GPU, no RDKit): the patched E006 overlay's `rerank_row` is extracted from A0's real frozen cell and run on synthetic molecules with toy identities, so the
re-rank arithmetic (z within same-formula groups, slot preservation), weight-0 parity, which molecules are touched, and the equivalence with EXP024's B1 text at weight 2.0 are tested
on the code that ships. The Mirror stage cell is exec'd with stubbed runners. Tests that need A0's packaged notebook or the Mirror dataset skip when they are absent.
"""
import ast
import json
import math
import os
import random
import sys
import textwrap
import time
import types
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp027/stage"))
sys.path.insert(0, str(REPO / "experiments/exp027/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp027/partF"))
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp026/stage"))
import mw2_logic as L  # noqa: E402

A0_NB = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/package/a0_final/kaggle/exp025_a0.ipynb")
MIRROR_DIR = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2")
needs_a0 = pytest.mark.skipif(not A0_NB.is_file(), reason="A0's packaged notebook is not mounted")
needs_mirror = pytest.mark.skipif(not (MIRROR_DIR / "gl_fuse.py").is_file(), reason="the Mirror package is not mounted")


# ------------------------------------------------------------------------------------------------------- helpers ---
def frozen_cell_texts():
    import diff_vs_a0 as D
    nb = json.loads(A0_NB.read_text())
    return [D.text(c) for c in D.frozen_cells(nb)]


def cell_with(marker: str) -> str:
    hits = [t for t in frozen_cell_texts() if marker in t]
    assert len(hits) == 1, (marker, len(hits))
    return hits[0]


def extract_defs(text: str, outer: str, names: tuple[str, ...]) -> dict:
    """Functions `names` nested directly inside `def outer` of `text`, compiled into one namespace (as the cell defines them)."""
    tree = ast.parse(text)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == outer)
    ns = {"__name__": "extracted"}
    exec("import hashlib, json, math\nfrom pathlib import Path", ns)
    for node in fn.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            seg = ast.get_source_segment(text, node, padded=True)
            exec(compile(textwrap.dedent(seg), f"{outer}.{node.name}", "exec"), ns)
    assert all(n in ns for n in names), names
    return ns


def toplevel_def(text: str, name: str) -> str:
    tree = ast.parse(text)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(text, node)


def load_gl_fuse():
    import importlib.util
    spec = importlib.util.spec_from_file_location("gl_fuse_mirror", MIRROR_DIR / "gl_fuse.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load_ice_fuse():
    import importlib.util
    p = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/assets/dmitriigluzdov__casmi26-attributed-v4g-reproduction-assets/casmi26-iceberg/fuse.py")
    spec = importlib.util.spec_from_file_location("ice_fuse_a0", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def toy_identity(s):
    return (str(s).strip().upper(), "h") if s else None


def toy_safe_extend_ns():
    ns = {"metric_identity": toy_identity}
    exec(toplevel_def(cell_with("def safe_extend"), "safe_extend"), ns)
    return ns["safe_extend"]


def toy_metric_fusion():
    ns = {}
    exec(toplevel_def(cell_with("Independent experimental overlay"), "metric_fusion"), ns)
    return ns["metric_fusion"]


def zscore(vals):
    v = np.array([x for x in vals if x is not None], float)
    if len(v) < 2 or not v.std(ddof=1) > 0:
        return [0.0] * len(vals)
    mu, sd = v.mean(), v.std(ddof=1)
    return [0.0 if x is None else (x - mu) / sd for x in vals]


class World:
    """Synthetic molecules with toy SMILES ('s<mol>_<k>'), four formulas, random ICE / GLACIER / Mirror evidence."""

    def __init__(self, n=60, seed=7):
        rng = random.Random(seed)
        self.mids = [f"m{i}" for i in range(n)]
        self.form = {}
        self.prefusion, self.eng, self.ice, self.gl, self.mirror = {}, {}, {}, {}, {}
        self.mirror_mids, self.n1, self.frag = set(), set(), {}
        for mid in self.mids:
            pool = [f"s{mid}_{k}" for k in range(45)]
            for s in pool:
                self.form[s] = f"F{rng.randrange(4)}"
            self.prefusion[mid] = rng.sample(pool, 30)
            self.eng[mid] = dict(smiles=rng.sample(pool, 25), keys=[])
            kind = rng.choice(["none", "ice", "ice", "gl", "both"])
            if kind in ("ice", "both"):
                self.ice[mid] = {s: rng.random() for s in pool if rng.random() < 0.7}
            if kind in ("gl", "both"):
                self.gl[mid] = {s: rng.random() for s in pool if rng.random() < 0.7}
            if mid in self.gl and rng.random() < 0.5:
                self.n1.add(mid)
            if kind == "none" and rng.random() < 0.5:
                self.frag[mid] = {s: rng.random() for s in pool if rng.random() < 0.6}
            if rng.random() < 0.6:                               # Mirror-eligible (no real [M+H]+)
                self.mirror_mids.add(mid)
                cover = 0.7 if rng.random() < 0.85 else 0.02      # a few molecules with (almost) no finite coverage
                self.mirror[mid] = {s: rng.random() for s in pool if rng.random() < cover}
        # a molecule WITH a real [M+H]+ never enters MIRROR_MIDS, even if Mirror scores for it existed
        stray = self.mids[-1]
        self.mirror_mids.discard(stray)
        self.stray = stray
        self.mirror[stray] = {s: random.Random(1).random() for s in self.prefusion[stray]}

    def scope(self, lam, arm=None):
        safe_extend = toy_safe_extend_ns()
        ice_fuse, gl_fuse = load_ice_fuse(), load_gl_fuse()
        sc = dict(
            ENG=self.eng, PREFUSION_LISTS=self.prefusion, metric_fusion=toy_metric_fusion(), metric_identity=toy_identity, ALPHA=0.6, KRR=3.0,
            chem=types.SimpleNamespace(score_key=lambda s: str(s).upper()), ICE_SCORES=self.ice, gl_of=lambda m: self.gl.get(m, {}), N1_GL_MIDS=self.n1,
            gl_fuse=gl_fuse, ice_fuse=ice_fuse, _form2=lambda s: self.form[s], ICE_LAM=1.0, GL_LAM=1.0, FRAG_GAP=self.frag, safe_extend=safe_extend,
            MIRROR_MIDS=self.mirror_mids, MIRROR_SCORES=self.mirror, MIRROR_LAM=lam)
        if arm:
            sc["EXP024_ARM"] = arm
        return sc

    def original(self, mid):
        return list(self.prefusion[mid][:25])


def run_all(world, fn, scope, ice_fallback=True):
    out = {}
    for mid in world.mids:
        res, audit = fn(scope, mid, world.original(mid), window=40, ice_fallback=ice_fallback, processed=True)
        out[mid] = (res, audit)
    return out


@pytest.fixture(scope="module")
def fns():
    if not A0_NB.is_file() or not (MIRROR_DIR / "gl_fuse.py").is_file():
        pytest.skip("A0 notebook or Mirror package not mounted")
    base = cell_with("def _factorial_entry")
    patched = L.patch_overlay(base)
    import arms as A
    exp024 = base
    for old, new in ((A.OVERLAY_AUDIT_OLD, A.OVERLAY_AUDIT_NEW), (A.OVERLAY_BRANCH_OLD, A.OVERLAY_BRANCH_NEW), (A.OVERLAY_REPORT_OLD, A.OVERLAY_REPORT_NEW)):
        assert exp024.count(old) == 1
        exp024 = exp024.replace(old, new)
    names = ("_finite_coverage", "rerank_row")
    return dict(base=extract_defs(base, "_factorial_entry", names)["rerank_row"], patched=extract_defs(patched, "_factorial_entry", names)["rerank_row"],
                exp024=extract_defs(exp024, "_factorial_entry", names)["rerank_row"], base_text=base, patched_text=patched)


# ------------------------------------------------------------------------------------------------------ the patch ---
@needs_a0
def test_patch_is_three_anchored_edits_and_parses():
    base = cell_with("def _factorial_entry")
    patched = L.patch_overlay(base)
    ast.parse(patched)
    for _n, old, new in L.PATCHES:
        assert base.count(old) == 1 and patched.count(new) == 1
    # removing the added lines restores A0's cell exactly (the edit only adds, apart from the one `if` -> `elif` keyword)
    restored = patched
    for _n, old, new in L.PATCHES:
        restored = restored.replace(new, old)
    assert restored == base
    with pytest.raises(RuntimeError):
        L.patch_overlay(patched)                        # not idempotent: a second application is refused
    with pytest.raises(RuntimeError):
        L.patch_overlay(base.replace("before = list(candidates)", "before = list(candidates)  "))   # a missing anchor is refused


@needs_a0
def test_exp024_anchors_are_the_same_old_text():
    import arms as A
    assert (A.OVERLAY_AUDIT_OLD, A.OVERLAY_BRANCH_OLD, A.OVERLAY_REPORT_OLD) == (L.OVERLAY_AUDIT_OLD, L.OVERLAY_BRANCH_OLD, L.OVERLAY_REPORT_OLD)


def test_trained_adducts_tied_to_upstream():
    import arms as A
    import nc_stage
    import probe_rows
    assert set(A.TRAINED) == set(nc_stage.MIRROR_ADDUCTS) == set(probe_rows.MIRROR_ADDUCTS) and len(A.TRAINED) == 8


# --------------------------------------------------------------------------------------------- overlay behaviour ---
@needs_a0
@needs_mirror
def test_weight_zero_is_a0_exactly(fns):
    w = World()
    ref = run_all(w, fns["base"], w.scope(0.0))
    new = run_all(w, fns["patched"], w.scope(0.0))
    assert set(w.mirror_mids) and any(m in w.mirror_mids for m in w.mids)
    for mid in w.mids:
        assert new[mid][0] == ref[mid][0], mid
        a_new, a_ref = dict(new[mid][1]), dict(ref[mid][1])
        assert a_new.pop("mirror_rows") is False and a_new.pop("mirror_finite_count") == 0
        assert a_new == a_ref
    # a scope without the Mirror variables at all (a notebook without the stage) is also A0
    sc = w.scope(0.0)
    for k in ("MIRROR_MIDS", "MIRROR_SCORES", "MIRROR_LAM"):
        sc.pop(k)
    assert all(run_all(w, fns["patched"], sc)[m][0] == ref[m][0] for m in w.mids)


@needs_a0
@needs_mirror
def test_the_gate_is_what_makes_weight_zero_a0(fns):
    """Mutation check: without `MIRROR_LAM > 0` a zero weight would still replace the N1 proxy GLACIER / v7c branches for Mirror molecules, so the parity test has teeth."""
    mutated = fns["patched_text"].replace("_ml > 0.0 and ", "")
    assert mutated != fns["patched_text"]
    bad = extract_defs(mutated, "_factorial_entry", ("_finite_coverage", "rerank_row"))["rerank_row"]
    w = World()
    ref = run_all(w, fns["base"], w.scope(0.0))
    out = run_all(w, bad, w.scope(0.0))
    assert sum(out[m][0] != ref[m][0] for m in w.mids) >= 3


@needs_a0
@needs_mirror
def test_weight_two_touches_only_scored_molecules(fns):
    w = World()
    ref = run_all(w, fns["base"], w.scope(0.0))
    new = run_all(w, fns["patched"], w.scope(2.0))
    gl_fuse = load_gl_fuse()
    changed, touched = set(), set()
    for mid in w.mids:
        a = new[mid][1]
        if a["mirror_rows"]:
            touched.add(mid)
        if new[mid][0] != ref[mid][0]:
            changed.add(mid)
    assert touched and changed and changed <= touched                      # something changes, and only Mirror rows change
    for mid in w.mids:
        res, audit = new[mid]
        expected_touched = mid in w.mirror_mids and gl_fuse and _finite(w.mirror[mid], w, mid) >= 2
        assert audit["mirror_rows"] == bool(expected_touched), mid
        if audit["mirror_rows"]:
            assert audit["branch"] == "mirror_b1" and audit["mirror_finite_count"] >= 2
        else:
            assert res == ref[mid][0] and audit["branch"] == ref[mid][1]["branch"]
    assert w.stray not in touched and w.stray not in w.mirror_mids        # Mirror scores for a molecule outside MIRROR_MIDS (a real [M+H]+) are ignored
    # the control reconstruction (ice_fallback False) never sees the Mirror, whatever the weight
    ctrl_ref = run_all(w, fns["base"], w.scope(0.0), ice_fallback=False)
    ctrl_new = run_all(w, fns["patched"], w.scope(2.0), ice_fallback=False)
    assert all(ctrl_new[m][0] == ctrl_ref[m][0] and not ctrl_new[m][1]["mirror_rows"] for m in w.mids)
    # unprocessed rows return the original list unchanged
    res, audit = fns["patched"](w.scope(2.0), w.mids[0], w.original(w.mids[0]), window=40, ice_fallback=True, processed=False)
    assert res == w.original(w.mids[0]) and audit["branch"] == "placeholder" and audit["mirror_rows"] is False


def _finite(scores, w, mid):
    """Window-40 candidates (the overlay's own fused list) finitely covered by a Mirror score dict, recomputed outside the patched code."""
    first = [s for s in w.prefusion[mid] if s and s != "CCO"]
    cands, _sc, _col = toy_metric_fusion()(first, w.eng[mid]["smiles"], toy_identity, alpha=0.6, offset=3.0, limit=40)
    return sum(1 for s in cands if scores.get(s) is not None and math.isfinite(scores[s]))


@needs_a0
@needs_mirror
def test_port_equals_exp024_b1_at_weight_two(fns):
    """The shipped patch is EXP024's B1 arm (EXP024_ARM = 'B1', MIRROR_LAM = 2.0 = the public .471 variant): identical rows on every synthetic molecule, B0 behaviour for the rest."""
    w = World(n=80, seed=11)
    mine = run_all(w, fns["patched"], w.scope(2.0))
    theirs = run_all(w, fns["exp024"], w.scope(2.0, arm="B1"))
    n_mirror = 0
    for mid in w.mids:
        assert mine[mid][0] == theirs[mid][0], mid
        assert mine[mid][1]["branch"] == theirs[mid][1]["branch"] and mine[mid][1]["mirror_rows"] == theirs[mid][1]["mirror_rows"]
        n_mirror += mine[mid][1]["mirror_rows"]
    assert n_mirror > 10
    # EXP024's B0 (arm 'B0') is A0's code path, i.e. the weight-0 notebook
    b0 = run_all(w, fns["exp024"], w.scope(2.0, arm="B0"))
    ref = run_all(w, fns["base"], w.scope(0.0))
    assert all(b0[m][0] == ref[m][0] for m in w.mids)


@needs_a0
@needs_mirror
def test_rerank_arithmetic_z_within_same_formula_groups(fns):
    """One molecule, numbers fixed by hand: fused = z(ranker) + ICE_LAM z(ICEBERG) + MIRROR_LAM z(Mirror) inside each formula group (ddof 1, missing -> 0), members put back into the group's own slots."""
    gl_fuse = load_gl_fuse()
    cands = [f"c{i}" for i in range(8)]
    forms = ["A", "B", "A", "A", "B", "C", "A", "B"]
    ranker = [8.0, 7.0, 6.0, 5.0, 4.0, 3.0, 2.0, 1.0]
    ice = {"c0": 0.20, "c2": 0.90, "c3": 0.40, "c6": 0.10, "c1": 0.5, "c4": 0.6}                      # c7 and c5 uncovered
    mir = {"c0": 0.10, "c2": 0.20, "c3": 0.95, "c6": 0.30, "c1": 0.30, "c4": 0.10, "c7": 0.70, "c5": 0.99}
    lam = 2.0
    order = gl_fuse.rerank_multi(cands, cands, ranker, forms, [ice, mir], [1.0, lam], top_n=8)
    expected = list(range(8))
    for f in set(forms):
        idx = [i for i, x in enumerate(forms) if x == f]
        if len(idx) < 2:
            continue
        zr = zscore([ranker[i] for i in idx])
        zi = zscore([ice.get(cands[i]) for i in idx])
        zm = zscore([mir.get(cands[i]) for i in idx])
        fused = [a + 1.0 * b + lam * c for a, b, c in zip(zr, zi, zm)]
        new = [idx[k] for k in sorted(range(len(idx)), key=lambda k: (-fused[k], k))]
        for slot, src in zip(idx, new):
            expected[slot] = src
    assert order == expected
    assert [forms[i] for i in order] == forms                      # slot preservation: the formula pattern of the list is unchanged
    assert order != list(range(8))                                  # and the Mirror actually moved something here
    # the weight matters: weight 0.5 and weight 2 give different orders on this molecule
    assert gl_fuse.rerank_multi(cands, cands, ranker, forms, [ice, mir], [1.0, 0.5], top_n=8) != order
    # through the shipped overlay: a stubbed fusion that returns exactly these candidates and scores
    w = World(n=3, seed=3)
    mid = w.mids[0]
    sc = w.scope(lam)
    sc["metric_fusion"] = lambda first, second, identity, alpha, offset, limit: (list(cands), list(ranker), 0)
    sc["ICE_SCORES"] = {mid: ice}
    sc["gl_of"] = lambda m: {}
    sc["N1_GL_MIDS"] = set()
    sc["_form2"] = lambda s: forms[cands.index(s)]
    sc["MIRROR_MIDS"], sc["MIRROR_SCORES"] = {mid}, {mid: mir}
    sc["ENG"] = {mid: dict(smiles=["x"], keys=[])}
    sc["PREFUSION_LISTS"] = {mid: ["y"]}
    sc["chem"] = types.SimpleNamespace(score_key=lambda s: s)
    sc["safe_extend"] = lambda head, tail, limit=25: list(dict.fromkeys(list(head) + list(tail)))[:limit]
    res, audit = fns["patched"](sc, mid, cands, window=40, ice_fallback=True, processed=True)
    assert res[:8] == [cands[i] for i in expected] and audit["branch"] == "mirror_b1" and audit["mirror_finite_count"] == 8
    sc["MIRROR_LAM"] = 0.0
    res0, audit0 = fns["patched"](sc, mid, cands, window=40, ice_fallback=True, processed=True)
    assert audit0["branch"] == "ice_fallback" and res0[:8] != res[:8]       # weight 0: A0's own ICEBERG-fallback branch


@needs_a0
@needs_mirror
def test_mirror_replaces_the_n1_proxy_glacier_for_its_molecules(fns):
    """B1 semantics: for a Mirror-scored molecule that A0 would re-rank with ICEBERG + proxy GLACIER, the proxy GLACIER is not used at weight 2."""
    w = World(n=120, seed=5)
    both = [m for m in w.mids if m in w.n1 and m in w.mirror_mids and m in w.ice and w.mirror.get(m)]
    assert both
    ref = run_all(w, fns["base"], w.scope(0.0))
    new = run_all(w, fns["patched"], w.scope(2.0))
    gl_fuse = load_gl_fuse()
    checked = 0
    for mid in both:
        if not new[mid][1]["mirror_rows"]:
            continue
        sc = w.scope(2.0)
        first = [s for s in w.prefusion[mid] if s and s != "CCO"]
        cands, scores, _ = toy_metric_fusion()(first, w.eng[mid]["smiles"], toy_identity, alpha=0.6, offset=3.0, limit=40)
        order = gl_fuse.rerank_multi(cands, [str(s).upper() for s in cands], scores, [w.form[s] for s in cands], [w.ice[mid], w.mirror[mid]], [1.0, 2.0], top_n=len(cands))
        expect = toy_safe_extend_ns()([cands[i] for i in order][:25], [cands[i] for i in order][25:] + w.original(mid))
        assert new[mid][0] == expect, mid                      # = z(ranker) + 1.0 z(ICE) + 2.0 z(Mirror); no GLACIER term
        checked += 1
    assert checked >= 3


# ----------------------------------------------------------------------------------------------- the stage cell ---
def _run_stage_cell(tmp_path, lam, items, scorer, t0_offset=0.0):
    """Exec the shipped Mirror stage cell with stubbed runners; /kaggle/working is redirected to tmp_path as the local rehearsals do."""
    import build_mw2 as B
    text = B.stage_cell(lam).replace("/kaggle/working", str(tmp_path / "work"))
    (tmp_path / "mirror").mkdir(exist_ok=True)
    (tmp_path / "mirror" / "gl_runner.py").write_text("")
    (tmp_path / "mirror" / "MANIFEST.json").write_text("{}")
    os.environ["EXP027_MIRROR_ROOT"] = str(tmp_path / "mirror")
    calls = []

    class FakeGL:
        @staticmethod
        def run_gl(pkg, group, workdir, device, budget_s, site, wheels, extra_args, log):
            calls.append(dict(pkg=pkg, mids=[g["mid"] for g in group], spectra=[[s["adduct"] for s in g["spectra"]] for g in group], extra=list(extra_args), device=device))
            Path(workdir).mkdir(parents=True, exist_ok=True)
            out = scorer(group)
            Path(workdir, "gl_out.json.meta.json").write_text(json.dumps(dict(status="ok", n_mols=len(group), n_mols_scored=len(out), device="cuda")))
            return out

    class FakeICE:
        @staticmethod
        def build_ice_input(te, cands, covered_only=True):
            assert covered_only is False
            return items

    ns = dict(os=os, sys=sys, json=json, time=time, Path=Path, T0=time.time() - t0_offset, te=None, cands={}, ice_fuse=FakeICE, gl_fuse=FakeGL,
              find=lambda pat: str(tmp_path / "pkg" / "ice_runner.py"), torch=types.SimpleNamespace(cuda=types.SimpleNamespace(empty_cache=lambda: None)),
              EXP025_STAGE_RECEIPTS={}, P=1, POOL_POP=2, mols=3, bank=4, KEEP=5)
    exec(compile(text, "stage_cell", "exec"), ns)
    return ns, calls


def _items():
    sp = lambda ad, mode="positive": dict(adduct=ad, mode=mode)
    return [
        dict(mid="has_h", cands=["a", "b"], spectra=[sp("[M+H]+"), sp("[M+Na]+")]),                       # real [M+H]+: never sent
        dict(mid="nh4", cands=["a", "b", "c"], spectra=[sp("[M+NH4]+"), sp("[M+CH2O2-H]-", "negative")]),   # eligible; the untrained formate spectrum is dropped
        dict(mid="neg", cands=["a", "b"], spectra=[sp("[M-H]-", "negative")]),                             # eligible
        dict(mid="untrained", cands=["a", "b"], spectra=[sp("[M-2H2O+H]+")]),                              # no trained spectrum: not sent
        dict(mid="nocands", cands=[], spectra=[sp("[M+K]+")]),                                              # nothing to score: not sent
    ] + [dict(mid=f"na{i}", cands=["a", "b"], spectra=[sp("[M+Na]+")]) for i in range(9)]


def _score_all(group):
    return {g["mid"]: {c: 0.5 for c in g["cands"]} for g in group}


def test_stage_cell_selects_blind_trained_molecules_only(tmp_path):
    ns, calls = _run_stage_cell(tmp_path, 2.0, _items(), _score_all)
    sent = [m for c in calls for m in c["mids"]]
    assert sent == ["nh4", "neg"] + [f"na{i}" for i in range(9)]            # input order; HAS_H, untrained-only and candidate-less molecules are not sent
    assert [len(c["mids"]) for c in calls] == [8, 3]                         # groups of 8
    assert [a for c in calls for g in c["spectra"] for a in g if a not in ns["MIRROR_TRAINED"]] == []
    assert calls[0]["spectra"][0] == ["[M+NH4]+"] and calls[0]["extra"] == ["--adducts", "trained", "--workers", "2"] and calls[0]["device"] == "cuda"
    assert calls[0]["pkg"] == str(tmp_path / "mirror")                       # the verified mount
    assert ns["MIRROR_MIDS"] == set(sent) and "has_h" not in ns["MIRROR_MIDS"]
    assert ns["MIRROR_LAM"] == 2.0 and ns["MIRROR_HEALTH"].startswith("MIRROR OK: 11 of 11")
    assert ns["MIRROR_STATS"]["blind"] == 13 and ns["MIRROR_STATS"]["with_real_h"] == 1 and ns["MIRROR_STATS"]["eligible"] == 11
    assert ns["EXP025_STAGE_RECEIPTS"]["mirror"]["health"] == ns["MIRROR_HEALTH"]
    assert all(n not in ns for n in ("P", "POOL_POP", "mols", "bank")) and ns["KEEP"] == 5       # only the four pool structures are released


def test_stage_cell_weight_zero_still_scores_but_exports_zero_weight(tmp_path):
    ns, calls = _run_stage_cell(tmp_path, 0.0, _items(), _score_all)
    assert ns["MIRROR_LAM"] == 0.0 and ns["MIRROR_HEALTH"].startswith("MIRROR OK") and len(ns["MIRROR_MIDS"]) == 11


def test_stage_cell_fails_closed_when_nothing_is_scored(tmp_path):
    with pytest.raises(RuntimeError, match="scored no molecule"):
        _run_stage_cell(tmp_path, 2.0, _items(), lambda group: {})


def test_stage_cell_partial_scoring_is_per_molecule_fail_open(tmp_path):
    ns, _ = _run_stage_cell(tmp_path, 2.0, _items(), lambda group: {g["mid"]: {c: 0.1 for c in g["cands"]} for g in group if g["mid"] != "neg"})
    assert "neg" not in ns["MIRROR_MIDS"] and len(ns["MIRROR_MIDS"]) == 10 and ns["MIRROR_HEALTH"].startswith("MIRROR OK: 10 of 11")


def test_stage_cell_run_cap_skips_without_raising(tmp_path):
    ns, calls = _run_stage_cell(tmp_path, 2.0, _items(), _score_all, t0_offset=27000.0)      # the run is already past the 7.5 h cap
    assert calls == [] and ns["MIRROR_HEALTH"].startswith("MIRROR SKIPPED") and ns["MIRROR_MIDS"] == set()


def test_stage_cell_requires_the_verified_mount(tmp_path, monkeypatch):
    import build_mw2 as B
    text = B.stage_cell(2.0)
    monkeypatch.delenv("EXP027_MIRROR_ROOT", raising=False)
    with pytest.raises(KeyError):
        exec(compile(text, "stage_cell", "exec"), dict(os=os, Path=Path))
    monkeypatch.setenv("EXP027_MIRROR_ROOT", str(tmp_path))
    with pytest.raises(RuntimeError, match="not usable"):
        exec(compile(text, "stage_cell", "exec"), dict(os=os, Path=Path))


# ------------------------------------------------------------------------------------------------------ the build ---
@needs_a0
@needs_mirror
@pytest.mark.parametrize("arm,lam", [("MW2", 2.0), ("MW20", 0.0)])
def test_build_changes_only_what_it_documents(tmp_path, arm, lam):
    import build_mw2 as B
    import diff_vs_a0 as D
    rec = B.build(arm, tmp_path / arm)
    nb = json.loads(Path(rec["notebook"]).read_text())
    a0 = json.loads(A0_NB.read_text())
    outer_a, outer_b = [D.text(c) for c in a0["cells"]], [D.text(c) for c in nb["cells"]]
    rows = D.align(outer_a, outer_b)
    kinds = [r[0] for r in rows]
    assert kinds.count("same") == 22 and kinds.count("changed") == 4 and kinds.count("new") == 2 and "removed" not in kinds
    changed = {outer_a[i][:150] for k, i, j in rows if k == "changed"}
    assert any("EXP025 deployment integrity layer" in c for c in changed) and any("Pinned sources" in c for c in changed) and any("visible-fixture quota-saving guard" in c for c in changed)
    fa, fb = frozen_cell_texts(), [D.text(c) for c in D.frozen_cells(nb)]
    frows = D.align(fa, fb)
    fk = [r[0] for r in frows]
    assert fk.count("same") == 59 and fk.count("changed") == 1 and fk.count("new") == 1 and "removed" not in fk
    stage = next(t for t in fb if "EXP027 Part F (MIRROR-W2 on A0)" in t and "mirror_stage" not in t and "MIRROR_LAM =" in t)
    assert f"MIRROR_LAM = {lam!r}" in stage
    overlay = next(t for t in fb if "def _factorial_entry" in t)
    assert overlay == L.patch_overlay(cell_with("def _factorial_entry"))
    # the stage runs immediately before the overlay, after the v7c cell
    i_stage, i_overlay = fb.index(stage), fb.index(overlay)
    assert i_overlay == i_stage + 1 and "v7c: MetFrag-lite" in fb[i_stage - 1]
    # sha constant follows the blob
    import hashlib, re, base64
    blob_cell = next(t for t in outer_b if "FROZEN_B64 = '" in t)
    sha = re.search(r"^FROZEN_SHA256 = '([0-9a-f]{64})'$", blob_cell, re.M).group(1)
    raw = base64.b64decode(re.search(r"^FROZEN_B64 = '([A-Za-z0-9+/=]+)'$", blob_cell, re.M).group(1))
    assert hashlib.sha256(raw).hexdigest() == sha == rec["blob"]["frozen_sha256_mw2"]
    guard = next(t for t in outer_b if "visible-fixture quota-saving guard" in t)
    assert f'EXP017_ARM = "{arm}"' in guard and f"exp027-fixture-{arm.lower()}" in guard and "Mirror smoke" in guard
    verify = next(t for t in outer_b if "EXP027 MW2: verify the private Mirror v2 dataset" in t)
    assert f"EXP027_MIRROR_LAM = {lam!r}" in verify
    kernel = json.loads((tmp_path / arm / "kaggle/kernel-metadata.json").read_text())
    assert f"menoobedrosian/exp020-mirror-v2" in kernel["dataset_sources"] and f"menoobedrosian/exp027-fixture-{arm.lower()}" in kernel["dataset_sources"]
    assert not any("exp025-fixture" in d for d in kernel["dataset_sources"])
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            ast.parse(D.text(c))
