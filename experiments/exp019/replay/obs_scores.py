"""EXP019: aggregate the observation stage's PER-SPECTRUM forward-model scores into the molecule-level dicts the replay consumes.

The packaged runners score a candidate as the mean over the molecule's covered spectra of the entropy similarity between the predicted and the measured
spectrum (None-skipping). `obs_forward.py` runs them with one spectrum per item (`<molecule_id>|<spectrum_id>`), so any molecule-level score is the mean of
its per-spectrum values over whichever spectra a variant allows. All functions return {molecule_id: {smiles: float | None}}, the shape of ICE_SCORES / GL_SCORES.

  G1 (Mirror in the GL slot): mean of the Mirror's per-spectrum scores over the molecule's Mirror-covered spectra (the 8 trained adducts, both polarities).
  glacier                      : mean of frozen GLACIER's scores over its covered spectra (positive [M+H]+ / [M+Na]+).
  U1 (routing)                 : per (spectrum, candidate): GLACIER's score where it has one, else the Mirror's; then the mean over spectra.
  U1b (z-average)              : for a molecule with >= 1 GLACIER-covered spectrum, slot 1 = GLACIER mean over those spectra and slot 2 = the Mirror mean over the
                                 SAME spectra (the replay averages their z-scores inside same-formula groups); other molecules keep the G1 slot.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

GL_COVERED = ("[M+H]+", "[M+Na]+")


def load(path: Path) -> dict:
    d = json.loads(Path(path).read_text())
    return d["scores"] if "scores" in d else d


def spectra_index(te: pd.DataFrame) -> dict:
    """molecule_id -> list of (pid, adduct, mode) in test order."""
    out = defaultdict(list)
    for r in te.itertuples(index=False):
        out[str(r.molecule_id)].append((f"{r.molecule_id}|{r.spectrum_id}", r.adduct, r.ionization_mode))
    return dict(out)


def _mean_over(pids: list, *score_dicts) -> dict:
    """{smiles: mean over pids of the first non-None among score_dicts[k][pid][smiles]}; None when no spectrum scores the candidate."""
    acc, cnt, universe = defaultdict(float), defaultdict(int), {}
    for pid in pids:
        rows = [sd.get(pid) for sd in score_dicts]
        for row in rows:
            if row:
                universe.update(dict.fromkeys(row))
        for smi in {s for row in rows if row for s in row}:
            for row in rows:
                v = row.get(smi) if row else None
                if v is not None:
                    acc[smi] += float(v)
                    cnt[smi] += 1
                    break
    return {smi: (acc[smi] / cnt[smi] if cnt[smi] else None) for smi in universe}


def mean_scores(ps: dict, spectra: dict, adduct_filter=None) -> dict:
    out = {}
    for mid, rows in spectra.items():
        pids = [pid for pid, ad, mode in rows if pid in ps and (adduct_filter is None or ad in adduct_filter)]
        if pids:
            out[mid] = _mean_over(pids, ps)
    return out


def routed_scores(gl_ps: dict, mir_ps: dict, spectra: dict) -> dict:
    """U1: GLACIER where it scores, the Mirror where GLACIER is blind (spectrum not covered, or the candidate unscored)."""
    out = {}
    for mid, rows in spectra.items():
        pids = [pid for pid, _, _ in rows if pid in gl_ps or pid in mir_ps]
        if pids:
            out[mid] = _mean_over(pids, gl_ps, mir_ps)
    return out


def u1b_scores(gl_ps: dict, mir_ps: dict, spectra: dict) -> tuple[dict, dict]:
    """U1b: (slot-1 scores, slot-2 scores). Molecules with a GLACIER-covered spectrum: (GLACIER mean, Mirror mean) over those spectra; others: (Mirror mean, {})."""
    slot1, slot2 = {}, {}
    for mid, rows in spectra.items():
        gl_pids = [pid for pid, _, _ in rows if pid in gl_ps]
        if gl_pids:
            slot1[mid] = _mean_over(gl_pids, gl_ps)
            m = _mean_over([p for p in gl_pids if p in mir_ps], mir_ps)
            if m:
                slot2[mid] = m
        else:
            pids = [pid for pid, _, _ in rows if pid in mir_ps]
            if pids:
                slot1[mid] = _mean_over(pids, mir_ps)
    return slot1, slot2


def coverage(spectra: dict, gl_ps: dict, mir_ps: dict) -> dict:
    """Spectrum counts by who can score them (for the report's denominators)."""
    n = {"spectra": 0, "glacier": 0, "mirror": 0, "glacier_and_mirror": 0, "neither": 0}
    for rows in spectra.values():
        for pid, _, _ in rows:
            n["spectra"] += 1
            g, m = pid in gl_ps, pid in mir_ps
            n["glacier"] += g
            n["mirror"] += m
            n["glacier_and_mirror"] += g and m
            n["neither"] += (not g) and (not m)
    return n
