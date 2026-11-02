"""EXP027 Part F: row-level comparison of a MW2 / MW20 local run with A0's run on the same input (no labels are read; counts only).

    analyze_rows.py --run RUN_DIR --a0 A0_RUN_DIR --test test.parquet [--out out.json]

Reports, at the final file (`submission.csv`) and at the frozen pipeline's own output (`submission_baseline0465.csv`, = E006 + E2R2, before the neural / consensus / fragment layers):
rows, byte-identical rows, changed rows, rank-1 changes, membership (set) changes; split by molecules with a real [M+H]+ spectrum (must be untouched) and without; the overlay's Mirror
row counts (`experiment_audit_factorial.csv`), the Mirror stage's receipt block and the output sizes / hashes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rows(path: Path) -> dict[str, list[str]]:
    f = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {m: s.split(";") for m, s in zip(f.molecule_id, f.smiles)}


def compare(a: dict, b: dict, has_h: set[str]) -> dict:
    assert list(a) == list(b), "row order / ids differ"
    out = {}
    for label, group in (("all", set(a)), ("has_real_H", has_h), ("no_real_H", set(a) - has_h)):
        ids = [m for m in a if m in group]
        ch = [m for m in ids if a[m] != b[m]]
        out[label] = dict(rows=len(ids), identical=len(ids) - len(ch), changed=len(ch), rank1_changed=sum(a[m][:1] != b[m][:1] for m in ch),
                          membership_changed=sum(set(a[m]) != set(b[m]) for m in ch), order_only_changed=sum(set(a[m]) == set(b[m]) for m in ch),
                          replaced_candidates_mean=round(sum(len(set(b[m]) - set(a[m])) for m in ch) / max(1, len(ch)), 3),
                          lengths_changed=sum(len(a[m]) != len(b[m]) for m in ids))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--a0", type=Path, required=True)
    ap.add_argument("--test", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    te = pd.read_parquet(a.test, columns=["molecule_id", "adduct"])
    adducts = {str(m): set(map(str, g.adduct)) for m, g in te.groupby("molecule_id")}
    has_h = {m for m, s in adducts.items() if "[M+H]+" in s}
    res = dict(run=str(a.run), a0=str(a.a0), molecules=len(adducts), with_real_H=len(has_h), without_real_H=len(adducts) - len(has_h))
    for name in ("submission.csv", "submission_baseline0465.csv"):
        res[name] = dict(sha256_run=sha(a.run / name), sha256_a0=sha(a.a0 / name), bytes_run=(a.run / name).stat().st_size, bytes_a0=(a.a0 / name).stat().st_size,
                         byte_identical=sha(a.run / name) == sha(a.a0 / name), **compare(rows(a.a0 / name), rows(a.run / name), has_h))
    audit = pd.read_csv(a.run / "experiment_audit_factorial.csv")
    audit_a0 = pd.read_csv(a.a0 / "experiment_audit_factorial.csv")
    mr = audit.get("mirror_rows", pd.Series(False, index=audit.index)).astype(bool)
    res["overlay"] = dict(rows=int(len(audit)), mirror_rows=int(mr.sum()), mirror_rows_changed=int((mr & audit.changed.astype(bool)).sum()), mirror_rows_changed_top1=int((mr & audit.changed_top1.astype(bool)).sum()),
                          rows_changed_any=int(audit.changed.astype(bool).sum()), rows_changed_any_a0=int(audit_a0.changed.astype(bool).sum()),
                          mirror_rows_in_has_real_H=int(sum(bool(r) for m, r in zip(audit.molecule_id.astype(str), mr) if m in has_h)),
                          branches=audit.branch.value_counts().to_dict(), branches_a0=audit_a0.branch.value_counts().to_dict())
    rc = json.loads((a.run / "exp017_receipt.json").read_text()) if (a.run / "exp017_receipt.json").exists() else {}
    block = rc.get("exp027_mw2") or {}
    stage = block.get("mirror_stage") or {}
    res["receipt"] = dict(status=rc.get("status"), path=rc.get("path"), arm=rc.get("arm"), experiment=rc.get("experiment"), mirror_lam=block.get("mirror_lam"), mirror_health=stage.get("health"),
                          mirror_eligible=stage.get("eligible"), mirror_scored=stage.get("scored_molecules"), mirror_attempted=stage.get("attempted_molecules"), mirror_candidates=stage.get("scored_candidates"),
                          mirror_by_adduct=stage.get("by_adduct"), mirror_statuses=stage.get("statuses"), mirror_errors=stage.get("n_errors"), mirror_seconds=stage.get("seconds"),
                          mirror_blind=stage.get("blind"), mirror_with_real_H=stage.get("with_real_h"), overlay_block=block.get("overlay"), elapsed_s=(rc.get("runtime") or {}).get("elapsed_s"),
                          output_sha256=(rc.get("output") or {}).get("sha256"), driver_stages=rc.get("driver_stages"))
    if stage:
        res["receipt"]["failed_open"] = (stage.get("eligible") or 0) - (stage.get("scored_molecules") or 0)
        res["receipt"]["not_reached_by_budget"] = (stage.get("eligible") or 0) - (stage.get("attempted_molecules") or 0)
    text = json.dumps(res, indent=2, sort_keys=True, default=str)
    print(text)
    if a.out:
        a.out.write_text(text + "\n")


if __name__ == "__main__":
    main()
