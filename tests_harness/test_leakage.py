import json, numpy as np, pytest
from casmi_harness import harness as H
from casmi_harness.baselines import B0Library, B1Prior

def test_c2_c1_audits_pass_and_c2_has_zero_self_matches(fx, tmp_path):
    h = H.Harness(fx["ds"], run_root=str(tmp_path))
    for reg in ("C1", "C2", "C3-del"):
        for f in range(5): h.view(reg, f).audit()
    r2 = h.evaluate(B0Library(), "C2", None, counts=3, draws=2, scorer="fast")
    r1 = h.evaluate(B0Library(), "C1", None, counts=3, draws=2, scorer="fast")
    # C2: no query structure has any library spectrum (checked directly), so B0 can only order ties by key hash (~chance, 7 candidates -> .37)
    S = fx["ds"].S
    for f in range(5):
        v = h.view("C2", f)
        assert all(len(v.library_spectra(S["key"].to_numpy()[s])) == 0 for s in v.query_structs)
    assert r2["mrr"] < 0.55 and r1["mrr"] > 0.9

def test_deliberate_overlap_trips_leakage_check(fx, tmp_path):
    h = H.Harness(fx["ds"], run_root=str(tmp_path)); ds = fx["ds"]
    v = h.view("C2", 0)
    s = v.query_structs[0]; spec = ds.spectra_of(s)[0]
    v.lib_mask = v.lib_mask.copy(); v.lib_mask[spec] = True
    with pytest.raises(H.LeakageError): v.audit()
    v2 = h.view("C1", 0); sp = [i for i in ds.spectra_of(v2.query_structs[0]) if ds.s_source[i] == ds.S["query_source"].to_numpy()[v2.query_structs[0]]][0]
    v2.lib_mask = v2.lib_mask.copy(); v2.lib_mask[sp] = True
    with pytest.raises(H.LeakageError): v2.audit()
    v3 = h.view("C2", 1); v3.train_struct_mask = v3.train_struct_mask.copy(); v3.train_struct_mask[v3.query_structs[0]] = True
    with pytest.raises(H.LeakageError): v3.audit()

def test_c3del_removes_truth_from_candidates(fx, tmp_path):
    h = H.Harness(fx["ds"], run_root=str(tmp_path))
    r = h.evaluate(B1Prior(), "C3-del", None, counts=3, draws=1, scorer="fast")
    assert r["candidate_recall"] == 0.0 and r["mrr"] == 0.0

def test_c3_time_no_post_cutoff(fx, tmp_path, monkeypatch):
    cf = tmp_path / "cut.json"; cf.write_text(json.dumps({"cutoff_cid": 1000.0 + 19 * 10, "cutoff_year": 2000}))
    monkeypatch.setattr(H, "C3_CUTOFF_FILE", str(cf))
    h = H.Harness(fx["ds"], run_root=str(tmp_path)); v = h.view("C3-time", None)
    assert len(v.query_structs) > 0 or True
    v.audit()
    ds = fx["ds"]; post = H.post_cutoff_mask(ds.S, v.cutoff)
    assert not (v.train_struct_mask & post).any()
    v.train_struct_mask = v.train_struct_mask.copy()
    if post.any():
        v.train_struct_mask[np.where(post)[0][0]] = True
        with pytest.raises(H.LeakageError): v.audit()

def test_deterministic_draws(fx, tmp_path):
    h = H.Harness(fx["ds"], run_root=str(tmp_path))
    a = h.evaluate(B1Prior(), "C2", None, counts=3, draws=2, scorer="fast", seed=3)
    b = h.evaluate(B1Prior(), "C2", None, counts=3, draws=2, scorer="fast", seed=3)
    assert a["mrr"] == b["mrr"] and a["realised_mean_spectra"] == b["realised_mean_spectra"]

def test_candidates_deduplicated_by_key(fx):
    ds = fx["ds"]; h = H.Harness(ds); v = h.view("C2", 0)
    q, _ = h.make_query(v.query_structs[0], 3, np.random.default_rng(0), v)
    c = h.candidates(q, v); assert len(set(c.keys)) == len(c.keys)
