"""EXP031: the documentation re-rank of the final lists (doc_port.py). The cell is a CPU step, so it is run here as it runs in the notebook, on the first
molecules of a tier build's 48-molecule replay lists (the full 48 take 100 s: one tautomer-canonical key per structure)."""
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.dont_write_bytecode = True          # nothing is written into the replay root the cell reads
DC = pytest.importorskip("doc_port")
D31 = DC.D31
RUN = D31 / "runs/replay48_n2vem2"                             # a tier build's replay: final lists and the pipeline's spectra table
INPUT = D31 / "inputs/vtown_n2vem2_mini"                       # a replay root: holds the chain's chem.py and the catalogue tables
if not (DC.SRC.is_file() and (RUN / "submission.csv").is_file() and (RUN / "effective_query_spectra.parquet").is_file() and DC.local_pins_ok(INPUT)):
    pytest.skip("the pinned notebook, the replay lists or the chain's tables are not on this machine", allow_module_level=True)
N = 8


def run(tmp_path, opts=None, age_s=600.0, input_root=INPUT):
    root = tmp_path / "work"
    root.mkdir(parents=True)
    pd.read_csv(RUN / "submission.csv", dtype=str, keep_default_na=False).head(N).to_csv(root / "submission.csv", index=False)
    shutil.copy(RUN / "effective_query_spectra.parquet", root / "effective_query_spectra.parquet")
    before = dict(pd.read_csv(root / "submission.csv", dtype=str, keep_default_na=False).values)
    raw = (root / "submission.csv").read_bytes()
    ns = {"ROOT": root, "INPUT": Path(input_root), "NB_T0": time.time() - age_s, "pd": pd, "json": json, "time": time, "os": os, "Path": Path}
    exec(compile(DC.body_text(opts), "doc_cell", "exec"), ns)
    after = dict(pd.read_csv(root / "submission.csv", dtype=str, keep_default_na=False).values)
    return ns["EXP031_DOC"], before, after, root, raw


@pytest.fixture(scope="module")
def applied(tmp_path_factory):
    return {m: run(tmp_path_factory.mktemp(m), {"mode": m}) for m in DC.MODES}


def test_cell_is_the_pinned_public_rule_under_the_switch():
    import variants as V
    t = DC.cell_text(V.A.wrap_cell)
    assert t.startswith(f"if not {V.FLAG}:\n") and "exp025_cell" not in t.split("\n", 2)[1] and t.count(DC.MARK) == 1
    assert DC.cfg_of()["mode"] == "corroborated_challenger" and DC.cfg_of()["scale"] == 1.35 and DC.cfg_of({"mode": "formula_consensus"})["mode"] == "formula_consensus"
    assert DC.functions_text() in DC.body_text() and DC.CALL not in DC.body_text() and "/kaggle/" not in DC.body_text()
    for bad in ({"scale": 2.0}, {"mode": "documentation"}, {"pos": "last"}):          # only the mode can be set, and only to the two public calls
        with pytest.raises(AssertionError):
            DC.cfg_of(bad)
    # the second public notebook's cell is the pinned cell with the other mode in its call
    assert hashlib.sha256(DC.source_cell().replace("apply_overlay('corroborated_challenger'", "apply_overlay('formula_consensus'").encode()).hexdigest() == DC.ALT_CELL_SHA


def test_applied_lists_are_permutations_of_the_first_25_ranks(applied):
    for mode, (rec, before, after, root, raw) in applied.items():
        assert rec["status"] == "applied" and rec["cfg"]["mode"] == mode and rec["molecules"] == N == len(after) and list(before) == list(after)
        changed = 0
        for m in before:
            b, a = before[m].split(";"), after[m].split(";")
            assert sorted(b) == sorted(a) and b[25:] == a[25:]
            changed += a != b
        assert changed == rec["lists"]["changed"] > 0 and 0 < rec["matched_structures"] <= rec["unique_structures"] <= rec["structures"]
        assert (root / "submission_before_doc.csv").read_bytes() == raw and json.loads((root / "exp031_doc_receipt.json").read_text())["status"] == "applied"
        assert sorted(pd.read_parquet(root / "doc_work/test.parquet").columns) == ["adduct", "molecule_id", "precursor_mz"]


def test_the_stricter_guard_moves_rank_1_no_more_often(applied):
    strict, loose = applied["corroborated_challenger"][0], applied["formula_consensus"][0]
    assert strict["lists"]["rank1"] <= loose["lists"]["rank1"]


def test_session_clock_without_time_keeps_the_list(tmp_path):
    rec, before, after, root, raw = run(tmp_path, age_s=DC.CFG_BASE["session_limit_s"] - 30.0)
    assert rec["status"].startswith("not applied") and "session clock" in rec["status"] and before == after and (root / "submission.csv").read_bytes() == raw


def test_a_changed_chem_file_keeps_the_list(tmp_path):
    bad = tmp_path / "input"
    rel = next(iter(DC.PINS))
    (bad / "x" / rel).parent.mkdir(parents=True)
    shutil.copy(next(INPUT.rglob(rel)), bad / "x" / rel)
    with open(bad / "x" / rel, "a") as f:
        f.write("\n# changed\n")
    rec, before, after, root, raw = run(tmp_path, input_root=bad)
    assert rec["status"].startswith("not applied") and "hash differs" in rec["status"] and before == after and (root / "submission.csv").read_bytes() == raw


def test_a_missing_catalogue_table_keeps_the_list(tmp_path):
    part = tmp_path / "input"
    rel = next(iter(DC.PINS))
    (part / "x" / rel).parent.mkdir(parents=True)
    shutil.copy(next(INPUT.rglob(rel)), part / "x" / rel)          # the pinned chem.py is there, the tables are not
    rec, before, after, root, raw = run(tmp_path, input_root=part)
    assert rec["status"].startswith("not applied") and before == after and (root / "submission.csv").read_bytes() == raw


def test_the_forward_step_before_this_one_has_the_lowered_clock():
    import fwd_port as FW
    import variants as V
    assert FW.cfg_of({"session_s": DC.FWD_SESSION_S_BEFORE_DOC})["session_s"] == 28800.0 < FW.CFG_BASE["session_s"]
    with pytest.raises(AssertionError):
        FW.cfg_of({"session_s": FW.CFG_BASE["session_s"] + 1.0})          # the clock can only be lowered
    for name, v in V.VARIANTS.items():
        if v.get("doc"):
            assert v["doc"]["pos"] in ("before_fwd", "last") and v["doc"]["mode"] in DC.MODES and (v.get("fwd") is not None or v["doc"]["pos"] == "last")
            if v.get("fwd") is not None:          # a forward step BEFORE the documentation step has the lowered clock; one after it keeps its own
                assert (v["doc"]["pos"] == "last") == (v["fwd"].get("session_s") == DC.FWD_SESSION_S_BEFORE_DOC), name
