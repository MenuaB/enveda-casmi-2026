"""EXP023 Part D: how generated candidates enter R's lists (pure functions, embedded into the notebook, unit-tested).

I-TAIL  R's slots 1-15 stay; generated candidates take slots 16-25 (R's old 16-25 fill any slots the generator leaves empty).
I-GATE  on detector-selected molecules the best generated candidate goes to slot 2 (slot 1 when `promote`), the next three to slots 3-5 and the rest to slots 16-25; R's other candidates keep their
        order after them. Elsewhere I-TAIL. A generated candidate never repeats one of R's own (identity key) and a list never exceeds 25 or repeats an identity.
DISP    (displacement probe) R's full list on detector-selected molecules, the placeholder `C` elsewhere: its score is the credit R earns there, the most an insertion could displace.
All functions take SMILES lists and a `keyof(smiles)` identity function (the notebook's official identity).
"""
from __future__ import annotations

PLACEHOLDER = "C"
SLOTS = 25


def _dedupe(items, keyof, limit=SLOTS):
    out, seen = [], set()
    for s in items:
        k = keyof(s) or s
        if k in seen:
            continue
        seen.add(k)
        out.append(s)
        if len(out) >= limit:
            break
    return out


def novel_only(gen, r_rows, keyof):
    """Generated candidates whose identity is not among R's rows (the stage already excludes R's lists; this is the last check, with the notebook's own identity)."""
    rk = {keyof(s) or s for s in r_rows}
    return [g for g in _dedupe(gen, keyof, limit=10_000) if (keyof(g) or g) not in rk]


def merge_tail(r_rows, gen, keyof):
    r_rows = [s for s in r_rows if s and s != PLACEHOLDER]
    g = novel_only(gen, r_rows, keyof)
    head = r_rows[:15]
    tail = g[:10]
    rest = r_rows[15:]
    return _dedupe(head + tail + rest, keyof)


def merge_gate(r_rows, gen, keyof, selected: bool, promote: bool = False):
    r_rows = [s for s in r_rows if s and s != PLACEHOLDER]
    if not selected:
        return merge_tail(r_rows, gen, keyof)
    g = novel_only(gen, r_rows, keyof)
    if not g or not r_rows:
        return merge_tail(r_rows, gen, keyof)
    top = [g[0], r_rows[0]] if promote else [r_rows[0], g[0]]
    ordered = top + g[1:4] + r_rows[1:]
    first15 = _dedupe(ordered, keyof, 15)
    used = {keyof(s) or s for s in first15}
    tail_gen = [x for x in g[4:] if (keyof(x) or x) not in used][:10]
    leftover = [x for x in ordered if (keyof(x) or x) not in used and x not in tail_gen]
    return _dedupe(first15 + tail_gen + leftover, keyof)


def displacement_rows(r_rows, selected: bool):
    r_rows = [s for s in r_rows if s and s != PLACEHOLDER]
    return list(r_rows[:SLOTS]) if selected and r_rows else [PLACEHOLDER]
