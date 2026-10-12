"""Per-spectrum eligibility flags shared by the structure finaliser and Dataset."""
from __future__ import annotations
import numpy as np, pandas as pd
from .adducts import TEST_LIKE, parse, normalise, neutral_from_mz, host_name

def spectrum_flags(meta: pd.DataFrame, n_peaks: np.ndarray):
    ad = meta["adduct"].map(normalise)
    alt = meta["adduct_alt"].fillna("")
    bad = meta["flag_adduct_bad"].to_numpy()
    rescued = bad & (alt != "").to_numpy()
    adduct = np.where(rescued, alt, ad).astype(object)
    parsed = np.array([isinstance(a, str) and parse(a) is not None for a in adduct])
    key_ok = meta["official_key"].notna().to_numpy()
    usable = key_ok & parsed & (~bad | rescued) & ~meta["flag_dup_conflict"].to_numpy()
    # harness v1.3: adduct matching is numeric against the host's ten adducts, and the stored in-source-fragment flag (set by v1.2's wrong
    # list) is waived for spectra whose ORIGINAL label is one of the ten ([M-2H2O+H]+, [M-H2O-H]-). `host` is the canonical host name.
    host = np.array([host_name(a) for a in adduct], dtype=object)
    host_orig = np.array([host_name(a) for a in ad], dtype=object)
    isf = meta["flag_isf"].to_numpy() & np.array([h is None for h in host_orig])
    query_ok = usable & np.array([h is not None for h in host]) & ~isf & (n_peaks >= 3)
    neutral = np.array([neutral_from_mz(mz, a) if u else np.nan for mz, a, u in zip(meta["precursor_mz"], adduct, usable)])
    return dict(adduct=adduct, rescued=rescued, usable=usable, query_ok=query_ok, neutral=neutral, host_adduct=host, flag_isf_v13=isf)
