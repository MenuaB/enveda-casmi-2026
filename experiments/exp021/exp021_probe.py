"""EXP021 attribution probes on R: pure classification, masking and validation helpers (embedded verbatim into the probe notebooks).

Every probe is R's final lists with a post-processing mask: kept candidates keep their exact positions, masked positions
become ordinary placeholder molecules that can never be an answer (all under 143 Da; hidden neutral masses start at 157 Da).
Because the official metric gives a molecule 1/rank of its first correct guess, a probe's public score is exactly the share of R's score
earned by the kept candidates, and probes that partition the candidates add up to R's score.

Candidate classes (disjoint, in this order), by the candidate's official tautomer-canonical InChIKey14:
  TRAIN    key is a training-set identity
  GEN      key came from engine-1 generation (pid == -1) and is not in the engine-1 pool
  PUBCHEM  key is in the molecule's PubChem-channel list, not in the pool, and not in engine 2's list (channel-only)
  OTHER    everything else: pool / COCONUT / ChEBI / LIPID MAPS and engine-2 catalogue structures that are not training identities
"""

from collections import Counter

PLACEHOLDERS = (
    "C", "CC", "CCC", "CCCC", "CCCCC", "CCCCCC", "CCCCCCC", "CCCCCCCC",
    "CCCCCCCCC", "CCCCCCCCCC", "O", "N", "CO", "CN", "CCO", "CCN", "OCCO",
    "CC(C)C", "CC(C)O", "C=C", "C#C", "CC=O", "OC=O", "NC=O",
)
PLACEHOLDER = PLACEHOLDERS[0]
CLASSES = ("TRAIN", "GEN", "PUBCHEM", "OTHER")
PROBES = ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8")
PROBE_NAMES = {"P1": "TRAIN", "P2": "PUBCHEM", "P3": "OTHER", "P4": "GEN", "P5": "TOP1",
               "P6": "LIB-HI", "P7": "LIB-MID", "P8": "CORE-ADDUCT"}
CLASS_PROBE = {"P1": "TRAIN", "P2": "PUBCHEM", "P3": "OTHER", "P4": "GEN"}
CORE_ADDUCTS = frozenset({"[M+H]+", "[M-H]-"})
LIB_HI, LIB_MID = 0.9, 0.7


def candidate_class(key, train_keys, generated_keys, pubchem_keys, pool_keys, engine2_keys=frozenset()):
    """The preregistered disjoint class precedence TRAIN -> GEN -> PUBCHEM -> OTHER."""
    if key in train_keys:
        return "TRAIN"
    if key in generated_keys and key not in pool_keys:
        return "GEN"
    if key in pubchem_keys and key not in pool_keys and key not in engine2_keys:
        return "PUBCHEM"
    return "OTHER"


def lib_band(lib_max):
    """HI: lib_max >= .9; MID: .7 <= lib_max < .9; LOW: lib_max < .7 (the weak band)."""
    lib_max = float(lib_max)
    if lib_max >= LIB_HI:
        return "HI"
    if lib_max >= LIB_MID:
        return "MID"
    return "LOW"


def is_core_adduct(adducts):
    """True when the molecule has at least one [M+H]+ or [M-H]- spectrum."""
    return bool(CORE_ADDUCTS & set(adducts))


def masked_positions(values, keep, score_key=lambda value: value):
    """Preserve kept ranks, replace masked positions with distinct non-colliding placeholders, trim trailing masks.

    A row with nothing kept becomes the single placeholder `C`.
    """
    flags = list(keep)
    if len(flags) != len(values):
        raise ValueError("mask and candidate lengths differ")
    reserved = {score_key(value) for value in values}
    placeholder_values = [value for value in PLACEHOLDERS if score_key(value) not in reserved]
    last = max((i for i, flag in enumerate(flags) if flag), default=-1)
    if last < 0:
        if not placeholder_values:
            raise ValueError("no noncolliding placeholder is available")
        return placeholder_values[:1]
    needed = sum(not flag for flag in flags[: last + 1])
    if needed > len(placeholder_values):
        raise ValueError(f"need {needed} distinct placeholders, have {len(placeholder_values)}")
    result, next_placeholder = [], 0
    for i, value in enumerate(values[: last + 1]):
        if flags[i]:
            result.append(value)
        else:
            result.append(placeholder_values[next_placeholder])
            next_placeholder += 1
    return result


def make_probe_rows(values, classes, lib_max, core_adduct, score_key=lambda value: value):
    """All eight probe rows of one molecule.

    P1-P4 keep one candidate class; P5 keeps the first candidate; P6/P7 keep the full row inside a lib_max band and
    P8 keeps the full row of a core-adduct molecule (a row outside the band/group becomes `C`).
    """
    if not values or len(values) != len(classes):
        raise ValueError("candidate values/classes must be nonempty and aligned")
    if any(value not in CLASSES for value in classes):
        raise ValueError("unknown candidate class")
    band = lib_band(lib_max)
    rows = {probe: masked_positions(values, (label == name for label in classes), score_key) for probe, name in CLASS_PROBE.items()}
    rows["P5"] = list(values[:1])
    rows["P6"] = list(values) if band == "HI" else [PLACEHOLDER]
    rows["P7"] = list(values) if band == "MID" else [PLACEHOLDER]
    rows["P8"] = list(values) if core_adduct else [PLACEHOLDER]
    return rows


def validate_probe_values(values, score_key):
    """Row-level checks the hidden scorer needs: 1-25 guesses, valid SMILES, no duplicate identity."""
    if not 1 <= len(values) <= 25:
        raise ValueError(f"invalid guess count: {len(values)}")
    all_keys, real_keys, placeholders = [], [], 0
    for value in values:
        key = score_key(value)
        if key is None:
            raise ValueError(f"invalid SMILES: {value!r}")
        all_keys.append(key)
        if value in PLACEHOLDERS:
            placeholders += 1
        else:
            real_keys.append(key)
    if len(all_keys) != len(set(all_keys)):
        raise ValueError("duplicate identity in probe row")
    return {"guesses": len(values), "real": len(real_keys), "placeholders": placeholders}


def class_counts(classes_by_row):
    counts = Counter(value for row in classes_by_row for value in row)
    if set(counts) - set(CLASSES):
        raise ValueError("unknown class in class count")
    return {name: int(counts.get(name, 0)) for name in CLASSES}


def classify_row(values, keys, train_keys, generated_keys, pubchem_keys, pool_keys, engine2_keys):
    """Classes of one row's candidates (aligned with `values`)."""
    return [candidate_class(key, train_keys, generated_keys, pubchem_keys, pool_keys, engine2_keys) for key in keys]


def build_probe_frames(rows, expected_ids, train_keys, pool_keys, generated, pubchem, engine2, base_keys, lib_max, adducts, score_key):
    """Build all probe outputs from R's final rows.

    rows       dict molecule_id -> list of final SMILES (R's `submission.csv`)
    generated  / pubchem / engine2 / base_keys   dict molecule_id -> set of keys (engine-1 generated, PubChem channel, engine-2 list, engine-1 list)
    lib_max    dict molecule_id -> float ; adducts dict molecule_id -> iterable of adduct strings
    Returns (probe_rows, stats): probe_rows[P] = [(molecule_id, 'a;b;c'), ...] in `expected_ids` order.
    """
    probe_rows = {probe: [] for probe in PROBES}
    stats = {"rows": 0, "candidates": 0, "fallback_candidates": 0, "orphans": 0, "orphan_rows": 0, "pubchem_and_engine2": 0, "generated_in_pool": 0,
             "class_counts": {name: 0 for name in CLASSES}, "bands": {"HI": 0, "MID": 0, "LOW": 0}, "core_adduct_rows": 0,
             "by_probe": {probe: {"rows_kept": 0, "real": 0, "placeholders": 0} for probe in PROBES}}
    for mid in expected_ids:
        values = [value for value in rows[mid] if value]
        keys = [score_key(value) for value in values]
        if not values or any(key is None for key in keys) or len(set(keys)) != len(keys):
            raise ValueError(f"invalid or duplicate R candidates: {mid}")
        gen, pcs, eng, base = generated.get(mid, frozenset()), pubchem.get(mid, frozenset()), engine2.get(mid, frozenset()), base_keys.get(mid, frozenset())
        classes = classify_row(values, keys, train_keys, gen, pcs, pool_keys, eng)
        seen = [key in gen or key in pcs or key in eng or key in base for key in keys]
        stats["orphans"] += sum(not flag for flag in seen)
        stats["orphan_rows"] += int(not all(seen))
        stats["pubchem_and_engine2"] += sum(key in pcs and key in eng and key not in pool_keys and key not in train_keys for key in keys)
        stats["generated_in_pool"] += sum(key in gen and key in pool_keys for key in keys)
        core = is_core_adduct(adducts.get(mid, ()))
        made = make_probe_rows(values, classes, lib_max.get(mid, 0.0), core, score_key)
        stats["rows"] += 1
        stats["candidates"] += len(values)
        stats["fallback_candidates"] += sum(value in PLACEHOLDERS for value in values)     # R's own `CCO` fallback rows: never an answer
        for name, count in class_counts([classes]).items():
            stats["class_counts"][name] += count
        stats["bands"][lib_band(lib_max.get(mid, 0.0))] += 1
        stats["core_adduct_rows"] += int(core)
        for probe, masked in made.items():
            check = validate_probe_values(masked, score_key)
            probe_rows[probe].append((mid, ";".join(masked)))
            entry = stats["by_probe"][probe]
            entry["rows_kept"] += int(check["real"] > 0)
            entry["real"] += check["real"]
            entry["placeholders"] += check["placeholders"]
    for probe in PROBES:
        if [mid for mid, _ in probe_rows[probe]] != list(expected_ids):
            raise ValueError(f"{probe} output order mismatch")
    if sum(stats["class_counts"].values()) != stats["candidates"]:
        raise ValueError("class counts are not exhaustive")
    closure = sum(stats["by_probe"][probe]["real"] for probe in CLASS_PROBE)
    if closure != stats["candidates"] - stats["fallback_candidates"]:
        raise ValueError(f"P1+P2+P3+P4 real candidates {closure} != R's real candidates {stats['candidates'] - stats['fallback_candidates']}")
    return probe_rows, stats
