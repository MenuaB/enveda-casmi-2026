"""Plain data types passed to rankers. A Query never carries its truth."""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np

@dataclass
class Query:
    qid: str                       # opaque id (no structure information)
    mz: list                       # per spectrum: np.ndarray of peak m/z (cleaned, sorted)
    inten: list                    # per spectrum: np.ndarray of intensities (max-normalised)
    precursor_mz: np.ndarray
    adduct: list                   # per spectrum: adduct label (rescued if mislabelled)
    polarity: np.ndarray           # +1 / -1
    ce_ev: np.ndarray              # mean collision energy (NaN if unknown)
    instrument: list               # instrument class
    neutral_mass: np.ndarray       # per spectrum neutral mass implied by precursor + adduct
    source: list = field(default_factory=list)   # ingest library of each spectrum (metadata a deployed model would not have; do not train on)
    @property
    def n(self): return len(self.mz)

@dataclass
class Candidates:
    idx: np.ndarray                # universe row indices
    keys: np.ndarray               # official keys (unique)
    U: object                      # Universe (rankers read features from U.df.iloc[idx])
    def __len__(self): return len(self.idx)
    def feature(self, col): return self.U.df[col].to_numpy()[self.idx]
