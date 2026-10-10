#!/usr/bin/env python
"""Exact-match SID-count bias check for public-spectrum structures.

The global has_spectra field is used only as the exposure being audited.  It
is never fed to a ranker or candidate filter.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq

from casmi_harness import paths


DTYPE = np.dtype([("pmid", "<i8"), ("patent", "<i8")])


def numeric(batch, name):
    return pc.fill_null(batch.column(name), 0).to_numpy(zero_copy_only=False).astype(np.int64, copy=False)


def strata(pmid, patent):
    out = np.empty(len(pmid), dtype=DTYPE)
    out["pmid"], out["patent"] = pmid, patent
    return out


def quantiles(x):
    return {str(q): float(np.quantile(x, q)) for q in (0.0, 0.25, 0.5, 0.75, 0.9, 0.99, 1.0)}


def main():
    art = Path(os.environ["EXP016_ART"])
    pf = pq.ParquetFile(Path(paths.UNIVERSE) / "universe.parquet")
    exp_pmid, exp_patent, exp_sid = [], [], []
    total = exposed = 0
    columns = ["has_spectra", "pmid", "patent", "sid"]
    for batch in pf.iter_batches(batch_size=1_000_000, columns=columns):
        hs = pc.fill_null(batch.column("has_spectra"), False).to_numpy(zero_copy_only=False).astype(bool)
        total += len(hs); exposed += int(hs.sum())
        if hs.any():
            exp_pmid.append(numeric(batch, "pmid")[hs])
            exp_patent.append(numeric(batch, "patent")[hs])
            exp_sid.append(numeric(batch, "sid")[hs])
    ep = np.concatenate(exp_pmid); ea = np.concatenate(exp_patent); es = np.concatenate(exp_sid).astype(float)
    target = np.unique(strata(ep, ea))
    control_n = np.zeros(len(target), dtype=np.int64)
    control_sid = np.zeros(len(target), dtype=np.float64)
    control_log_sid = np.zeros(len(target), dtype=np.float64)
    for batch in pf.iter_batches(batch_size=1_000_000, columns=columns):
        hs = pc.fill_null(batch.column("has_spectra"), False).to_numpy(zero_copy_only=False).astype(bool)
        if hs.all():
            continue
        pmid, patent, sid = numeric(batch, "pmid")[~hs], numeric(batch, "patent")[~hs], numeric(batch, "sid")[~hs]
        key = strata(pmid, patent)
        pos = np.searchsorted(target, key)
        ok = pos < len(target)
        exact = np.zeros(len(pos), dtype=bool)
        exact[ok] = target[pos[ok]] == key[ok]
        pos, sid = pos[exact], sid[exact].astype(float)
        np.add.at(control_n, pos, 1)
        np.add.at(control_sid, pos, sid)
        np.add.at(control_log_sid, pos, np.log1p(sid))
    epos = np.searchsorted(target, strata(ep, ea))
    matched = control_n[epos] > 0
    counter_sid = control_sid[epos[matched]] / control_n[epos[matched]]
    counter_log = control_log_sid[epos[matched]] / control_n[epos[matched]]
    observed_sid = es[matched]
    observed_log = np.log1p(observed_sid)
    delta = observed_sid - counter_sid
    delta_log = observed_log - counter_log
    se_log = float(delta_log.std(ddof=1) / math.sqrt(len(delta_log)))
    receipt = {
        "method": "exact matching on integer PubChem PMID and patent counts; ATT over has_spectra=true structures",
        "universe_rows": total,
        "with_public_spectra": exposed,
        "without_public_spectra": total - exposed,
        "matched_with_spectra": int(matched.sum()),
        "unmatched_with_spectra": int((~matched).sum()),
        "matched_fraction": float(matched.mean()),
        "matched_strata": int((control_n > 0).sum()),
        "sid": {
            "with_spectra_mean": float(observed_sid.mean()),
            "matched_without_spectra_counterfactual_mean": float(counter_sid.mean()),
            "mean_difference": float(delta.mean()),
            "mean_ratio": float(observed_sid.mean() / counter_sid.mean()) if counter_sid.mean() else None,
            "with_spectra_quantiles": quantiles(observed_sid),
            "counterfactual_mean_quantiles": quantiles(counter_sid),
        },
        "log1p_sid": {
            "with_spectra_mean": float(observed_log.mean()),
            "matched_without_spectra_counterfactual_mean": float(counter_log.mean()),
            "mean_difference": float(delta_log.mean()),
            "mean_difference_normal_ci95": [float(delta_log.mean() - 1.96 * se_log),
                                             float(delta_log.mean() + 1.96 * se_log)],
        },
        "interpretation": "Positive differences indicate residual SID enrichment associated with public spectra after exact PMID/patent matching; this is diagnostic association, not a causal estimate.",
    }
    out = art / "manifests" / os.environ.get("SID_BIAS_MANIFEST", "sid_bias_correction.json")
    out.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == "__main__":
    main()
