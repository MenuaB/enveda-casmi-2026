"""EXP019: score ranked lists on BENCH v1 with the official identity, per stratum and half, with paired bootstrap CIs.

Labels are read only here, never by a pipeline. Identity: stereo-strip -> RDKit 2026.03.3 tautomer canonical -> InChIKey14 (EXP018's per-molecule
reciprocal rank, reused). Every contrast is reported per stratum (LIB / POOL / PUBCHEM / ABSENT), per half (T = tune, C = confirm) and overall
within a stratum, always with n and two paired 95% CIs:
    * molecule-level percentile bootstrap (narrow),
    * scaffold-cluster bootstrap (wide; BENCH halves are scaffold-disjoint and analogue series share errors).
Decision rules fixed BEFORE any BENCH result exists (they are asymmetric on purpose, so that evidence needed to *change* the system is the
demanding kind and evidence of *harm* is the sensitive kind):
    harm(stratum)    = molecule-level CI upper bound < 0          (a candidate is "significantly worse")
    benefit(stratum) = scaffold-cluster CI lower bound > 0        (a candidate is "significantly better")
There is no pooled headline: class shares of the hidden set are unknown.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp018/replay"))
import evaluate as EV  # noqa: E402

D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
BENCH = D19 / "bench_v1"
CACHE = D19 / "cache/official_keys.pkl"
STRATA = ("LIB", "POOL", "PUBCHEM", "ABSENT")
HALVES = ("T", "C")
C_LEDGER = REPO / "experiments/exp019/manifests/c_ledger.jsonl"
SEED = 19


def load_labels(bench: Path = BENCH) -> pd.DataFrame:
    lab = pd.read_parquet(bench / "labels.parquet")
    st = pd.read_parquet(bench / "strata.parquet")
    return lab.merge(st, on="molecule_id", how="left", validate="one_to_one")


def key_cache() -> EV.KeyCache:
    return EV.KeyCache(CACHE)


def per_molecule_rr(lists: dict, labels: pd.DataFrame, kc: EV.KeyCache) -> pd.DataFrame:
    return EV.per_molecule_rr(lists, labels, kc)


def _cluster_ids(sub: pd.DataFrame) -> np.ndarray:
    scaf = sub.scaffold.fillna("")
    return scaf.where(scaf != "", "acyc:" + sub.molecule_id).to_numpy()


def contrast(a: pd.DataFrame, b: pd.DataFrame, labels: pd.DataFrame, halves: tuple = ("T",), subsets: dict | None = None, n: int = 10000,
             seed: int = SEED, candidate: str | None = None, purpose: str | None = None) -> pd.DataFrame:
    """Paired difference b - a per stratum x half. a, b: per_molecule_rr frames. `halves` picks the cells: ("T",) is free; any cell that touches half C
    (halves containing "C" or "all") needs `candidate` and `purpose` and is appended to the C ledger before the numbers are computed."""
    touches_c = any(h in ("C", "all") for h in halves)
    if touches_c:
        if not candidate or not purpose:
            raise PermissionError("a half-C read needs candidate= and purpose= (it is ledgered)")
        log_c_read(candidate, purpose, {"halves": list(halves)})
    m = labels.merge(a[["molecule_id", "rr"]].rename(columns={"rr": "rr_a"}), on="molecule_id").merge(
        b[["molecule_id", "rr"]].rename(columns={"rr": "rr_b"}), on="molecule_id")
    m["d"] = m.rr_b - m.rr_a
    rows = []

    def cell(stratum: str, half: str, sub: pd.DataFrame, tag: str = ""):
        if len(sub) == 0:
            rows.append(dict(stratum=stratum, half=half, subset=tag, n=0))
            return
        mol = EV.paired_bootstrap(sub.d.to_numpy(), None, n=n, seed=seed)
        clu = EV.paired_bootstrap(sub.d.to_numpy(), _cluster_ids(sub), n=n, seed=seed) if len(sub) > 1 else mol
        rows.append(dict(stratum=stratum, half=half, subset=tag, n=int(len(sub)), mrr_a=float(sub.rr_a.mean()), mrr_b=float(sub.rr_b.mean()),
                         diff=float(sub.d.mean()), lo_mol=mol["lo"], hi_mol=mol["hi"], lo_clu=clu["lo"], hi_clu=clu["hi"],
                         harm=bool(mol["hi"] < 0), benefit=bool(clu["lo"] > 0), top1_a=float((sub.rr_a == 1).mean()), top1_b=float((sub.rr_b == 1).mean()),
                         changed=int((sub.d != 0).sum())))

    for s in STRATA:
        g = m[m.stratum == s]
        for h in halves:
            cell(s, h, g if h == "all" else g[g.half == h])
        for name, mask in (subsets or {}).items():  # mask: bool Series indexed by molecule_id
            gg = g[g.molecule_id.isin(set(mask.index[mask.fillna(False).to_numpy()]))]
            for h in halves:
                cell(s, h, gg if h == "all" else gg[gg.half == h], tag=name)
    return pd.DataFrame(rows)


def mrr_by_cell(rr: pd.DataFrame, labels: pd.DataFrame, halves: tuple = ("T",), candidate: str | None = None, purpose: str | None = None) -> pd.DataFrame:
    if any(h in ("C", "all") for h in halves):
        if not candidate or not purpose:
            raise PermissionError("a half-C read needs candidate= and purpose= (it is ledgered)")
        log_c_read(candidate, purpose, {"halves": list(halves), "kind": "mrr"})
    m = labels.merge(rr[["molecule_id", "rr", "rank"]], on="molecule_id")
    rows = []
    for s in STRATA:
        g = m[m.stratum == s]
        for h in halves:
            gg = g if h == "all" else g[g.half == h]
            rows.append(dict(stratum=s, half=h, n=int(len(gg)), mrr=float(gg.rr.mean()) if len(gg) else float("nan"),
                             top1=float((gg.rr == 1).mean()) if len(gg) else float("nan"), in_top25=float(gg["rank"].notna().mean()) if len(gg) else float("nan")))
    return pd.DataFrame(rows)


def log_c_read(candidate: str, purpose: str, extra: dict | None = None) -> None:
    """Every read of half C is appended to manifests/c_ledger.jsonl BEFORE the numbers are computed. One acceptance read per candidate."""
    C_LEDGER.parent.mkdir(parents=True, exist_ok=True)
    rec = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "candidate": candidate, "purpose": purpose, **(extra or {})}
    with C_LEDGER.open("a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def c_reads(candidate: str, purpose: str) -> int:
    if not C_LEDGER.exists():
        return 0
    return sum(1 for line in C_LEDGER.read_text().splitlines() if (r := json.loads(line))["candidate"] == candidate and r["purpose"] == purpose)
