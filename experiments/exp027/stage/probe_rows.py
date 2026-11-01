"""EXP027 Part P row writers (pure Python; embedded in the probe notebooks' cells and unit-tested in tests/test_probe_rows.py).

    mirror_scorable(adducts_by_mol)                          -> sorted molecule ids with >= 1 Mirror-scorable spectrum (P-CAT-FWD's molecule set)
    numeric_inconsistent(nm_by_mol, ppm)                     -> molecule ids whose neutral masses disagree with their median (receipt information only)
    top1_row(a0_smiles, key_fn)                              -> A0's rank 1 + up to 24 non-colliding fillers
    catfwd_row(a0_smiles, stage_smiles, key_fn)              -> first 25 stage structures whose key is not among A0's 25 keys, padded with fillers; ['C'] when none
    apply_probe(frame, probe, stage_lists, key_fn)           -> (new frame, report); probe in TOP1 | CATFWD

Probes never keep A0's rows outside their definition: P-TOP1 keeps rank 1 only, P-CAT-FWD keeps none. A molecule without a stage entry becomes the single placeholder `C`.
"""
from __future__ import annotations

FILLERS = (       # EXP021 placeholders (experiments/exp021/exp021_probe.py): all under 143 Da, the hidden set's lowest neutral mass is 157 Da
    "C", "CC", "CCC", "CCCC", "CCCCC", "CCCCCC", "CCCCCCC", "CCCCCCCC",
    "CCCCCCCCC", "CCCCCCCCCC", "O", "N", "CO", "CN", "CCO", "CCN", "OCCO",
    "CC(C)C", "CC(C)O", "C=C", "C#C", "CC=O", "OC=O", "NC=O",
)
PLACEHOLDER = FILLERS[0]
MIRROR_ADDUCTS = frozenset({"[M+Cl]-", "[M+H]+", "[M+K]+", "[M+NH4]+", "[M+Na]+", "[M-H2O+H]+", "[M-H]-", "[M]+"})
CAP = 25


def mirror_scorable(adducts_by_mol: dict) -> list:
    return sorted(str(m) for m, ad in adducts_by_mol.items() if MIRROR_ADDUCTS & set(ad))


def numeric_inconsistent(nm_by_mol: dict, ppm: float = 10.0) -> list:
    bad = []
    for m, vals in nm_by_mol.items():
        nms = sorted(x for x in vals if x == x)
        med = nms[len(nms) // 2] if nms else None
        if med is None or any(abs(x - med) / med * 1e6 > ppm for x in nms):
            bad.append(str(m))
    return sorted(bad)


def _key(key_fn, s: str) -> str:
    return key_fn(s) or ("smi:" + s)


_FILLER_KEYS: dict = {}       # official keys of the 24 fillers per key function (score_key is ~17 ms per SMILES)


def _filler_key(key_fn, f: str) -> str:
    k = _FILLER_KEYS.get((key_fn, f))
    if k is None:
        k = _FILLER_KEYS[(key_fn, f)] = _key(key_fn, f)
    return k


def _fillers(reserved: set, key_fn, n: int) -> list:
    out, seen = [], set(reserved)
    for f in FILLERS:
        if len(out) >= n:
            break
        k = _filler_key(key_fn, f)
        if k not in seen:
            seen.add(k)
            out.append(f)
    return out


def top1_row(a0_smiles: list, key_fn) -> list:
    a0 = [s for s in a0_smiles if s]
    if not a0:
        return [PLACEHOLDER]
    return [a0[0]] + _fillers({_key(key_fn, a0[0])}, key_fn, CAP - 1)


def catfwd_row(a0_smiles: list, stage_smiles: list, key_fn) -> list:
    a0_keys = {_key(key_fn, s) for s in a0_smiles[:CAP] if s}
    out, seen = [], set(a0_keys)
    for s in stage_smiles:
        if len(out) >= CAP:
            break
        k = _key(key_fn, s)
        if k in seen:
            continue
        seen.add(k)
        out.append(s)
    if not out:
        return [PLACEHOLDER]
    if len(out) < CAP:
        out += _fillers({_key(key_fn, s) for s in out}, key_fn, CAP - len(out))
    return out


def apply_probe(frame, probe: str, stage_lists: dict, key_fn):
    assert probe in ("TOP1", "CATFWD"), probe
    rows = []
    rep = dict(probe=probe, molecules=int(len(frame)), rows_with_real=0, rows_placeholder_only=0, no_stage_entry=0, rows_25_new=0, rows_fewer_new=0, rows_no_new=0,
               a0_keys_in_output=0)
    for m, s in zip(frame.molecule_id.astype(str), frame.smiles.astype(str)):
        a0 = [x for x in s.split(";") if x]
        if probe == "TOP1":
            row = top1_row(a0, key_fn)
            rep["rows_with_real"] += int(row != [PLACEHOLDER])
        else:
            ent = stage_lists.get(m)
            if not ent or not ent.get("smiles"):
                rep["no_stage_entry"] += 1
                row = [PLACEHOLDER]
            else:
                row = catfwd_row(a0, ent["smiles"], key_fn)
                n_real = sum(1 for x in row if x not in FILLERS)
                rep["rows_25_new"] += int(n_real >= CAP)
                rep["rows_fewer_new"] += int(0 < n_real < CAP)
                rep["rows_no_new"] += int(n_real == 0)
                rep["rows_with_real"] += int(n_real > 0)
            a0_keys = {_key(key_fn, x) for x in a0[:CAP]}
            rep["a0_keys_in_output"] += sum(1 for x in row if x not in FILLERS and _key(key_fn, x) in a0_keys)
        if row == [PLACEHOLDER]:
            rep["rows_placeholder_only"] += 1
        rows.append(";".join(row))
    out = frame.copy()
    out["smiles"] = rows
    return out, rep
