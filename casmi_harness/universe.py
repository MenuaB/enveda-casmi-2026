"""Structure universe: Arrow-backed columns, sorted mass array for 10 ppm windows, sorted byte-key index (no 94M-object pandas index)."""
from __future__ import annotations
import os
import numpy as np, pyarrow as pa, pyarrow.parquet as pq
from . import paths

COLS = ["key", "smiles", "formula", "mass", "n_frag", "charge", "first_cid", "n_cids", "pmid", "patent", "sid", "in_pubchem",
        "in_coconut_2026", "in_coconut_2022", "in_coconut_2021", "in_lotus_2022", "in_npatlas", "npatlas_year", "in_pubchemlite", "has_spectra", "n_spectra"]
_STR = {"key", "smiles", "formula"}

class _Lazy:
    """String column: supports arr[idx] (take) without materialising 94M Python strings."""
    def __init__(self, chunked): self.c = chunked
    def __getitem__(self, idx):
        idx = np.asarray(idx)
        if idx.ndim == 0: return self.c.take(pa.array([int(idx)]))[0].as_py()
        if len(idx) == 0: return np.array([], dtype=object)
        lo, hi = int(idx.min()), int(idx.max()) + 1
        if hi - lo <= 20_000_000:   # candidate windows are mass-contiguous: slice the span, then take locally (global take on 94M rows is ~15 s)
            w = self.c.slice(lo, hi - lo).combine_chunks()
            return np.array(w.take(pa.array(idx - lo)).to_pylist(), dtype=object)
        return np.array(self.c.take(pa.array(idx)).to_pylist(), dtype=object)
    def __len__(self): return len(self.c)

class _Col:
    def __init__(self, c, name): self.c, self.name = c, name
    def to_numpy(self, dtype=None):
        if self.name in _STR:
            if getattr(self, "_lazy", None) is None: self._lazy = _Lazy(self.c)
            return self._lazy
        if getattr(self, "_np", None) is None:      # convert once: a 94M-row Arrow->numpy copy per call made every ranker call slow
            a = self.c.to_numpy()
            if a.dtype == object: a = np.array([False if v is None else v for v in a])
            self._np = a
        return self._np if dtype is None else self._np.astype(dtype, copy=False)
    @property
    def is_monotonic_increasing(self): return bool(np.all(np.diff(self.to_numpy()) >= 0))

class ColumnStore:
    def __init__(self, tbl): self.tbl = tbl; self._cache = {}
    def __getitem__(self, name):
        if name not in self._cache: self._cache[name] = _Col(self.tbl.column(name), name)
        return self._cache[name]
    def __len__(self): return self.tbl.num_rows

class Universe:
    """Rows sorted by mass; multi-fragment eligibility is supplied by a regime view."""
    def __init__(self, path=None, columns=None):
        path = path or os.path.join(paths.UNIVERSE, "universe.parquet")
        self.path = path
        self.tbl = pq.read_table(path, columns=columns or COLS)
        for nm in ("smiles", "formula"):   # large_string: take() on >2 GB of strings overflows int32 offsets
            if nm in self.tbl.column_names:
                i = self.tbl.column_names.index(nm); self.tbl = self.tbl.set_column(i, nm, self.tbl.column(i).cast(pa.large_string()))
        self.df = ColumnStore(self.tbl)
        self.mass = self.tbl.column("mass").to_numpy()
        assert np.all(np.diff(self.mass) >= 0), "universe must be sorted by mass"
        import pyarrow.compute as pc
        kb = pc.cast(self.tbl.column("key").combine_chunks(), pa.binary(14))          # fixed-size 14 bytes, zero Python objects
        self.keys_b = np.frombuffer(kb.buffers()[1], dtype="S14", count=len(kb), offset=kb.offset * 14)
        cache = os.path.splitext(path)[0] + ".keyorder.npy"
        if os.path.exists(cache) and os.path.getmtime(cache) >= os.path.getmtime(path): self.order = np.load(cache)
        else:
            self.order = np.argsort(self.keys_b, kind="stable")
            try: np.save(cache, self.order)
            except OSError: pass
        self.sorted_keys = self.keys_b[self.order]
        self.single_fragment = self.tbl.column("n_frag").to_numpy() <= 1

    def __len__(self): return len(self.mass)

    def index_of(self, keys):
        """Row index per key (str or bytes); -1 for missing."""
        kb = np.array([k.encode() if isinstance(k, str) else k for k in keys], dtype="S14")
        pos = np.searchsorted(self.sorted_keys, kb); pos = np.minimum(pos, len(self.sorted_keys) - 1)
        ok = self.sorted_keys[pos] == kb
        return np.where(ok, self.order[pos], -1).astype(np.int64)

    def keys_of(self, idx):
        return np.array([k.decode() for k in self.keys_b[np.asarray(idx)]], dtype=object)

    def smiles_of(self, idx): return self.df["smiles"].to_numpy()[np.asarray(idx)]

    def window_idx(self, masses, ppm=10.0):
        out = []
        for m in masses:
            d = m * ppm * 1e-6
            lo, hi = np.searchsorted(self.mass, [m - d, m + d])
            out.append(np.arange(lo, hi))
        return np.unique(np.concatenate(out)) if out else np.array([], dtype=int)

    def candidates(self, masses, ppm=10.0, exclude_mask=None, has_spectra=None):
        idx = self.window_idx(masses, ppm)
        if has_spectra is None:
            raise ValueError("view-relative has_spectra mask is required")
        idx = idx[self.single_fragment[idx] | np.asarray(has_spectra, dtype=bool)[idx]]
        if exclude_mask is not None: idx = idx[~exclude_mask[idx]]
        return idx
