import numpy as np, pandas as pd, pytest
from casmi_harness import identity, scoring, counts, adducts, design
from casmi_harness.entropy import prep, entropy_sim

SMILES = ["CC(N)C(=O)O", "C[C@H](N)C(=O)O", "Oc1ccccn1", "O=c1cccc[nH]1", "CC(=O)CC(C)=O", "C/C=C/C(=O)O",
          "O=C(O)c1ccccc1O", "CCO", "c1ccc2[nH]ccc2c1", "COc1ccc(CC=C)cc1O", "CC(C)=CCc1c(O)cc(O)c2c1oc(=O)cc2"]

def test_rdkit_pin():
    identity.require_official_rdkit()

def test_official_key_matches_scorer_after_strip():
    mod, _ = scoring.official(); mod.install_dependencies()
    for s in SMILES:
        stripped = identity.strip_stereo_smiles(s)
        assert identity.official_key(s) == mod.canonicalize_smiles_to_ik14(stripped), s

def test_stereo_and_tautomer_invariance():
    assert identity.official_key("C[C@H](N)C(=O)O") == identity.official_key("CC(N)C(=O)O")
    assert identity.official_key("Oc1ccccn1") == identity.official_key("O=c1cccc[nH]1")

def test_scorer_parity_on_fixtures():
    truth = {"a": "CC(N)C(=O)O", "b": "O=C(O)c1ccccc1O", "c": "CCO"}
    ranked = {"a": ["CCO", "C[C@H](N)C(=O)O"], "b": ["O=C(O)c1ccccc1O"], "c": ["CC=O", "CCCO"]}
    off = scoring.official_mrr(truth, ranked)
    keys = {k: identity.official_key(v) for k, v in truth.items()}
    fast = scoring.fast_mrr([keys[k] for k in truth], [[identity.official_key(s) for s in ranked[k]] for k in truth])
    assert off == pytest.approx(fast) == pytest.approx((0.5 + 1 + 0) / 3)

def test_official_scorer_hash_is_pinned():
    import hashlib, json
    _, h = scoring.official()
    assert len(h) == 64

def test_counts_hit_requested_mean():
    for target in (3.0, 6.0):
        ks, p = counts.count_distribution(target)
        assert abs((ks * p).sum() - target) < 1e-3 and ks.min() == 1 and ks.max() == 16
    a = counts.draw_counts(1000, 3.0, seed=1); b = counts.draw_counts(1000, 3.0, seed=1)
    assert (a == b).all() and (counts.draw_counts(1000, 3.0, seed=2) != a).any()

def test_adduct_roundtrip_and_mass():
    for a in ["[M+H]+", "[M-H]-", "[M+Na]+", "[M+CH2O2-H]-", "[M+FA-H]-", "[2M+H]+", "[M+2H]2+"]:
        m = adducts.neutral_from_mz(adducts.mz_from_neutral(348.1234, a), a)
        assert m == pytest.approx(348.1234, abs=1e-9)
    assert adducts.mz_from_neutral(180.0634, "[M+H]+") == pytest.approx(181.07066, abs=1e-4)
    assert adducts.normalise("[M+FA-H]-") == "[M+CH2O2-H]-"

def test_entropy_similarity_identity_and_disjoint():
    a = prep([100.0, 150.0, 200.0], [1.0, 0.5, 0.2]); b = prep([300.0, 350.0], [1.0, 0.3])
    assert entropy_sim(a, a) == pytest.approx(1.0, abs=1e-9)
    assert entropy_sim(a, b) == pytest.approx(0.0, abs=1e-9)

def test_folds_deterministic_and_balanced():
    g = pd.Series(["s%d" % (i % 37) for i in range(2000)])
    f1 = design.assign_folds(g, None, 5); f2 = design.assign_folds(g, None, 5)
    assert (f1 == f2).all()
    sizes = f1.value_counts()
    assert sizes.max() - sizes.min() < 100
    for grp in g.unique():   # a scaffold group never straddles folds
        assert f1[g == grp].nunique() == 1

def test_universe_index_and_lazy_columns(fx):
    U = fx["ds"].U
    k = list(U.keys_of([0, 3, 7]))
    assert list(U.index_of(k)) == [0, 3, 7] and U.index_of(["ZZZZZZZZZZZZZZ"])[0] == -1
    assert list(U.df["smiles"].to_numpy()[np.array([0, 3])]) == [U.smiles_of([0])[0], U.smiles_of([3])[0]]
