"""EXP021 probe tests: official-scorer arithmetic on synthetic labels (partition closure, TOP1 = top-1 accuracy, bands and groups add up),
placeholder safety, class disjointness/exhaustiveness and the row builder."""

from __future__ import annotations

import functools
import hashlib
import json
import math
import random
from pathlib import Path

import pandas as pd

from experiments.exp021 import exp021_probe as X

SCORER = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/official_scorer/casmi-mean-reciprocal-rank.ipynb")
SCORER_SHA = "3ae26d3b9664679ac4c93d356b353a90499ceb0af8162923cb5c9cee75318a25"
_cache = {}


def official_scorer():
    if "score" not in _cache:
        assert hashlib.sha256(SCORER.read_bytes()).hexdigest() == SCORER_SHA
        notebook = json.loads(SCORER.read_text())
        source = "\n".join("".join(cell.get("source", [])) for cell in notebook["cells"] if cell["cell_type"] == "code")
        namespace = {"__name__": "exp021_official_scorer"}
        exec(compile(source, str(SCORER), "exec"), namespace)
        namespace["install_dependencies"]()
        _cache["score"] = namespace["score"]
    return _cache["score"]


@functools.lru_cache(maxsize=None)
def score_key(value):
    """Official identity: stereo stripped, tautomer canonical, InChIKey14."""
    from rdkit import Chem
    from rdkit.Chem.MolStandardize import rdMolStandardize
    if "taut" not in _cache:
        _cache["taut"] = rdMolStandardize.TautomerEnumerator()
    mol = Chem.MolFromSmiles(value)
    if mol is None:
        return None
    Chem.RemoveStereochemistry(mol)
    return Chem.MolToInchiKey(_cache["taut"].Canonicalize(mol))[:14]


def frame(rows):
    return pd.DataFrame({"molecule_id": [f"m{i}" for i in range(len(rows))], "smiles": [";".join(row) for row in rows]})


def total(solution_smiles, rows):
    solution = pd.DataFrame({"molecule_id": [f"m{i}" for i in range(len(rows))], "smiles": solution_smiles})
    return official_scorer()(solution, frame(rows), "molecule_id")


# A pool of real, valid, >= 157 Da candidate structures (none is a placeholder).
BIG = ["CC(C)Cc1ccc(cc1)C(C)C(=O)O", "COc1cc2c(cc1OC)C(=O)C(CC2)Cc1ccccc1", "CN1CCC23c4c5ccc(O)c4OC2C(O)C=CC3C1C5", "O=C(O)c1ccccc1Nc1cccc(c1)C(F)(F)F",
       "CCOC(=O)c1ccc(NC(=O)c2ccccc2Cl)cc1", "Cc1ccc(cc1)S(=O)(=O)Nc1ccc(Cl)cc1C", "OC(=O)CCCCCCCCCCCCCCC(O)=O", "CC1=C(C(=O)c2ccccc2C1=O)CC=C(C)C",
       "NC(=O)c1ccc(cc1)S(=O)(=O)Nc1ccccc1", "COc1ccc(cc1)C(=O)c1ccc(OC)cc1OC", "CCCCCCCCCCCCCCCC(=O)OC", "Oc1ccc(cc1)C=CC(=O)c1ccc(O)cc1O",
       "O=C1c2ccccc2C(=O)c2c1cccc2Nc1ccccc1", "CC(C)(C)c1ccc(cc1)C(=O)Nc1ccc(Cl)cc1", "CCN(CC)C(=O)c1ccc(cc1)Oc1ccccc1", "COC(=O)c1ccc2c(c1)C(=O)c1ccccc1C2=O",
       "Cc1cc2c(cc1C)n(CCCO)c1ncnc(N)c12", "O=C(Nc1ccccc1)Nc1ccc(Cl)c(Cl)c1", "CC(=O)Oc1ccccc1C(=O)Nc1ccc(F)cc1", "Brc1ccc(cc1)C(=O)Nc1ccc(Br)cc1"]
assert len(BIG) == len(set(BIG)) == 20


SUBSTITUENTS = ["Cl", "Br", "F", "I", "O", "OC", "OCC", "C(=O)OC", "C(=O)OCC", "C#N", "C(F)(F)F", "S(C)(=O)=O", "N(=O)=O", "OC(=O)C", "C(C)C", "C(C)(C)C", "c1ccccc1",
                "Oc1ccccc1", "C=C", "SC", "CC#N", "C(=O)C", "OCCOC", "CCl", "CBr"]


def unique_molecule(uid):
    """750 distinct, valid, simple aromatics (all heavier than every placeholder); no hydrazine/enolisable oddities that slow tautomer canonicalisation."""
    assert 0 <= uid < 30 * len(SUBSTITUENTS)
    return "C" * (5 + uid % 30) + "c1ccc(" + SUBSTITUENTS[uid // 30] + ")cc1"


def synthetic_world(rng, n_rows=40, depth=(1, 18)):
    """Rows of globally unique candidates with random classes, lib_max and adducts, and answers inside (or outside) the rows."""
    rows, classes, answers, lib, adducts = [], [], [], [], []
    uids = list(range(30 * len(SUBSTITUENTS)))
    rng.shuffle(uids)
    for _ in range(n_rows):
        k = rng.randint(*depth)
        row = [unique_molecule(uids.pop()) for _ in range(k)]
        assert len({score_key(v) for v in row}) == len(row)
        rows.append(row)
        classes.append([rng.choice(X.CLASSES) for _ in row])
        answers.append(rng.choice(row) if rng.random() < 0.8 else "N#N")
        lib.append(rng.choice([0.1, 0.5, 0.69, 0.7, 0.85, 0.899, 0.9, 0.95, 1.0]))
        adducts.append(rng.choice([["[M+H]+"], ["[M-H]-"], ["[M+Na]+"], ["[M+NH4]+", "[M+H]+"], ["[M+Cl]-", "[M+CH2O2-H]-"], ["[M+K]+"]]))
    assert len({score_key(v) for r in rows for v in r}) == sum(len(r) for r in rows)      # unique across rows: class sets can be global
    return rows, classes, answers, lib, adducts


def test_candidate_classes_are_disjoint_exhaustive_and_ordered():
    train, gen, pc, pool, eng = {"T", "TG"}, {"G", "TG", "GP", "GE"}, {"P", "PP", "PE", "GP"}, {"PP", "O", "GP"}, {"PE", "GE", "E"}
    got = {key: X.candidate_class(key, train, gen, pc, pool, eng) for key in ("T", "TG", "G", "GP", "GE", "P", "PP", "PE", "E", "O", "X")}
    assert got == {
        "T": "TRAIN", "TG": "TRAIN",              # TRAIN wins over everything
        "G": "GEN", "GE": "GEN",                  # generated, not in the pool (GEN wins over engine 2)
        "GP": "OTHER",                            # generated but in the pool, and in the PubChem list but in the pool -> OTHER
        "P": "PUBCHEM",                           # channel only
        "PP": "OTHER", "PE": "OTHER",             # channel but also pool / engine 2 -> OTHER
        "E": "OTHER", "O": "OTHER", "X": "OTHER"}
    assert set(got.values()) <= set(X.CLASSES)


def test_lib_band_edges_and_core_adduct():
    assert [X.lib_band(v) for v in (1.0, 0.9, 0.8999, 0.7, 0.6999, 0.0)] == ["HI", "HI", "MID", "MID", "LOW", "LOW"]
    assert X.is_core_adduct(["[M+Na]+", "[M+H]+"]) and X.is_core_adduct(["[M-H]-"])
    assert not X.is_core_adduct(["[M+Na]+", "[M+NH4]+", "[M+CH2O2-H]-", "[M+Cl]-", "[M+K]+"]) and not X.is_core_adduct([])


def test_mask_positions_preserve_rank_and_trim():
    assert X.masked_positions(["c1ccccc1", "CCc1ccccc1", "COc1ccccc1"], [False, True, False]) == [X.PLACEHOLDER, "CCc1ccccc1"]
    assert X.masked_positions(["c1ccccc1"], [False]) == [X.PLACEHOLDER]
    assert X.masked_positions(["C", "c1ccccc1"], [False, True], score_key) == ["CC", "c1ccccc1"]      # a placeholder already used by the row is skipped


def test_placeholders_are_distinct_valid_ordinary_and_light():
    from rdkit import Chem
    from rdkit.Chem import Descriptors
    keys = [score_key(v) for v in X.PLACEHOLDERS]
    assert None not in keys and len(set(keys)) == len(keys) == 24
    assert max(Descriptors.ExactMolWt(Chem.MolFromSmiles(v)) for v in X.PLACEHOLDERS) < 143.0 < 157.0
    assert min(Descriptors.ExactMolWt(Chem.MolFromSmiles(v)) for v in BIG) > 157.0     # the synthetic answers are heavier than every placeholder
    # a row of 25 candidates keeping only the last needs 24 distinct placeholders and gets exactly them
    values = [f"CCCCCCCCCCCCCCCC{'C' * i}N" for i in range(25)]
    out = X.masked_positions(values, [False] * 24 + [True], score_key)
    assert out[:24] == list(X.PLACEHOLDERS) and out[24] == values[24]
    assert X.validate_probe_values(out, score_key) == {"guesses": 25, "real": 1, "placeholders": 24}


def test_placeholders_never_match_and_filler_submission_scores_zero():
    answers = BIG[:12]
    fillers = [[X.PLACEHOLDERS[i]] for i in range(12)]
    assert total(answers, fillers) == 0.0
    assert total(answers, [list(X.PLACEHOLDERS) for _ in answers]) == 0.0      # even all 24 at once in every row


def test_validate_rejects_duplicates_invalid_and_overlong():
    for bad in (["CCO", "OCC"], ["c1ccccc1", "c1ccccc1"], ["not-a-smiles"], [], ["C"] * 26):
        try:
            X.validate_probe_values(bad, score_key)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")


def test_official_scorer_partitions_top1_bands_and_adducts_on_synthetic_labels():
    rng = random.Random(21)
    for trial in range(3):
        rows, classes, answers, lib, adducts = synthetic_world(rng, n_rows=40)
        probes = {p: [] for p in X.PROBES}
        for row, labels, lm, ad in zip(rows, classes, lib, adducts):
            made = X.make_probe_rows(row, labels, lm, X.is_core_adduct(ad), score_key)
            for p in X.PROBES:
                probes[p].append(made[p])
                X.validate_probe_values(made[p], score_key)
        full = total(answers, rows)
        got = {p: total(answers, probes[p]) for p in X.PROBES}
        # (1) the four class probes add up to R, exactly
        assert full > 0 and all(got[p] > 0 for p in X.PROBES), (full, got)       # the arithmetic below is not vacuous
        assert math.isclose(got["P1"] + got["P2"] + got["P3"] + got["P4"], full, rel_tol=0.0, abs_tol=1e-12), (got, full)
        # (2) TOP1 is top-1 accuracy
        assert math.isclose(got["P5"], sum(a == r[0] for a, r in zip(answers, rows)) / len(rows), abs_tol=1e-15)
        assert got["P5"] <= full
        # (3) each band and its complement add up to R: HI + MID + LOW = R, and P8 + non-core = R
        low = [(row if X.lib_band(lm) == "LOW" else [X.PLACEHOLDER]) for row, lm in zip(rows, lib)]
        noncore = [(row if not X.is_core_adduct(ad) else [X.PLACEHOLDER]) for row, ad in zip(rows, adducts)]
        assert math.isclose(got["P6"] + got["P7"] + total(answers, low), full, abs_tol=1e-12)
        assert math.isclose(got["P8"] + total(answers, noncore), full, abs_tol=1e-12)
        # per molecule: the four class probes add up to that molecule's R score
        for i in range(len(rows)):
            one = lambda r: total([answers[i]], [r[i]])
            parts = sum(one(probes[p]) for p in ("P1", "P2", "P3", "P4"))
            assert parts == one(rows), (i, parts, one(rows))


def test_build_probe_frames_closure_with_provenance_fallback_rows_and_orphans():
    rng = random.Random(7)
    rows, classes, answers, lib, adducts = synthetic_world(rng, n_rows=30)
    ids = [f"m{i}" for i in range(len(rows))]
    train, pool = set(), set()
    gen, pcs, eng, base = {}, {}, {}, {}
    final, expected = {}, {name: 0 for name in X.CLASSES}
    for mid, row, labels in zip(ids, rows, classes):
        gen[mid], pcs[mid], eng[mid], base[mid] = set(), set(), set(), set()
        for value, label in zip(row, labels):
            key = score_key(value)
            expected[label] += 1
            if label == "TRAIN":
                train.add(key)
                base[mid].add(key)
            elif label == "GEN":
                gen[mid].add(key)
                base[mid].add(key)
            elif label == "PUBCHEM":
                pcs[mid].add(key)
            elif rng.random() < 0.5:
                pool.add(key)
                base[mid].add(key)
            else:
                eng[mid].add(key)
        final[mid] = row
    # one row is R's own `CCO` fallback (never an answer); its candidates leave the class counts
    for label in classes[0]:
        expected[label] -= 1
    expected["OTHER"] += 1
    final[ids[0]] = ["CCO"]
    probe_rows, stats = X.build_probe_frames(final, ids, train, pool, gen, pcs, eng, base, dict(zip(ids, lib)), dict(zip(ids, adducts)), score_key)
    assert stats["rows"] == len(ids) and stats["fallback_candidates"] == 1 and stats["orphans"] == 1       # `CCO` is not in any provenance set
    assert stats["class_counts"] == expected, (stats["class_counts"], expected)
    assert sum(stats["class_counts"].values()) == stats["candidates"]
    full = total(answers, [final[m] for m in ids])
    got = {p: total(answers, [r.split(";") for _, r in probe_rows[p]]) for p in X.PROBES}
    assert full > 0 and all(got[p] > 0 for p in ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8")), (full, got)
    assert math.isclose(got["P1"] + got["P2"] + got["P3"] + got["P4"], full, abs_tol=1e-12)
    assert [m for m, _ in probe_rows["P1"]] == ids
    assert stats["bands"]["HI"] + stats["bands"]["MID"] + stats["bands"]["LOW"] == len(ids)
    assert stats["core_adduct_rows"] == sum(X.is_core_adduct(a) for a in adducts)


def test_a_candidate_unseen_by_every_source_is_counted_as_an_orphan_and_lands_in_other():
    ids = ["m0"]
    row = ["CCCCCCCCCCCCCCCCCCN", "CCCCCCCCCCCCCCCCCCCN"]
    keys = [score_key(v) for v in row]
    probe_rows, stats = X.build_probe_frames({"m0": row}, ids, set(), set(), {"m0": set()}, {"m0": set()}, {"m0": set()}, {"m0": {keys[0]}}, {"m0": 0.95}, {"m0": ["[M+H]+"]}, score_key)
    assert stats["orphans"] == 1 and stats["orphan_rows"] == 1 and stats["class_counts"]["OTHER"] == 2


def test_pubchem_requires_channel_only_and_engine2_overlap_is_other_and_counted():
    ids = ["m0"]
    row = ["CCCCCCCCCCCCCCCCCCN", "CCCCCCCCCCCCCCCCCCCN", "CCCCCCCCCCCCCCCCCCCCN"]
    k = [score_key(v) for v in row]
    _, stats = X.build_probe_frames({"m0": row}, ids, set(), set(), {"m0": set()}, {"m0": {k[0], k[1]}}, {"m0": {k[1]}}, {"m0": {k[2]}}, {"m0": 0.1}, {"m0": ["[M+Na]+"]}, score_key)
    assert stats["class_counts"] == {"TRAIN": 0, "GEN": 0, "PUBCHEM": 1, "OTHER": 2}
    assert stats["pubchem_and_engine2"] == 1 and stats["bands"]["LOW"] == 1 and stats["core_adduct_rows"] == 0
