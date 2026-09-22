"""Exact mass-indexed reference retrieval for the shared EXP003 path."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np

from casmi_exp002.reference import ReferenceLibrary, load_reference_library
from casmi_exp002.spectral import entropy_search


@dataclass(frozen=True)
class IndexedReferenceLibrary:
    base: ReferenceLibrary
    mass_order: np.ndarray
    sorted_masses: np.ndarray
    source_codes: np.ndarray
    content_codes: np.ndarray
    source_to_code: dict[str, int]
    content_to_code: dict[str, int]
    identity_to_code: dict[str, int]

    @classmethod
    def load(cls, *, train_path: Path, row_metadata_path: Path) -> "IndexedReferenceLibrary":
        base = load_reference_library(train_path=train_path, row_metadata_path=row_metadata_path)
        return cls.from_base(base)

    @classmethod
    def from_base(cls, base: ReferenceLibrary) -> "IndexedReferenceLibrary":
        finite = np.flatnonzero(np.isfinite(base.masses))
        order = finite[np.argsort(base.masses[finite], kind="mergesort")]
        sources, source_codes = np.unique(base.sources.astype(str), return_inverse=True)
        contents, content_codes = np.unique(base.content_hashes.astype(str), return_inverse=True)
        identities = base.unique_identities
        if identities is None or base.identity_codes is None:
            identities, identity_codes = np.unique(base.identities.astype(str), return_inverse=True)
        else:
            identity_codes = base.identity_codes
        return cls(base=base, mass_order=order, sorted_masses=base.masses[order],
                   source_codes=np.asarray(source_codes, dtype=np.int32), content_codes=np.asarray(content_codes, dtype=np.int32),
                   source_to_code={str(value): index for index, value in enumerate(sources)},
                   content_to_code={str(value): index for index, value in enumerate(contents)},
                   identity_to_code={str(value): index for index, value in enumerate(identities)})

    def eligible_rows(self, *, target_mass: float, window_da: float, query_source: str,
                      excluded_identities: set[str], excluded_content: set[str]) -> np.ndarray:
        lo = int(np.searchsorted(self.sorted_masses, target_mass - window_da, side="left"))
        hi = int(np.searchsorted(self.sorted_masses, target_mass + window_da, side="right"))
        rows = self.mass_order[lo:hi]
        source_code = self.source_to_code.get(str(query_source))
        keep = np.ones(len(rows), dtype=bool) if source_code is None else self.source_codes[rows] != source_code
        if excluded_identities:
            codes = [self.identity_to_code[value] for value in excluded_identities if value in self.identity_to_code]
            if codes:
                keep &= ~np.isin(self.base.identity_codes[rows], np.asarray(codes, dtype=np.int32), assume_unique=False)
        if excluded_content:
            codes = [self.content_to_code[value] for value in excluded_content if value in self.content_to_code]
            if codes:
                keep &= ~np.isin(self.content_codes[rows], np.asarray(codes, dtype=np.int32), assume_unique=False)
        return rows[keep]

    def direct_scores(self, *, target_mass: float, query_spectra: Iterable[tuple[object, object]],
                      query_source: str, excluded_identities: set[str], excluded_content: set[str],
                      tolerance_ppm: float = 10.0) -> dict[str, float]:
        rows = self.eligible_rows(target_mass=target_mass, window_da=target_mass * tolerance_ppm / 1e6,
                                  query_source=query_source, excluded_identities=excluded_identities,
                                  excluded_content=excluded_content)
        scores: dict[str, float] = {}
        for mz, intensity in query_spectra:
            values = entropy_search(np.asarray(mz, np.float32), np.asarray(intensity, np.float32), rows,
                                    self.base.offsets, self.base.mz, self.base.intensity,
                                    clean_offsets=self.base.clean_offsets, clean_mz=self.base.clean_mz,
                                    clean_p=self.base.clean_intensity)
            for row, value in zip(rows, values, strict=True):
                identity = str(self.base.identities[row])
                scores[identity] = max(scores.get(identity, 0.0), float(value))
        return scores

    def analogue_scores(self, *, target_mass: float, query_spectra: Iterable[tuple[object, object]],
                        query_source: str, excluded_identities: set[str], excluded_content: set[str],
                        window_da: float = 200.0, neighbours: int = 80) -> list[tuple[str, float]]:
        rows = self.eligible_rows(target_mass=target_mass, window_da=window_da, query_source=query_source,
                                  excluded_identities=excluded_identities, excluded_content=excluded_content)
        if not len(rows):
            return []
        unique = self.base.unique_identities
        codes = self.base.identity_codes
        if unique is None or codes is None:
            unique, codes = np.unique(self.base.identities, return_inverse=True)
        row_codes = codes[rows]
        widths = self.base.offsets[rows + 1] - self.base.offsets[rows]
        ordered = np.lexsort((rows, -widths, row_codes))
        sorted_rows, sorted_codes = rows[ordered], row_codes[ordered]
        keep = np.r_[True, sorted_codes[1:] != sorted_codes[:-1]]
        representatives, representative_ids = sorted_rows[keep], unique[sorted_codes[keep]]
        shifts = target_mass - self.base.masses[representatives]
        best = np.zeros(len(representatives), np.float32)
        for mz, intensity in query_spectra:
            best = np.maximum(best, entropy_search(np.asarray(mz, np.float32), np.asarray(intensity, np.float32),
                                                    representatives, self.base.offsets, self.base.mz,
                                                    self.base.intensity, shifts,
                                                    clean_offsets=self.base.clean_offsets,
                                                    clean_mz=self.base.clean_mz,
                                                    clean_p=self.base.clean_intensity))
        values = [(str(identity), float(score)) for identity, score in zip(representative_ids, best, strict=True)]
        return sorted(values, key=lambda item: (-item[1], item[0]))[:neighbours]


@dataclass(frozen=True)
class SlowReferenceLibrary:
    """Output-equivalent full-scan control for the indexed implementation."""
    base: ReferenceLibrary

    def _allowed(self, *, query_source: str, excluded_identities: set[str], excluded_content: set[str]) -> np.ndarray:
        return self.base.allowed(excluded_identities=excluded_identities, query_source=query_source,
                                 excluded_content=excluded_content, allow_other_identity_sources=True)

    def direct_scores(self, *, target_mass: float, query_spectra: Iterable[tuple[object, object]],
                      query_source: str, excluded_identities: set[str], excluded_content: set[str],
                      tolerance_ppm: float = 10.0) -> dict[str, float]:
        return self.base.direct_scores(target_mass=target_mass, query_spectra=query_spectra,
            allowed_rows=self._allowed(query_source=query_source, excluded_identities=excluded_identities,
                                       excluded_content=excluded_content), tolerance_ppm=tolerance_ppm)

    def analogue_scores(self, *, target_mass: float, query_spectra: Iterable[tuple[object, object]],
                        query_source: str, excluded_identities: set[str], excluded_content: set[str],
                        window_da: float = 200.0, neighbours: int = 80) -> list[tuple[str, float]]:
        return self.base.analogue_scores(target_mass=target_mass, query_spectra=query_spectra,
            allowed_rows=self._allowed(query_source=query_source, excluded_identities=excluded_identities,
                                       excluded_content=excluded_content), window_da=window_da, neighbours=neighbours)
