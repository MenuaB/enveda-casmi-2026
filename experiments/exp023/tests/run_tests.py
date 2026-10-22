"""EXP023 unit tests (plain python; run with the EXP015 venv: PYTHONPATH=. python experiments/exp023/tests/run_tests.py [name ...])."""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "experiments/exp023/stage"))
import numpy as np  # noqa: E402
from rdkit import Chem  # noqa: E402

import genlib as G  # noqa: E402
import integrate as I  # noqa: E402

PANEL = [
    "O=c1c(O)c(-c2ccc(O)c(O)c2)oc2cc(O)cc(O)c12",                                  # quercetin
    "O=C1CC(c2ccc(O)cc2)Oc2cc(OC3OC(CO)C(O)C(O)C3O)cc(O)c21",                      # naringenin glucoside
    "COc1ccc2cc3[n+](cc2c1OC)CCc1cc2OCOc2cc1-3",                                   # berberine
    "CC(=O)OC1C(=O)C2(C)C(O)CC3OCC3(OC(C)=O)C2C(OC(=O)c2ccccc2)C2(O)CC(O)C(C)=C1C2(C)C",
    "CC(C)CC(NC(=O)C(N)Cc1ccccc1)C(=O)O",
    "OC(=O)CCCC(O)CCC=CC",                                                         # hydroxy acid (lactonisation, dehydration)
    "CC1=CCC(CC1)C(C)(C)O",                                                        # terpene alcohol
    "OC1C(O)C(O)C(OC2C=CC(CO)OC2)OC1CO",                                           # glycoside-like
    "c1ccc(OC2OC(COC(=O)c3cc(O)c(O)c(O)c3)C(O)C(O)C2O)cc1",                        # galloyl glucoside
    "COC(=O)C=Cc1ccc(OC2OC(CO)C(O)C(O)C2O)c(O)c1",                                 # ferulate-like glycoside
    "CC(C)=CCc1c(O)cc2c(c1O)C(=O)C=C(c1ccccc1)O2",                                 # prenylflavone
    "OC1CCC2(C)C(=CCC3C2CCC2(C)C(C(C)CCC=C(C)C)CCC32)C1",                          # sterol-like
]


def _counts(smiles):
    return G.mol_formula_counts(Chem.MolFromSmiles(smiles))


def test_edit_set_is_harness_v10():
    from casmi_harness import edits as H
    assert H.EDITS_VERSION == G.EDITS_VERSION == "1.0"
    assert set(H.EDITS) == set(G.EDITS_V10)
    for name, (fw, rv, delta) in H.EDITS.items():
        assert G.EDITS_V10[name] == (fw, rv, delta), name


def test_edit_formula_deltas():
    """Every product of every edit (v1.0 and v1.1) differs from its seed by exactly the declared formula delta; no edit is vacuous on the panel."""
    for label, edits in (("v1.0", G.EDITS_V10), ("v1.1", {**G.EDITS_V10, **G.EDITS_V11})):
        productive = {name: 0 for name in edits}
        for smi in PANEL:
            mol = Chem.MolFromSmiles(smi)
            c0 = _counts(smi)
            for name, (_fw, _rv, delta) in edits.items():
                want = G.shift_formula(c0, delta)
                products = G.apply_forward(mol, name, edits, limit=60)
                for p in list(products)[:30]:
                    got = _counts(p)
                    assert want is not None and got == want, f"{label} {name}: {smi} -> {p}: {got} != {want}"
                    productive[name] += 1
        dead = [n for n, k in productive.items() if k == 0]
        assert not dead, f"{label} edits with no products on the panel: {dead}"


def test_forward_edit_respects_targets_and_sanity():
    smi = PANEL[0]
    mol = Chem.MolFromSmiles(smi)
    c0 = _counts(smi)
    glyc = G.shift_formula(c0, G.EDITS["hexosylation"][2])
    targets = {G.hill(glyc): glyc}
    for name in G.EDITS:
        out = G.forward_edit(mol, c0, name, targets)
        if name != "hexosylation":
            assert not out, name
    out = G.forward_edit(mol, c0, "hexosylation", targets)
    assert out and all(G.hill(_counts(s)) == G.hill(glyc) for s in out)
    # sanity filter: a gem-diol and a strained lactone are rejected
    assert not G.sane(Chem.MolFromSmiles("CC(O)(O)C"))
    assert not G.sane(Chem.MolFromSmiles("O=C1OC1C"))
    assert G.sane(Chem.MolFromSmiles("CC(O)C"))


def test_expand_seeds_two_formulas_and_priors():
    seeds = [(PANEL[0], "T", 0.0)]
    c0 = _counts(PANEL[0])
    t1, t2 = G.shift_formula(c0, G.EDITS["O-methylation"][2]), G.shift_formula(c0, G.EDITS["hydroxylation"][2])
    targets = {G.hill(t1): t1, G.hill(t2): t2}
    priors = {"O-methylation": 0.2, "hydroxylation": 0.05}
    out = G.expand_seeds(seeds, targets, priors)
    edits_seen = {r["edit"] for r in out.values()}
    assert {"O-methylation", "hydroxylation"} <= edits_seen <= {"O-methylation", "C-methylation", "hydroxylation"}, edits_seen   # C-methylation shares O-methylation's formula delta
    for s, r in out.items():
        assert r["formula"] in targets and G.hill(_counts(s)) == r["formula"]
    # per-site normalisation: more sites -> lower log prior
    assert G.edit_log_prior(priors, "hydroxylation", 1) > G.edit_log_prior(priors, "hydroxylation", 5)


def test_hill_roundtrip():
    for f in ("C15H10O7", "C21H22O10", "C6H12O6", "H2O", "CH4N2O", "C20H18NO4", "H3NO", "C5H5N5"):
        assert G.hill(G.parse_formula(f)) == f, f


def _keyset(keys):
    return G.KeySet(np.sort(np.array([k.encode() for k in keys], dtype="S14")))


def test_novelty_filter_definition():
    universe = _keyset(["AAAAAAAAAAAAAA", "BBBBBBBBBBBBBB"])
    blocked = {"CCCCCCCCCCCCCC"}
    keys = ["AAAAAAAAAAAAAA", "CCCCCCCCCCCCCC", "DDDDDDDDDDDDDD", None, "EEEEEEEEEEEEEE"]
    flags = G.novel_keys(keys, universe, blocked)
    assert flags.tolist() == [False, False, True, False, True]


def test_novelty_pass_never_returns_known_keys():
    """Real structures: a universe key and an R-list key are filtered by identity (not by string); a tautomer / stereo variant of a known structure is also filtered."""
    known = "O=c1c(O)c(-c2ccc(O)c(O)c2)oc2cc(O)cc(O)c12"                    # quercetin
    known_taut = "Oc1cc(O)c2c(c1)oc(-c1ccc(O)c(O)c1)c(O)c2=O"                # quercetin written as another tautomer (enol form of the pyranone)
    r_listed = "CC(C)CC(NC(=O)C(N)Cc1ccccc1)C(=O)O"
    fresh = ["COC(=O)CC1CCC(C)C(O)C1", "CC1CCC(O)C(CC(=O)OC)C1O"]
    k_known, k_r = G.official_key(known), G.official_key(r_listed)
    assert k_known and k_r
    assert G.official_key(known_taut) == k_known
    universe = _keyset([k_known])
    kept, stats = G.novelty_pass([known, known_taut, r_listed] + fresh + [fresh[0], "not a smiles"], universe, {k_r}, n_target=10, max_tries=100)
    smiles_kept = [s for s, _ in kept]
    assert smiles_kept == fresh, smiles_kept
    assert stats["in_universe"] == 2 and stats["blocked"] == 1 and stats["duplicate"] == 1 and stats["no_key"] == 1, stats
    for _s, k in kept:
        assert not universe.contains([k])[0] and k != k_r


def test_combine_scores_drops_sparse_parts_without_fill_in():
    n = 20
    rng = np.random.default_rng(0)
    parts = {"mirror": rng.normal(size=n), "glacier": np.where(np.arange(n) < 4, 1.0, np.nan), "fz": rng.normal(size=n), "np": rng.normal(size=n), "edit": -rng.random(n)}
    w = dict(mirror=1.0, glacier=2.0, fz=0.5, np=0.3, edit=0.2)
    full = G.combine_scores(parts, w)
    parts2 = dict(parts)
    parts2["glacier"] = np.full(n, np.nan)
    none = G.combine_scores(parts2, w)
    assert np.allclose(full, none), "GLACIER covering < half of the pool must be dropped, not filled in"


def _hang_or_square(x):
    import time
    if x == 3:
        time.sleep(3600)        # a worker stuck in a non-interruptible call
    return x * x


def test_unordered_pool_survives_hung_worker():
    """The stage's drain pattern (imap_unordered + bounded next() + terminate) returns every other molecule's result and honours the deadline when one worker never returns."""
    import multiprocessing as mp
    import time
    t0 = time.time()
    got = []
    with mp.Pool(3) as pool:
        it = pool.imap_unordered(_hang_or_square, range(8), chunksize=1)
        while time.time() - t0 < 6:
            try:
                got.append(it.next(timeout=1))
            except StopIteration:
                break
            except mp.TimeoutError:
                continue
        pool.terminate()
    assert sorted(got) == [x * x for x in range(8) if x != 3], got
    assert time.time() - t0 < 12


def test_official_key_skips_tautomer_risky_molecules():
    assert G.official_key("NN=NN=NN=NC") is None                      # N-N chain: no key (tautomer canonicalisation can hang)
    assert G.official_key("C" * 120) is None                           # beyond MAX_KEY_HEAVY
    assert G.official_key("CCO") is not None


def test_np_floor_keeps_unscored_and_drops_degenerate():
    keep = G.np_floor_mask([1.2, -0.9, -2.67, -3.5, float("nan")])
    assert keep.tolist() == [True, True, True, False, True]
    assert G.np_floor_mask([-3.0]).tolist() == [True]      # the floor itself passes


def test_np_model_loads_from_neutral_name_and_scores():
    """Kaggle decompresses *.gz uploads, so the NP model ships as publicnp.model.bin (same gzip pickle); the scorer must read it by that name."""
    assets = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023/assets/np_model")
    if not (assets / "publicnp.model.bin").exists():
        return
    sys.path.insert(0, str(assets))
    import npscorer
    fs = npscorer.readNPModel(str(assets / "publicnp.model.bin"))
    quercetin = Chem.MolFromSmiles("O=c1c(O)c(-c2ccc(O)c(O)c2)oc2cc(O)cc(O)c12")
    plain_drug = Chem.MolFromSmiles("CC(=O)Nc1ccc(O)cc1")
    assert npscorer.scoreMol(quercetin, fs) > 1.0 > npscorer.scoreMol(plain_drug, fs)


def _k(s):
    return s.lower().strip("x")      # a toy identity: x-padding and case do not change identity


R25 = [f"r{i}" for i in range(1, 26)]
GEN = [f"g{i}" for i in range(1, 15)]


def test_integration_tail_keeps_head_and_fills_16_to_25():
    out = I.merge_tail(R25, GEN, _k)
    assert out[:15] == R25[:15] and out[15:25] == GEN[:10] and len(out) == 25
    out = I.merge_tail(R25, GEN[:3], _k)                       # a short generator list: R's old tail fills the rest
    assert out[:15] == R25[:15] and out[15:18] == GEN[:3] and out[18:] == R25[15:22] and len(out) == 25
    assert I.merge_tail(R25, [], _k) == R25


def test_integration_never_repeats_r_candidates_or_identities():
    gen = ["R3", "g1", "G1x", "g2"]                            # R3 is R's third (identity); G1x repeats g1
    out = I.merge_tail(R25, gen, _k)
    assert out.count("r3") == 1 and "R3" not in out and out.count("g1") + out.count("G1x") == 1
    assert len({_k(s) for s in out}) == len(out)


def test_integration_gate_slots():
    out = I.merge_gate(R25, GEN, _k, selected=True)
    assert out[0] == "r1" and out[1] == "g1" and out[2:5] == ["g2", "g3", "g4"] and len(out) == 25
    assert out[5:15] == R25[1:11]                              # R's candidates 2-11 follow in order
    assert out[15:25] == GEN[4:14]                             # the generator's tail occupies slots 16-25
    prom = I.merge_gate(R25, GEN, _k, selected=True, promote=True)
    assert prom[0] == "g1" and prom[1] == "r1"
    assert I.merge_gate(R25, GEN, _k, selected=False) == I.merge_tail(R25, GEN, _k)       # elsewhere I-TAIL
    assert I.merge_gate(R25, [], _k, selected=True) == R25                                  # nothing generated: R unchanged
    assert len({_k(s) for s in out}) == len(out) and all(s in set(R25) | set(GEN) for s in out)


def test_integration_displacement_probe_is_a_mask_of_r():
    assert I.displacement_rows(R25, True) == R25
    assert I.displacement_rows(R25, False) == ["C"]
    assert I.displacement_rows([], True) == ["C"]


def main():
    names = sys.argv[1:]
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f) and (not names or n in names)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print("PASS", name)
        except Exception:
            failed += 1
            print("FAIL", name)
            traceback.print_exc()
    print(f"{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
