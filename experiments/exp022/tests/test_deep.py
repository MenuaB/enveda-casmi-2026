"""EXP022 deep-probe tests: official-scorer arithmetic on synthetic labels (a probe earns exactly the deep credit R misses; nothing R already earns),
deep rows exclude R's final 25, placeholders never match, D5 = D1 restricted to the weak band, R's fusion and PubChem-order arithmetic reproduced."""

from __future__ import annotations

import functools
import hashlib
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.exp022 import exp022_deep as X

SCORER = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/official_scorer/casmi-mean-reciprocal-rank.ipynb")
SCORER_SHA = "3ae26d3b9664679ac4c93d356b353a90499ceb0af8162923cb5c9cee75318a25"
_cache = {}


def official_scorer():
    if "score" not in _cache:
        assert hashlib.sha256(SCORER.read_bytes()).hexdigest() == SCORER_SHA
        notebook = json.loads(SCORER.read_text())
        source = "\n".join("".join(cell.get("source", [])) for cell in notebook["cells"] if cell["cell_type"] == "code")
        namespace = {"__name__": "exp022_official_scorer"}
        exec(compile(source, str(SCORER), "exec"), namespace)
        namespace["install_dependencies"]()
        _cache["score"] = namespace["score"]
    return _cache["score"]


@functools.lru_cache(maxsize=None)
def official_key(value):
    """cell 22's canonicalize_smiles_to_ik14: stereo stripped, tautomer canonical, InChIKey14."""
    from rdkit import Chem
    from rdkit.Chem.MolStandardize import rdMolStandardize
    if "taut" not in _cache:
        _cache["taut"] = rdMolStandardize.TautomerEnumerator()
    mol = Chem.MolFromSmiles(value)
    if mol is None:
        return None
    Chem.RemoveStereochemistry(mol)
    return Chem.MolToInchiKey(_cache["taut"].Canonicalize(mol))[:14]


# distinct, valid, simple candidate structures (aryl alkanoic acids / alcohols / amides; no hydrazines, fast tautomer canonicalisation)
SUBST = ["F", "Cl", "Br", "OC", "C", "C(F)(F)F", "C#N", "SC"]
HEADS = ["OC(=O)", "OCC", "NC(=O)"]
STRUCTS = [f"{h}{'C' * n}c1ccc({x})cc1" for h in HEADS for x in SUBST for n in range(2, 14)]


def keymap(values):
    return {v: official_key(v) for v in values}


def score(truth, rows):
    """Official score of rows {mid: [smiles]} against truth {mid: smiles}."""
    mids = list(truth)
    solution = pd.DataFrame({"molecule_id": mids, "smiles": [truth[m] for m in mids]})
    submission = pd.DataFrame({"molecule_id": mids, "smiles": [";".join(rows[m]) for m in mids]})
    return official_scorer()(solution, submission, "molecule_id")


POOL_U, OUT_U = STRUCTS[::2], STRUCTS[1::2]          # catalogue (pool) structures vs structures outside the pool


def synthetic(seed, n=24):
    """n molecules: engine-1 pool lists from the pool universe, generated and PubChem lists mostly outside it (a few pool members on purpose),
    engine 2 overlapping engine 1, and R rows drawn from all sources."""
    rng = random.Random(seed)
    data = {}
    for i in range(n):
        pool_list = rng.sample(POOL_U, 110)
        outside = rng.sample(OUT_U, 100)
        gen = outside[:50] + pool_list[:3]
        pc = pool_list[5:9] + outside[50:95]
        e2 = pool_list[20:40] + rng.sample(POOL_U, 50)
        r_row = list(dict.fromkeys(pool_list[:rng.randint(0, 12)] + gen[:rng.randint(0, 4)] + pc[4:4 + rng.randint(0, 4)] + e2[:3]))[:25]
        data[f"m{i}"] = {"R": r_row, "pool": pool_list, "gen": gen, "e2": e2, "pc": pc, "lib_max": rng.choice([0.3, 0.69, 0.7, 0.85, 0.99])}
    return data


def build(data, pool_structs):
    ids = list(data)
    values = {v for d in data.values() for name in ("R", "pool", "gen", "e2", "pc") for v in d[name]}
    key_of = keymap(sorted(values))
    pool_keys = {official_key(v) for v in pool_structs}
    deep, rows, stats = X.build_deep({m: d["R"] for m, d in data.items()}, ids, key_of, {m: {"pool": d["pool"], "gen": d["gen"]} for m, d in data.items()},
                                     {m: d["e2"] for m, d in data.items()}, {m: d["pc"] for m, d in data.items()}, pool_keys, {m: d["lib_max"] for m, d in data.items()})
    return deep, rows, stats, key_of, pool_keys


def pool_of(data):
    return POOL_U


def test_structures_distinct():
    keys = [official_key(s) for s in STRUCTS]
    assert None not in keys and len(set(keys)) == len(STRUCTS)
    assert official_key(X.PLACEHOLDER) not in set(keys)


def test_deep_rows_exclude_r25_and_are_valid():
    data = synthetic(1)
    deep, rows, stats, key_of, pool_keys = build(data, pool_of(data))
    for probe in X.PROBES:
        for mid, value in rows[probe]:
            values = value.split(";")
            r_keys = {key_of[v] for v in data[mid]["R"]}
            if values == [X.PLACEHOLDER]:
                continue
            keys = [key_of[v] for v in values]
            assert not set(keys) & r_keys, (probe, mid)
            assert len(set(keys)) == len(keys) and 1 <= len(values) <= 25
    for mid, d in deep.items():
        r_keys = {key_of[v] for v in data[mid]["R"]}
        for name in ("CAT", "GEN", "PC"):
            assert not {k for _, k in d[name]} & r_keys
    assert stats["removed"]["in_r25"] > 0


def test_cat_removes_generated_and_pubchem_only_gen_and_pc_exclude_pool():
    data = synthetic(2)
    # make some generated keys appear in engine 2 (engine 2 is a catalogue): CAT must drop them
    for d in data.values():
        d["e2"] = d["gen"][:5] + d["e2"]
    deep, rows, stats, key_of, pool_keys = build(data, pool_of(data))
    for mid, d in deep.items():
        gen_keys = {key_of[v] for v in data[mid]["gen"]} - pool_keys
        cat_keys = {k for _, k in d["CAT"]}
        assert not cat_keys & gen_keys
        assert not {k for _, k in d["GEN"]} & pool_keys
        assert not {k for _, k in d["PC"]} & pool_keys
    assert stats["removed"]["generated"] > 0


def test_d5_is_d1_on_weak_band():
    data = synthetic(3)
    deep, rows, stats, key_of, pool_keys = build(data, pool_of(data))
    d1, d5 = dict(rows["D1"]), dict(rows["D5"])
    for mid, d in data.items():
        assert d5[mid] == (d1[mid] if d["lib_max"] < 0.7 else X.PLACEHOLDER), mid
    assert sum(d["lib_max"] < 0.7 for d in data.values()) == stats["weak_band"] > 0


def test_d2_is_cat_26_50():
    data = synthetic(4)
    deep, rows, stats, key_of, pool_keys = build(data, pool_of(data))
    d1, d2 = dict(rows["D1"]), dict(rows["D2"])
    for mid, d in deep.items():
        cat = [v for v, _ in d["CAT"]]
        assert d1[mid] == (";".join(cat[:25]) or X.PLACEHOLDER)
        assert d2[mid] == (";".join(cat[25:50]) or X.PLACEHOLDER)


def test_official_score_is_missing_credit():
    """Truths placed in R's row, in each deep segment, or nowhere: each probe's official score = (sum of 1/position in that probe's row) / n,
    and a truth that R lists can never be credited by any probe."""
    data = synthetic(5, n=30)
    deep, rows, stats, key_of, pool_keys = build(data, pool_of(data))
    rng = random.Random(55)
    truth, expected = {}, {p: 0.0 for p in X.PROBES}
    for i, (mid, d) in enumerate(deep.items()):
        kind = i % 6
        cat = [v for v, _ in d["CAT"]]
        if kind == 0:
            t = rng.choice(data[mid]["R"])                       # R already has it: no probe may earn it
        elif kind == 1 and cat:
            t = cat[rng.randrange(min(25, len(cat)))]
        elif kind == 2 and len(cat) > 25:
            t = cat[25 + rng.randrange(min(25, len(cat) - 25))]
        elif kind == 3 and d["GEN"]:
            t = d["GEN"][rng.randrange(min(25, len(d["GEN"])))][0]
        elif kind == 4 and d["PC"]:
            t = d["PC"][rng.randrange(min(25, len(d["PC"])))][0]
        else:
            t = "OC(=O)CCCCCCCCCCCCCCCCCCCCC"                    # in no list
        truth[mid] = t
    for probe in X.PROBES:
        row = dict(rows[probe])
        credit = 0.0
        for mid, t in truth.items():
            values = row[mid].split(";")
            tk = official_key(t)
            hits = [p for p, v in enumerate(values, 1) if official_key(v) == tk]
            if hits:
                assert tk not in {key_of[v] for v in data[mid]["R"]}
                credit += 1.0 / hits[0]
        expected[probe] = credit / len(truth)
        got = score(truth, {m: row[m].split(";") for m in truth})
        assert abs(got - expected[probe]) < 1e-12, (probe, got, expected[probe])
    assert expected["D1"] > 0 and expected["D2"] > 0 and expected["D3"] > 0 and expected["D4"] > 0
    # R's own rows earn the kind-0 molecules; the deep probes never do
    r_rows = {m: data[m]["R"] for m in truth}
    r_credit = score(truth, r_rows)
    assert r_credit > 0


def test_placeholders_never_match():
    data = synthetic(6)
    truth = {m: d["R"][0] for m, d in data.items()}
    assert score(truth, {m: [X.PLACEHOLDER] for m in truth}) == 0.0
    deep, rows, stats, key_of, pool_keys = build(data, pool_of(data))
    placeholder_rows = {m: [X.PLACEHOLDER] for m, v in rows["D5"] if v == X.PLACEHOLDER}
    assert placeholder_rows and score({m: truth[m] for m in placeholder_rows}, placeholder_rows) == 0.0


def test_validate_row_rejects():
    k = keymap(STRUCTS[:6])
    for bad in ([], STRUCTS[:1] * 2, [X.PLACEHOLDER, STRUCTS[0]], STRUCTS[:26]):
        try:
            X.validate_row(bad, keymap(bad) if bad else {}, [])
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad[:3]}")
    try:
        X.validate_row(STRUCTS[:3], k, [k[STRUCTS[2]]])
        raise AssertionError("accepted an R key")
    except ValueError:
        pass
    assert X.validate_row([X.PLACEHOLDER], {}, []) == 0


def metric_fusion(first, second, identity, alpha=0.6, offset=3.0, limit=40):
    """R cell 22, verbatim."""
    scores, representatives = {}, {}
    collapsed = 0
    for candidates, weight in ((first, 1.0), (second, alpha)):
        seen = set()
        for candidate in candidates:
            key = identity(candidate)
            if key is None:
                continue
            if key in seen:
                collapsed += 1
                continue
            seen.add(key)
            scores[key] = scores.get(key, 0.0) + weight / (offset + len(seen))
            representatives.setdefault(key, candidate)
    ordered = sorted(scores, key=lambda key: -scores[key])[:limit]
    return [representatives[key] for key in ordered], [scores[key] for key in ordered], collapsed


def test_rrf_matches_r_metric_fusion():
    rng = random.Random(7)
    for _ in range(20):
        a = rng.sample(STRUCTS, 60) + rng.sample(STRUCTS, 10)       # repeats collapse
        b = rng.sample(STRUCTS, 50)
        k = keymap(set(a) | set(b))
        r_values, r_scores, _ = metric_fusion(a, b, k.get, limit=10 ** 6)
        fused, scores = X.rrf_fuse(X.keyed(a, k), X.keyed(b, k))
        assert [v for v, _ in fused] == r_values and scores == r_scores


def test_pc_channel_order_matches_probe_one():
    """The v17 probe_one arithmetic: zf = z(fz); sc = zf + POP_LAM * pop[idx] (pop float32); argsort(-sc, stable)."""
    rng = np.random.default_rng(8)
    for _ in range(20):
        n = int(rng.integers(5, 400))
        pop = (rng.random(n * 2).astype(np.float32) * 5).astype(np.float32) + np.float32(0.25)
        idx = np.sort(rng.choice(n * 2, size=n, replace=False))
        fz = np.round(rng.normal(size=n) * 50, 1)                   # ties on purpose
        fz64 = np.asarray(fz, np.float64)
        zf = (fz64 - fz64.mean()) / (fz64.std() + 1e-9)
        sc = zf + 0.25 * pop[idx]
        assert np.array_equal(np.argsort(-sc, kind="stable"), X.pc_channel_order(list(fz), pop[idx], 0.25))


def test_pc_walk_like_probe_one():
    k = keymap(STRUCTS[:40])
    pool = {k[s] for s in STRUCTS[:40:3]}
    raw = STRUCTS[:40] + STRUCTS[:5]
    walked = X.pc_walk(raw, k, pool, 10)
    assert len(walked) == 10 and not {kk for _, kk in walked} & pool
    expect = [s for s in STRUCTS[:40] if k[s] not in pool][:10]
    assert [v for v, _ in walked] == expect
