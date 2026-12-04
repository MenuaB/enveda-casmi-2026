"""EXP031: the forward-model re-rank of the final lists (fwd_port.py). The cell is run here on the 48-molecule replay lists with the two runner calls replaced by a
stand-in (no model is loaded): what is checked is the cell's own logic, the part no Kaggle smoke covers."""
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
FW = pytest.importorskip("fwd_port")
try:
    import torch  # noqa: F401
except ModuleNotFoundError:      # the test environment has no torch; the cell only asks it whether a GPU is there
    import types
    _torch = types.ModuleType("torch")
    _torch.cuda = types.SimpleNamespace(is_available=lambda: False, empty_cache=lambda: None)
    sys.modules["torch"] = _torch
D31 = FW.D31
A0RUN = D31.parent / "CASMI_Experiment_025/runs/a0_mini"
LISTS = D31 / "runs/replay48_n2vem2/submission.csv"            # the final lists of a tier build's replay (48 molecules)
INPUT = D31 / "inputs/vtown_n2vem2_mini"                       # a replay root: holds the pinned runner packages
if not (FW.SRC.is_file() and LISTS.is_file() and (A0RUN / "ice_work/ice_out.json").is_file() and FW.local_pins_ok(INPUT)):
    pytest.skip("the pinned notebook, the replay lists or the rehearsal's score files are not on this machine", allow_module_level=True)


def fake(items, budget):
    """Stands for a runner call: one score per asked candidate, fixed by the candidate's text."""
    return {it["mid"]: {c: int(hashlib.sha256(c.encode()).hexdigest()[:6], 16) / 16 ** 6 for c in it["cands"]} for it in items}


def run(tmp_path, opts=None, hook=fake, cached=True, age_s=600.0, allow_cpu=False, input_root=INPUT, monkeypatch=None):
    root = tmp_path / "work"
    root.mkdir()
    shutil.copy(LISTS, root / "submission.csv")
    shutil.copy(A0RUN / "effective_query_spectra.parquet", root / "effective_query_spectra.parquet")
    if cached:
        for rel in ("ice_work/ice_out.json", "gl_work/gl_out.json"):
            (root / rel).parent.mkdir()
            shutil.copy(A0RUN / rel, root / rel)
    if monkeypatch is not None:
        (monkeypatch.setenv if allow_cpu else monkeypatch.delenv)(*(("EXP025_ALLOW_CPU", "1") if allow_cpu else ("EXP025_ALLOW_CPU", False)))
    ns = {"ROOT": root, "INPUT": Path(input_root), "NB_T0": time.time() - age_s, "IS_RERUN": True, "pd": pd, "json": json, "time": time, "os": os}
    if hook is not None:
        ns["EXP031_FWD_TEST_RUNNERS"] = hook if isinstance(hook, dict) else {"ice": hook, "gl": hook}
    exec(compile(FW.body_text(opts), "fwd_cell", "exec"), ns)
    before = dict(pd.read_csv(LISTS, dtype=str, keep_default_na=False).values)
    after = dict(pd.read_csv(root / "submission.csv", dtype=str, keep_default_na=False).values)
    return ns["EXP031_FWD"], before, after, root


def test_cell_follows_the_pinned_public_rule_and_sits_under_the_switch():
    import variants as V
    t = FW.cell_text(V.A.wrap_cell)
    assert t.startswith(f"if not {V.FLAG}:\n") and "exp025_cell" not in t.split("\n", 2)[1] and t.count(FW.MARK) == 1
    assert FW.cfg_of()["lams"] == [0.5, 0.5] and FW.cfg_of()["top_n"] == 25 and FW.cfg_of()["lock_r1"] is False and FW.cfg_of()["budget_s"] == 2400.0
    assert "'--any-rdkit'" in t and "effective_query_spectra.parquet" in t and FW.CELL_SHA in t
    with pytest.raises(AssertionError):
        FW.cfg_of({"budget_s": 9000.0})          # the budget is the module's (2,400 s per model inside the session clock)          # only the listed options can be set by a variant


def test_applied_lists_are_slot_preserving_permutations(tmp_path):
    rec, before, after, root = run(tmp_path)
    assert rec["status"] == "applied" and rec["molecules"] == 48 == len(after) and list(before) == list(after)
    assert rec["ice"]["reused"] > 0 and rec["gl"]["reused"] > 0 and rec["ice"]["to_predict"] > 0 and rec["ice"]["predicted"] == rec["ice"]["to_predict"]
    assert rec["gl"]["molecules"] <= rec["ice"]["molecules"] < 48          # GLACIER: [M+H]+ only; ICEBERG: positive [M+H]+ / [M+Na]+ only
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    changed = 0
    for m in before:
        b, a = before[m].split(";"), after[m].split(";")
        assert sorted(b) == sorted(a) and b[25:] == a[25:]
        if a != b:
            changed += 1
            assert [CalcMolFormula(Chem.MolFromSmiles(x)) for x in b[:25]] == [CalcMolFormula(Chem.MolFromSmiles(x)) for x in a[:25]]      # every slot keeps its formula
    assert changed == rec["lists"]["changed"] > 0 and rec["lists"]["reranked"] >= changed
    assert (root / "submission_before_fwd.csv").read_bytes() == LISTS.read_bytes() and json.loads((root / "exp031_fwd_receipt.json").read_text())["status"] == "applied"
    uncovered = [m for m in before if before[m] != after[m] and m not in json.loads((root / "ice_work/ice_out.json").read_text())]
    assert not uncovered


def test_locked_rank_1_never_moves(tmp_path):
    rec, before, after, _ = run(tmp_path, {"lock_r1": True})
    assert rec["status"] == "applied" and rec["lists"]["rank1"] == 0 and rec["lists"]["changed"] > 0
    assert all(before[m].split(";")[0] == after[m].split(";")[0] for m in before)


def test_no_gpu_outside_the_replay_keeps_the_list(tmp_path, monkeypatch):
    rec, before, after, root = run(tmp_path, hook=None, monkeypatch=monkeypatch)
    assert rec["status"].startswith("not applied") and "no GPU" in rec["status"] and before == after and not (root / "submission_before_fwd.csv").exists()


def test_replay_without_gpu_uses_the_main_stage_scores_only(tmp_path, monkeypatch):
    rec, before, after, _ = run(tmp_path, hook=None, allow_cpu=True, monkeypatch=monkeypatch)
    assert rec["status"] == "applied" and rec["ice"]["runner"] == "skipped: no GPU (replay)" and rec["ice"]["predicted"] == 0 and rec["ice"]["reused"] > 0
    assert rec["lists"]["changed"] > 0 and all(sorted(before[m].split(";")) == sorted(after[m].split(";")) for m in before)


def test_session_clock_without_time_for_a_runner_keeps_the_list(tmp_path):
    rec, before, after, _ = run(tmp_path, age_s=FW.CFG_BASE["session_s"] - 200.0)
    assert rec["status"].startswith("not applied") and "session clock" in rec["status"] and before == after


def test_a_molecule_the_runner_did_not_reach_stays_out_of_that_model(tmp_path):
    def half(items, budget):       # the runner stops inside its budget after the first half of the molecules
        return fake(items[:len(items) // 2], budget)
    rec, before, after, root = run(tmp_path, hook=half)
    assert rec["status"] == "applied" and rec["ice"]["molecules_not_reached"] > 0 and rec["gl"]["molecules_not_reached"] > 0
    (tmp_path / "full_run").mkdir()
    full, _, _, _ = run(tmp_path / "full_run", hook=fake)
    assert full["ice"]["molecules_not_reached"] == 0 and rec["lists"]["reranked"] < full["lists"]["reranked"]


def test_a_runner_that_returns_nothing_keeps_the_list(tmp_path):
    rec, before, after, _ = run(tmp_path, hook=lambda items, b: {})
    assert rec["status"].startswith("not applied") and "no score" in rec["status"] and before == after


def test_without_reuse_every_candidate_is_predicted(tmp_path):
    rec, _, _, _ = run(tmp_path, {"reuse": False})
    assert rec["status"] == "applied" and rec["ice"]["reused"] == 0 and rec["ice"]["predicted"] == rec["ice"]["candidates"] > 0


def test_a_changed_runner_file_keeps_the_list(tmp_path):
    bad = tmp_path / "input"
    for rel in FW.PINS:
        (bad / "x" / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(INPUT / "casmi26-attributed-v4g-reproduction-assets" / rel, bad / "x" / rel)
    with open(bad / "x" / "casmi26-glacier/gl_fuse.py", "a") as f:
        f.write("\n# changed\n")
    rec, before, after, _ = run(tmp_path, input_root=bad)
    assert rec["status"].startswith("not applied") and "hash differs" in rec["status"] and before == after


def test_the_cell_without_options_is_the_packaged_one():
    assert hashlib.sha256(FW.body_text().encode()).hexdigest() == FW.BODY_SHA_DEFAULT          # builds packaged since 12-01 stay valid at the gate
    assert "mirror" not in FW.body_text().lower() and "mirror_lam" not in FW.cfg_of() and "mirror_lam" not in FW.cfg_of({"session_s": 28800.0})


def test_the_mirror_scores_the_molecules_the_two_models_cannot(tmp_path):
    (tmp_path / "plain").mkdir(); (tmp_path / "mir").mkdir(); (tmp_path / "bad").mkdir()
    plain, before, after0, _ = run(tmp_path / "plain")
    seen = []

    def mir(items, budget):
        seen.extend(items)
        return fake(items, budget)
    rec, _, after, _ = run(tmp_path / "mir", {"mirror_lam": 1.0}, hook={"ice": fake, "gl": fake, "mir": mir})
    assert rec["status"] == "applied" and rec["cfg"]["mirror_lam"] == 1.0 and rec["mirror"]["status"] == "ok" and rec["mirror"]["molecules"] == len(seen) > 0
    assert rec["mirror"]["reused"] == 0 and rec["mirror"]["predicted"] == rec["mirror"]["candidates"] > 0
    assert all(not any(s.get("adduct") == "[M+H]+" and s.get("mode") == "positive" for s in it["spectra"]) for it in seen)        # only molecules without a real [M+H]+
    assert all(s.get("adduct") in FW.MIRROR_CFG["mirror_adducts"] for it in seen for s in it["spectra"])
    assert rec["lists"]["reranked"] > plain["lists"]["reranked"]                                # molecules the two public models leave as they are
    mids = {it["mid"] for it in seen}
    assert all(after[m] == after0[m] for m in before if m not in mids)                         # every other molecule: the two-model result, unchanged
    assert all(sorted(before[m].split(";")) == sorted(after[m].split(";")) for m in before)

    def broken(items, budget):
        raise OSError("no runner")
    rec2, _, after2, _ = run(tmp_path / "bad", {"mirror_lam": 1.0}, hook={"ice": fake, "gl": fake, "mir": broken})
    assert rec2["status"] == "applied" and rec2["mirror"]["status"].startswith("failed") and after2 == after0                 # a Mirror failure: the two-model re-rank stands


PB = D31 / "runs/replay48_n2wqpb"            # a replay of the library probe build: the library's own lists on its stratum, 'C' elsewhere, and the step's record


def run_deep(tmp_path, opts, hook, drop=None):
    root = tmp_path / "work"
    root.mkdir()
    for f in ("submission.csv", "vt_lists.json", "effective_query_spectra.parquet"):
        if f != drop:
            shutil.copy(PB / f, root / f)
    ns = {"ROOT": root, "INPUT": INPUT, "NB_T0": time.time() - 600.0, "IS_RERUN": True, "pd": pd, "json": json, "time": time, "os": os, "EXP031_FWD_TEST_RUNNERS": hook}
    exec(compile(FW.body_text(opts), "fwd_deep_cell", "exec"), ns)
    return ns["EXP031_FWD"], dict(pd.read_csv(PB / "submission.csv", dtype=str, keep_default_na=False).values), dict(pd.read_csv(root / "submission.csv", dtype=str, keep_default_na=False).values)


@pytest.mark.skipif(not (PB / "vt_lists.json").is_file(), reason="the probe build's replay is not on this machine")
def test_the_deep_form_resorts_the_library_structures_and_cuts_to_25(tmp_path):
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    opts = {"deep": 40, "lams": [2.0, 2.0], "mirror_lam": 2.0}
    assert FW.cfg_of(opts)["top_n"] == 40 and FW.cfg_of(opts)["cut"] == 25 and "z(-ln rank)" in FW.body_text(opts) and "1.0 / (i + 1)" not in FW.body_text(opts)
    for bad in ({"deep": 25}, {"deep": 201}, {"deep": 40, "top_n": 30}, {"deep": 40, "lock_r1": True}):
        with pytest.raises(AssertionError):
            FW.cfg_of(bad)
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    rec, before, after = run_deep(tmp_path / "a", opts, {"ice": fake, "gl": fake, "mir": fake})
    vt = json.loads((PB / "vt_lists.json").read_text())
    assert rec["status"] == "applied" and rec["deep"]["lists"] == sum(v != "C" for v in before.values()) > 0 and 25 < rec["deep"]["longest"] <= 40
    lifted = 0
    for m in before:
        b, a = before[m].split(";"), after[m].split(";")
        if b == ["C"]:
            assert a == b          # outside the stratum: untouched
            continue
        d = vt[m]; have = {k for k in d["tower_keys"] if k}
        deep = [s for s, k in zip(d["smiles"], d["keys"]) if k not in have][:40]
        assert len(a) == min(25, len(deep)) and len(set(a)) == len(a) and set(a) <= set(deep)
        f = lambda xs: [CalcMolFormula(Chem.MolFromSmiles(x)) for x in xs]
        assert f(a) == f(deep[:len(a)])          # every slot keeps its formula
        lifted += bool(set(a) - set(b))
    assert lifted > 0 and rec["lists"]["changed"] >= lifted          # structures from beyond rank 25 reach the list
    with pytest.raises(RuntimeError):          # a failure is loud: without the library step's record the notebook stops
        run_deep(tmp_path / "b", opts, {"ice": fake, "gl": fake, "mir": fake}, drop="vt_lists.json")


def test_with_mirror_all_the_mirror_scores_every_molecule(tmp_path):
    seen = []

    def mir(items, budget):
        seen.extend(items)
        return fake(items, budget)
    with pytest.raises(AssertionError):
        FW.cfg_of({"mirror_all": True})          # only with the Mirror form
    rec, before, after, _ = run(tmp_path, {"mirror_lam": 1.0, "mirror_all": True}, hook={"ice": fake, "gl": fake, "mir": mir})
    assert rec["status"] == "applied" and rec["cfg"]["mirror_all"] is True and rec["mirror"]["status"] == "ok" and rec["mirror"]["molecules"] == len(seen)
    assert any(any(s.get("adduct") == "[M+H]+" and s.get("mode") == "positive" for s in it["spectra"]) for it in seen)          # molecules the two public models also score
    assert rec["mirror"]["molecules"] >= rec["ice"]["molecules"] and all(sorted(before[m].split(";")) == sorted(after[m].split(";")) for m in before)


def test_the_cell_text_does_not_depend_on_the_order_of_the_options():
    for a, b in (({"mirror_lam": 1.0, "mirror_all": True}, {"mirror_all": True, "mirror_lam": 1.0}),
                 ({"deep": 150, "lams": [2.0, 2.0], "mirror_lam": 2.0}, {"mirror_lam": 2.0, "lams": [2.0, 2.0], "deep": 150}),
                 ({"session_s": 28800.0, "mirror_lam": 1.0}, {"mirror_lam": 1.0, "session_s": 28800.0})):
        assert FW.body_text(a) == FW.body_text(b) and list(FW.cfg_of(a)) == list(FW.cfg_of(b))


def test_the_single_rank_probe_cuts_the_final_lists(tmp_path):
    for i, (pb, cut) in enumerate((({"mode": "rank", "k": 2}, lambda l: l[1:2]), ({"k": 3, "mode": "rank"}, lambda l: l[2:3]), ({"mode": "from", "k": 4}, lambda l: l[3:]))):
        d = tmp_path / str(i); d.mkdir()
        rec, before, after, root = run(d, {"probe": pb})
        full = dict(pd.read_csv(root / "submission_before_probe.csv", dtype=str, keep_default_na=False).values)
        plain = dict(pd.read_csv(root / "submission_before_fwd.csv", dtype=str, keep_default_na=False).values)
        assert rec["status"] == "applied" and rec["cfg"]["probe"] == {"mode": pb["mode"], "k": pb["k"]} and list(rec["cfg"]["probe"]) == ["mode", "k"] and plain == before
        assert any(full[m] != before[m] for m in before)          # the probe cuts the list AFTER the forward step
        assert all(after[m] == (";".join(cut(full[m].split(";"))) or "C") for m in before) and list(after) == list(before)
        pr = json.loads((root / "exp031_probe_receipt.json").read_text())
        assert pr["molecules"] == 48 and pr["placeholders"] == sum(v == "C" for v in after.values())
    for bad in ({"mode": "rank", "k": 0}, {"mode": "from", "k": 1}, {"mode": "top", "k": 2}, {"mode": "rank"}):
        with pytest.raises(AssertionError):
            FW.cfg_of({"probe": bad})
    with pytest.raises(AssertionError):
        FW.cfg_of({"probe": {"mode": "rank", "k": 2}, "deep": 150})
    (tmp_path / "x").mkdir()
    with pytest.raises(RuntimeError):          # a forward step that did not apply stops the notebook: no probe of an unfinished list
        run(tmp_path / "x", {"probe": {"mode": "rank", "k": 2}}, hook=lambda items, b: {})
    assert FW.body_text({"probe": {"mode": "rank", "k": 2}}) == FW.body_text({"probe": {"k": 2, "mode": "rank"}})


def test_the_conditional_probe_keeps_only_the_molecules_whose_first_two_are_one_site_variants(tmp_path):
    ns = {}
    src = FW.body_text({"probe": {"mode": "rank", "k": 1, "cond": "site12"}})
    exec(src[src.index("def _fw_cuts"):src.index("_fw_pi = ")], ns)
    one = ns["_fw_one_site"]
    assert one("Oc1ccc2ccccc2c1", "Oc1cccc2ccccc12")                              # a hydroxyl at another place
    assert one("COc1ccc(O)cc1", "COc1cccc(O)c1") and one("COc1cc(O)ccc1O", "COc1ccc(O)cc1O")
    assert one("OCC1OC(Oc2ccc(O)c3ccccc23)C(O)C(O)C1O", "OCC1OC(Oc2cc(O)c3ccccc3c2)C(O)C(O)C1O")          # a sugar at another place
    assert not one("Oc1ccc2ccccc2c1", "Oc1ccc2ccccc2c1")                           # the same structure
    assert not one("Oc1ccc2ccccc2c1", "Oc1ccc2ccccc2c1C") and not one("CCCCCCCC(=O)O", "c1ccccc1CCO") and not one("not a smiles", "C")
    kept = None
    for k in (1, 2):
        d = tmp_path / str(k); d.mkdir()
        rec, before, after, root = run(d, {"probe": {"cond": "site12", "k": k, "mode": "rank"}})
        full = {m: v.split(";") for m, v in pd.read_csv(root / "submission_before_probe.csv", dtype=str, keep_default_na=False).values}
        pr = json.loads((root / "exp031_probe_receipt.json").read_text())
        site = {m for m, l in full.items() if len(l) >= 2 and one(l[0], l[1])}
        assert rec["cfg"]["probe"] == {"mode": "rank", "k": k, "cond": "site12"} and list(rec["cfg"]["probe"]) == ["mode", "k", "cond"] and set(pr["kept"]) == site and 0 < len(site) < 48
        assert all(after[m] == (full[m][k - 1] if m in site else "C") for m in full)
        kept = site if kept is None else kept
        assert site == kept          # both probes read the same molecules
    print("one-site pairs on the 48 replay lists:", len(kept))
    with pytest.raises(AssertionError):
        FW.cfg_of({"probe": {"mode": "rank", "k": 1, "cond": "iso12"}})
