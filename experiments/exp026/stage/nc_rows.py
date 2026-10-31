"""EXP026 Part A4 row writer (pure Python; embedded in the notebook's NC cell and unit-tested in tests/test_nc_rows.py).

    nc_molecules(adducts_by_mol, nm_by_mol)   -> (nc_mids, failed_numeric)   A1: no [M+H]+ and no [M-H]- spectrum; neutral masses within 10 ppm of their median
    new_row(a0_smiles, nc_smiles, key_fn)      -> list of <= 25 distinct structures (20 NC order, A0's top 5, then A0's ranks 6+)
    apply_arm(frame, nc_lists, nc_mids, key_fn, arm, placeholder) -> (new frame, report)

Arms: FULL (NC molecules get NC rows, every other row byte-unchanged), PROBE_A0 (NC molecules keep A0's row, every other row = placeholder), PROBE_NC (NC molecules get NC rows, every other row = placeholder).
A NC molecule with no stage entry keeps A0's row in every arm (fail open) and is counted.
"""
from __future__ import annotations

import hashlib

CORE = ("[M+H]+", "[M-H]-")
K_NC, KEEP_A0, CAP = 20, 5, 25


def nc_molecules(adducts_by_mol: dict, nm_by_mol: dict, ppm: float = 10.0):
    nc, bad = [], []
    for m, ad in adducts_by_mol.items():
        if any(a in ad for a in CORE):
            continue
        nms = sorted(x for x in nm_by_mol.get(m, []) if x == x)
        med = nms[len(nms) // 2] if nms else None
        if med is None or any(abs(x - med) / med * 1e6 > ppm for x in nms):
            bad.append(m)
        else:
            nc.append(m)
    return sorted(nc), sorted(bad)


def new_row(a0_smiles: list, nc_smiles: list, key_fn, k_nc: int = K_NC, keep: int = KEEP_A0, cap: int = CAP) -> list:
    out, seen = [], set()

    def add(s: str) -> bool:
        k = key_fn(s) or ("smi:" + s)
        if k in seen:
            return False
        seen.add(k)
        out.append(s)
        return True

    n = 0
    for s in nc_smiles:
        if n >= k_nc or len(out) >= cap:
            break
        if add(s):
            n += 1
    for s in a0_smiles[:keep]:
        if len(out) < cap:
            add(s)
    for s in a0_smiles[keep:]:
        if len(out) >= cap:
            break
        add(s)
    return out


def apply_arm(frame, nc_lists: dict, nc_mids: list, key_fn, arm: str, placeholder: str = "C"):
    assert arm in ("FULL", "PROBE_A0", "PROBE_NC"), arm
    nc = set(nc_mids)
    rows, report = [], dict(arm=arm, molecules=int(len(frame)), nc_molecules=len(nc), replaced=0, fallback_no_entry=0, masked=0, kept_a0=0, unchanged=0)
    base_hash = hashlib.sha256()
    for m, s in zip(frame.molecule_id.astype(str), frame.smiles.astype(str)):
        if m not in nc:
            if arm == "FULL":
                rows.append(s); report["unchanged"] += 1
                base_hash.update(f"{m}\t{s}\n".encode())
            else:
                rows.append(placeholder); report["masked"] += 1
            continue
        a0 = [x for x in s.split(";") if x]
        ent = nc_lists.get(m)
        if arm == "PROBE_A0" or not ent or not ent.get("smiles"):
            rows.append(";".join(a0))
            if arm != "PROBE_A0":
                report["fallback_no_entry"] += 1
            report["kept_a0"] += 1
            continue
        rows.append(";".join(new_row(a0, ent["smiles"], key_fn)))
        report["replaced"] += 1
    out = frame.copy()
    out["smiles"] = rows
    report["non_nc_rows_sha256"] = base_hash.hexdigest() if arm == "FULL" else None
    return out, report
