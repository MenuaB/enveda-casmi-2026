"""Replay tests for the built F1/F3 notebook cells on synthetic inputs (no GPU, no Kaggle).

The visible fixture is entirely library-protected, so a local rehearsal never exercises the weak-library
path (PubChem merge + V18 promotion) or the post-fusion re-rank with live forward scores. These tests exec
the real built cells with a small synthetic namespace.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import sys
import tempfile
import time
import types
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
BUILD = Path(os.environ.get(
    "EXP017_TEST_NOTEBOOK",
    "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/deployment/bootstrap/f1/exp017_f1.ipynb",
))
ICE_PKG = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/casmi26-iceberg")
GL_PKG = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/casmi26-glacier")
V18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/sources/v18/enveda-casmi-2026-v18-sovereign-zenith.ipynb")


def cells() -> list[str]:
    notebook = json.loads(BUILD.read_text())
    return ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]


def unwrap(source: str) -> str:
    """Undo the fast-path wrapper (`if not EXP017_FAST_COMMIT:` + 4-space indent)."""
    head = "if not EXP017_FAST_COMMIT:\n"
    if not source.startswith(head):
        return source
    return "".join(line[4:] if line.startswith("    ") else line for line in source[len(head):].splitlines(keepends=True))


def find_cell(marker: str) -> str:
    hits = [unwrap(c) for c in cells() if marker in c]
    assert len(hits) == 1, (marker, len(hits))
    return hits[0]


def chem_stub():
    from rdkit import Chem
    from rdkit.Chem.MolStandardize import rdMolStandardize
    taut = rdMolStandardize.TautomerEnumerator()

    def score_key(value):
        mol = Chem.MolFromSmiles(value)
        return Chem.MolToInchiKey(taut.Canonicalize(mol))[:14] if mol is not None else None

    return types.SimpleNamespace(score_key=score_key)


def run_cell(source: str, namespace: dict, cwd: Path) -> dict:
    old = os.getcwd()
    os.chdir(cwd)
    try:
        exec(compile(source, "<cell>", "exec"), namespace)
    finally:
        os.chdir(old)
    return namespace


# ---- V18 provenance ---------------------------------------------------------------------------------
def test_every_ported_block_is_verbatim_v18_source():
    v18 = "\n".join("".join(c["source"]) for c in json.loads(V18.read_text())["cells"])
    assert hashlib.sha256(V18.read_bytes()).hexdigest() == "125f1850e10272cadbb58f6954fae00bf478a9a47529be4456731ad8328f21d4"
    cell17 = find_cell("CLAW PROMOTION RULE (b417)")
    start = cell17.index("# ---- CLAW PROMOTION RULE (b417)")
    block = cell17[start: cell17.index("promoted=0)\n", start) + len("promoted=0)\n")]
    assert block in v18
    condition = "if (S is not None and float(S) > S_TAU and pop_top >= POP_TAU) or (rel > 250.0):"
    assert condition in cell17 and condition in v18
    assert "BASE_ICE = False         # b421: base-list ICEBERG fusion OFF" in find_cell("BASE_ICE = False         # b421")
    assert "BASE_ICE = False         # b421" in v18
    assert "(ice if CELL19_ICE else {})" in find_cell("ALPHA, KRR = 0.6, 3.0")


def test_e_arm_is_gone_and_scientific_constants_unchanged():
    text = "\n".join(cells())
    for token in ("EXHAUSTIVE_RUNNER", "EXP013_RETRIEVAL", "PC_E_RAW", "E_OUTPUT", "_rerank_arm", "EXP013_WEAK_IDS"):
        assert token not in text, token
    sci = find_cell("# CASMI26 v4n = v4i + ICE_LAM")
    assert "LIB_TAU, REL_TH = 0.9, 600.0" in sci
    assert "TOPN, ICE_LAM, ICE_BUDGET, ICE_PC = 60, 1.0, 5400, True" in sci
    assert "SLOTS_AGG, SLOTS_GENTLE = [2, 4, 6, 8, 10], [4, 8, 12, 16, 20]" in sci
    fusion = find_cell("ALPHA, KRR = 0.6, 3.0")
    assert "ALPHA, KRR = 0.6, 3.0" in fusion and "GL_BUDGET" not in fusion


# ---- cell 17: gated merge + V18 promotion ---------------------------------------------------------------
def _merge_namespace(tmp: Path, mids, base, pc):
    sample = pd.DataFrame({"molecule_id": mids, "smiles": ["CCO"] * len(mids)})
    sample.to_csv(tmp / "sample_submission.csv", index=False)
    return {
        "pd": pd, "np": np, "json": json, "time": time, "os": os, "T0": time.time(), "n_err": 0,
        "te": pd.DataFrame({"molecule_id": mids}), "BASE": base, "PC": pc,
        "LIB_TAU": 0.9, "REL_TH": 600.0, "SLOTS_AGG": [2, 4, 6, 8, 10], "SLOTS_GENTLE": [4, 8, 12, 16, 20],
        "COMP": str(tmp), "MAN": {"families": []}, "dev": "cpu", "torch": types.SimpleNamespace(cuda=None),
        "EXP012_EXPECTED_IDS": list(mids), "EXP012_STAGE_RECEIPTS": {}, "EXP017_FAST_COMMIT": False,
    }


def test_promotion_rule_and_gate_on_synthetic_molecules():
    source = find_cell("gated PubChem merge (v3.6, unchanged)")
    base_list = lambda mid: ([f"{mid}_{i}" for i in range(6)], [f"k{mid}_{i}" for i in range(6)], 0.5)
    pc_item = lambda tag, S, pop, fz_top, best_pool: {
        "pc": [f"P{tag}0", f"P{tag}1"], "pc_keys": [f"kP{tag}0", f"kP{tag}1"], "pc_fz": [fz_top, fz_top - 1.0],
        "fz_top": fz_top, "best_pool_fz": best_pool, "S": S, "top_pop": pop,
    }
    mids = ["m_S_pop", "m_rel", "m_only_S", "m_only_pop", "m_none", "m_protected", "m_nan_pool", "m_nopc"]
    base = {m: base_list(m) for m in mids}
    base["m_protected"] = (base["m_protected"][0], base["m_protected"][1], 0.95)
    pc = {
        "m_S_pop": pc_item("a", S=7.0, pop=6.0, fz_top=-1000.0, best_pool=-1000.0),     # S>6 and pop>=5 -> promote
        "m_rel": pc_item("b", S=1.0, pop=0.0, fz_top=-500.0, best_pool=-1000.0),        # rel=500 > 250 -> promote (gentle slots)
        "m_only_S": pc_item("c", S=9.0, pop=4.9, fz_top=-1000.0, best_pool=-1000.0),    # pop below 5 -> no promotion
        "m_only_pop": pc_item("d", S=5.9, pop=9.0, fz_top=-1000.0, best_pool=-1000.0),  # S not above 6 -> no promotion
        "m_none": pc_item("e", S=1.0, pop=1.0, fz_top=-1000.0, best_pool=-900.0),
        "m_protected": pc_item("f", S=9.0, pop=9.0, fz_top=0.0, best_pool=-1000.0),     # lib_max >= 0.9 -> untouched
        "m_nan_pool": pc_item("g", S=0.0, pop=0.0, fz_top=-1000.0, best_pool=float("nan")),  # rel = 1e9 -> promote
        "m_nopc": {"pc": [], "pc_keys": [], "pc_fz": [], "fz_top": None, "best_pool_fz": 0.0},
    }
    with tempfile.TemporaryDirectory() as tmp:
        ns = run_cell(source, _merge_namespace(Path(tmp), mids, base, pc), Path(tmp))
        final = dict(pd.read_csv(Path(tmp) / "submission.csv").values.tolist())
        stats = ns["stats"]
    first = {m: final[m].split(";")[0] for m in mids}
    assert first["m_S_pop"] == "Pa0" and first["m_rel"] == "Pb0" and first["m_nan_pool"] == "Pg0"
    assert first["m_only_S"] == "m_only_S_0" and first["m_only_pop"] == "m_only_pop_0" and first["m_none"] == "m_none_0"
    assert first["m_protected"] == "m_protected_0" and first["m_nopc"] == "m_nopc_0"
    assert "Pf0" not in final["m_protected"]
    assert stats["promoted"] == 3 and stats["untouched"] == 1 and stats["no_pc"] == 1
    assert stats["gentle"] + stats["aggressive"] == 6
    # a promoted list keeps every other entry's usual slot order, with the PubChem top first and no duplicates
    assert len(final["m_S_pop"].split(";")) == len(set(final["m_S_pop"].split(";")))


# ---- cell 19: post-fusion re-rank, ICEBERG off, GLACIER alone ---------------------------------------------
def _fusion_namespace(tmp: Path, ice, gl, eng):
    sys.path[:0] = [str(ICE_PKG), str(GL_PKG)]
    import fuse as ice_fuse
    import gl_fuse
    return {
        "pd": pd, "np": np, "json": json, "time": time, "os": os, "T0": time.time(), "chem": chem_stub(),
        "ICE_LAM": 1.0, "GL_LAM": 1.0, "ENG": eng, "ICE_SCORES": ice, "ice_fuse": ice_fuse, "gl_fuse": gl_fuse,
        "gl_of": lambda m: gl.get(str(m), {}), "EXP017_FAST_COMMIT": False,
    }


def test_post_fusion_rerank_ignores_iceberg_and_uses_glacier():
    from rdkit import Chem  # noqa: F401
    source = find_cell("ALPHA, KRR = 0.6, 3.0")
    # three same-formula isomers (C8H10O): ranker order a > b > c
    a, b, c = "CCc1ccccc1O", "Cc1ccc(C)cc1O", "Cc1cccc(C)c1O"
    mid = "m1"
    ice_flip = {a: 0.1, b: 0.5, c: 0.9}          # would reverse the order if ICEBERG were used
    gl_same = {a: 0.9, b: 0.5, c: 0.1}           # agrees with ranker
    gl_flip = {a: 0.1, b: 0.5, c: 0.9}           # reverses it
    eng = {mid: {"smiles": [a, b, c], "keys": ["ka", "kb", "kc"]}}

    def run(ice, gl):
        with tempfile.TemporaryDirectory() as tmp:
            pd.DataFrame({"molecule_id": [mid], "smiles": [";".join([a, b, c])]}).to_csv(Path(tmp) / "submission.csv", index=False)
            ns = run_cell(source, _fusion_namespace(Path(tmp), {mid: ice}, {mid: gl}, eng), Path(tmp))
            return pd.read_csv(Path(tmp) / "submission.csv").smiles[0].split(";"), ns

    out_iceberg_only, ns = run(ice_flip, gl_same)
    assert ns["CELL19_ICE"] is False
    assert out_iceberg_only[0] == a, "ICEBERG must not influence the post-fusion order when CELL19_ICE is False"
    out_glacier_flip, _ = run(ice_flip, gl_flip)
    assert out_glacier_flip[0] == c, "GLACIER must re-rank within same-formula groups after fusion"


# ---- receipt cell ------------------------------------------------------------------------------------------
def test_receipt_cell_runs_on_a_complete_namespace():
    source = find_cell("EXP017 F1: validate the final output")
    ref = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013/runs/full_control/submission.csv")
    sample = pd.read_csv(ref)[["molecule_id"]]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        pd.read_csv(ref).to_csv(tmp / "submission.csv", index=False)
        sample.assign(smiles="CCO").to_csv(tmp / "sample_submission.csv", index=False)
        (tmp / "test.parquet").write_bytes(b"x")
        ns = {
            "pd": pd, "np": np, "json": json, "os": os, "time": time, "hashlib": hashlib, "T0": time.time(),
            "COMP": str(tmp), "chem": chem_stub(), "sha256": lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest(),
            "EXP012_EXPECTED_IDS": list(sample.molecule_id), "_te": pd.DataFrame({"a": [1, 2]}),
            "EXP012_INPUT_ORDER_CHANGED": False, "EXP017_DECISION": {"fast": False},
            "BASE_ICE": False, "CELL19_ICE": False, "ICE_PC": True, "ICE_LAM": 1.0, "GL_LAM": 1.0, "GL_BUDGET": 4000,
            "ICE_BUDGET": 5400, "S_TAU": 6.0, "POP_TAU": 5.0, "LIB_TAU": 0.9, "REL_TH": 600.0, "ALPHA": 0.6, "KRR": 3.0,
            "EXP012_STAGE_RECEIPTS": {"iceberg": {"status": "ok", "input_molecules": 400, "attempted_candidates": 10,
                                                  "non_null_scores": 9, "unsupported_smiles": 0},
                                      "glacier_hplus": {"status": "ok"}, "gated_merge": {"stats": {"promoted": 0}}},
            "GL_SCORES": {"m": {"c": 0.5}}, "ICE_SCORES": {"m": {"c": 0.5}}, "ice_stats": {}, "gl_stats": {},
            "changed": 3, "n_ice": 4, "rdkit": types.SimpleNamespace(__version__="2026.03.3"),
            "torch": types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: False)),
            "EXP013_FORWARD_SITE_REPAIR": {"status": "not_required"},
            "EXP012_ASSET_FILES": [{"bytes": 1}], "EXP017_FAST_COMMIT": False,
        }
        run_cell(source, ns, tmp)
        receipt = json.loads((tmp / "exp017_receipt.json").read_text())
    assert receipt["arm"] == "F1" and receipt["config"]["BASE_ICE"] is False and receipt["fusion"] == {
        "top1_changed": 3, "reordered_top25": 4}
    assert receipt["v18_source_sha256"].startswith("125f1850")


# ---- find() routing (a regression for the first F3 rehearsal failure) ---------------------------------------
def _find_routes_from_cell2() -> dict:
    cell2 = next(c for c in cells() if "_FIND_ROUTE = {" in c)
    tree = ast.parse(cell2)
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "_FIND_ROUTE":
            return ast.literal_eval(node.value)
    raise AssertionError("_FIND_ROUTE not found")


def test_every_find_pattern_has_a_declared_route():
    import re
    routes = _find_routes_from_cell2()
    for notebook in [BUILD] + [p for p in (BUILD.parent.parent / "f3" / "exp017_f3.ipynb",) if p.exists()]:
        sources = ["".join(c["source"]) for c in json.loads(notebook.read_text())["cells"] if c["cell_type"] == "code"]
        for source in sources:
            for pattern in re.findall(r"\bfind\('([^']+)'\)", source):
                assert any(token in pattern for token in routes), (notebook.name, pattern)
