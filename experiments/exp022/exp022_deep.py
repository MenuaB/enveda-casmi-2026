"""EXP022 deep probes on R: pure deep-order, row and validation helpers (embedded verbatim into the probe notebooks).

Every deep order excludes R's final 25 (by the official identity: stereo stripped, tautomer canonical, InChIKey14), so a probe built from it
earns only credit that R does not already earn: the official metric gives a molecule 1/p for the first correct guess at position p, and a
molecule whose answer is in R's top 25 can never be credited by a deep row.

Deep orders per molecule (identities are official keys; a candidate whose key cannot be computed is dropped):
  CAT  engine-1 pool candidates (pid >= 0) in ranker-score order, fused with engine 2's blend order (top 100 identities) by R's reciprocal-rank
       fusion constants (weight 1 / (KRR + rank) for engine 1, ALPHA / (KRR + rank) for engine 2, ranks counted over distinct identities);
       generated keys, PubChem-only keys and R's final 25 removed.
  GEN  engine-1 generated candidates (pid < 0) in ranker-score order, keys in the engine-1 pool removed, R's final 25 removed.
  PC   the PubChem channel's own order (z(f.z) + popularity) walked past its 25 to DEPTH distinct non-pool identities, R's final 25 removed.
Probe rows (slots 1-25): D1 CAT 1-25, D2 CAT 26-50, D3 GEN 1-25, D4 PC 1-25, D5 = D1 for lib_max < .7 and the placeholder elsewhere.
An empty row is the single placeholder `C` (methane, 16 Da; hidden neutral masses start at 157 Da), which can never be an answer.
"""

import numpy as np

PLACEHOLDER = "C"
PROBES = ("D1", "D2", "D3", "D4", "D5")
PROBE_NAMES = {"D1": "CAT-A", "D2": "CAT-B", "D3": "GEN", "D4": "PC", "D5": "CAT-A-WEAK"}
ALPHA, KRR = 0.6, 3.0            # R's final-fusion constants (cell 22: ALPHA, KRR)
E2_TOP = 100                     # engine 2's list extended to its top 100 identities
DEPTH = 100                      # deep orders are kept to 100 identities
WEAK_LIB = 0.7                   # the weak band: lib_max < .7
SLOTS = 25


def keyed(values, key_of, limit=None):
    """[(smiles, key)] in order, first occurrence of each key, unkeyable values dropped."""
    out, seen = [], set()
    for value in values:
        key = key_of.get(value)
        if key is None or key in seen:
            continue
        seen.add(key)
        out.append((value, key))
        if limit is not None and len(out) >= limit:
            break
    return out


def rrf_fuse(first, second, alpha=ALPHA, offset=KRR):
    """R's metric_fusion arithmetic on two keyed lists: weight / (offset + rank); ties keep first-seen order (engine 1 before engine 2)."""
    scores, representative = {}, {}
    for items, weight in ((first, 1.0), (second, alpha)):
        for rank, (value, key) in enumerate(items, 1):
            scores[key] = scores.get(key, 0.0) + weight / (offset + rank)
            representative.setdefault(key, value)
    order = sorted(scores, key=lambda key: -scores[key])
    return [(representative[key], key) for key in order], [scores[key] for key in order]


def pc_walk(values, key_of, pool_keys, depth=DEPTH):
    """The PubChem channel's own walk (probe_one): skip unkeyable and repeated keys, skip pool keys, stop at `depth` listed identities."""
    out, seen = [], set()
    for value in values:
        key = key_of.get(value)
        if key is None or key in seen:
            continue
        seen.add(key)
        if key in pool_keys:
            continue
        out.append((value, key))
        if len(out) >= depth:
            break
    return out


def pc_channel_order(s0_fz, pop_at_idx, pop_lam):
    """Indices into the S0 arrays in the channel's order: z-scored f.z plus pop_lam * popularity, stable descending (v17 patch arithmetic)."""
    fz = np.asarray(s0_fz, np.float64)
    zf = (fz - fz.mean()) / (fz.std() + 1e-9)
    score = zf + pop_lam * pop_at_idx
    return np.argsort(-score, kind="stable")


def deep_orders(r_keys, e1_pool, e2, gen, pc, pool_keys, depth=DEPTH, e2_top=E2_TOP):
    """The three deep orders of one molecule.

    r_keys    official keys of R's final row (None entries ignored)
    e1_pool   keyed engine-1 pool list (ranker order); e2: keyed engine-2 list (blend order); gen: keyed engine-1 generated list (ranker order)
    pc        keyed PubChem deep list (already non-pool, channel order)
    """
    exclude = {key for key in r_keys if key}
    gen_keys = {key for _, key in gen if key not in pool_keys}
    e2 = e2[:e2_top]
    e2_keys = {key for _, key in e2}
    pc_only = {key for _, key in pc if key not in pool_keys and key not in e2_keys}
    fused, _ = rrf_fuse(e1_pool, e2)
    removed = {"generated": 0, "pubchem_only": 0, "in_r25": 0}
    cat = []
    for value, key in fused:
        if key in exclude:
            removed["in_r25"] += 1
        elif key in gen_keys:
            removed["generated"] += 1
        elif key in pc_only:
            removed["pubchem_only"] += 1
        else:
            cat.append((value, key))
    gen_deep = [(v, k) for v, k in gen if k not in pool_keys and k not in exclude]
    pc_deep = [(v, k) for v, k in pc if k not in exclude]
    return {"CAT": cat[:depth], "GEN": gen_deep[:depth], "PC": pc_deep[:depth], "removed": removed, "fused_len": len(fused)}


def probe_rows(orders, lib_max):
    """D1-D5 rows (lists of SMILES) of one molecule from its deep orders."""
    cat = [v for v, _ in orders["CAT"]]
    rows = {"D1": cat[:SLOTS], "D2": cat[SLOTS:2 * SLOTS], "D3": [v for v, _ in orders["GEN"]][:SLOTS],
            "D4": [v for v, _ in orders["PC"]][:SLOTS], "D5": cat[:SLOTS] if float(lib_max) < WEAK_LIB else []}
    return {probe: (row if row else [PLACEHOLDER]) for probe, row in rows.items()}


def validate_row(values, key_of, r_keys):
    """1-25 guesses, every guess keyed, distinct identities, none of R's final 25; the placeholder only as a whole row."""
    if not 1 <= len(values) <= SLOTS:
        raise ValueError(f"invalid guess count {len(values)}")
    if values == [PLACEHOLDER]:
        return 0
    if PLACEHOLDER in values:
        raise ValueError("placeholder inside a real row")
    keys = [key_of.get(value) for value in values]
    if any(key is None for key in keys):
        raise ValueError("unkeyed guess in a deep row")
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate identity in a deep row")
    if set(keys) & {key for key in r_keys if key}:
        raise ValueError("deep row repeats one of R's final 25")
    return len(values)


def build_deep(r_rows, expected_ids, key_of, e1, e2_raw, pc_raw, pool_keys, lib_max, depth=DEPTH):
    """All deep orders and probe rows.

    r_rows     molecule_id -> R's final SMILES list (submission_R.csv)
    key_of     SMILES -> official key (None if unkeyable) for every SMILES below
    e1         molecule_id -> {"pool": [SMILES in ranker order], "gen": [...]}
    e2_raw     molecule_id -> [SMILES in engine 2's blend order]
    pc_raw     molecule_id -> [SMILES in the PubChem channel's order, pool members included]
    lib_max    molecule_id -> float
    Returns (deep, rows, stats): deep[mid] = {"R": keys, "CAT"/"GEN"/"PC": [[smiles, key], ...], "lib_max": x}; rows[P] = [(mid, 'a;b'), ...].
    """
    rows = {probe: [] for probe in PROBES}
    deep = {}
    stats = {"molecules": 0, "weak_band": 0, "r_unkeyed": 0, "removed": {"generated": 0, "pubchem_only": 0, "in_r25": 0},
             "lengths": {name: {"0": 0, "1-24": 0, "25-49": 0, "50-99": 0, "100": 0} for name in ("CAT", "GEN", "PC")},
             "by_probe": {probe: {"rows_real": 0, "guesses": 0, "placeholder_rows": 0} for probe in PROBES}, "e1_missing": 0, "e2_missing": 0, "pc_missing": 0}
    for mid in expected_ids:
        r_values = [value for value in r_rows[mid] if value]
        r_keys = [key_of.get(value) for value in r_values]
        stats["r_unkeyed"] += sum(key is None for key in r_keys)
        source = e1.get(mid)
        stats["e1_missing"] += int(source is None)
        stats["e2_missing"] += int(mid not in e2_raw)
        stats["pc_missing"] += int(mid not in pc_raw)
        source = source or {"pool": [], "gen": []}
        orders = deep_orders(r_keys, keyed(source["pool"], key_of), keyed(e2_raw.get(mid, []), key_of, E2_TOP), keyed(source["gen"], key_of),
                             pc_walk(pc_raw.get(mid, []), key_of, pool_keys, depth), pool_keys, depth)
        for name, count in orders["removed"].items():
            stats["removed"][name] += count
        lib = float(lib_max.get(mid, 0.0))
        stats["molecules"] += 1
        stats["weak_band"] += int(lib < WEAK_LIB)
        for name in ("CAT", "GEN", "PC"):
            n = len(orders[name])
            bucket = "0" if n == 0 else "1-24" if n < 25 else "25-49" if n < 50 else "50-99" if n < 100 else "100"
            stats["lengths"][name][bucket] += 1
        deep[mid] = {"R": r_keys, "CAT": [list(x) for x in orders["CAT"]], "GEN": [list(x) for x in orders["GEN"]], "PC": [list(x) for x in orders["PC"]], "lib_max": lib}
        made = probe_rows(orders, lib)
        for probe, values in made.items():
            n = validate_row(values, key_of, r_keys)
            rows[probe].append((mid, ";".join(values)))
            entry = stats["by_probe"][probe]
            entry["rows_real"] += int(n > 0)
            entry["guesses"] += n
            entry["placeholder_rows"] += int(n == 0)
    for probe in PROBES:
        if [mid for mid, _ in rows[probe]] != list(expected_ids):
            raise ValueError(f"{probe} output order mismatch")
    d1 = dict(rows["D1"])
    for mid, value in rows["D5"]:
        if value != (d1[mid] if deep[mid]["lib_max"] < WEAK_LIB else PLACEHOLDER):
            raise ValueError("D5 is not D1 restricted to the weak band")
    return deep, rows, stats
