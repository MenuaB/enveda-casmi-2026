"""EXP018 A1: run the SHADOW leakage + format checks against the real identity sets and write the report.

Run with the EXP015 venv, repo root on PYTHONPATH (see cpu_job.slurm). Exits non-zero if any check fails.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_shadow as B  # noqa: E402
import shadow_checks as C  # noqa: E402
from casmi_harness import paths  # noqa: E402


def main() -> int:
    shadow = B.D18 / "shadow_v1"
    train = B.load_train_key_sets()
    labels = pd.read_parquet(shadow / "labels.parquet")
    plain = {k: B.plain_key14(s) for k, s in zip(labels.truth_key, labels.truth_smiles)}
    msg = pd.read_csv(B.EXT / "massspecgym/MassSpecGym.tsv", sep="\t", usecols=["smiles"]).smiles.drop_duplicates().tolist()
    msg_keys = {k for k in B.keys_of(msg) if k}
    mirror_keys = set(pd.read_parquet(B.D16 / "arm_a/subset.parquet", columns=["key"]).key)
    forbidden = {
        "train_official_keys": train["official"],
        "train_shipped_inchikey14": train["shipped"],
        "pool_train_structs_keys": train["pool_train"],
        "massspecgym_official_keys": msg_keys,
    }
    report = C.run(shadow, forbidden, mirror_keys, B.D14_COMP)
    # the same structures under the plain (non-tautomer-canonical) InChIKey14 convention the pool and shipped column use
    plain_hits = {n: sorted(k for k, p in plain.items() if p in forbidden[n]) for n in ("train_shipped_inchikey14", "pool_train_structs_keys")}
    report["plain_key14_overlap"] = {n: len(v) for n, v in plain_hits.items()}
    # spectrum-level: no SHADOW spectrum is a byte-identical peak list of a train spectrum
    spec = pd.read_parquet(shadow / "labels_spectra.parquet")
    wanted = set(spec.store_spec_id)
    hashes = []
    for f in sorted(Path(paths.SPECTRA).glob("e180z_0*.parquet")) + [Path(paths.SPECTRA) / "massbank.parquet"]:
        t = pq.read_table(f, columns=["spec_id", "peak_hash"]).to_pandas()
        hashes.append(t[t.spec_id.isin(wanted)])
    hashes = pd.concat(hashes)
    report["peak_hash_overlap_with_train_spectra"] = int(hashes.peak_hash.isin(train["peak_hash"]).sum())
    report["spectra_checked"] = int(len(hashes))
    report["truth_key_recheck"] = "recomputed from SMILES in build (0 mismatches)"
    report["identity_sets"] = {k: len(v) for k, v in forbidden.items()}
    report["passed"] = bool(report["passed"] and report["peak_hash_overlap_with_train_spectra"] == 0
                            and all(v == 0 for v in report["plain_key14_overlap"].values()))
    # deliberate overlap: the same checker must FAIL once one SHADOW identity is planted in a forbidden set
    planted = C.check_overlaps(set(labels.truth_key), {"planted": {labels.truth_key.iloc[0]}})
    report["deliberate_overlap_detected"] = bool(not planted["passed"])
    report["passed"] = bool(report["passed"] and report["deliberate_overlap_detected"])
    text = json.dumps(report, indent=2, sort_keys=True, default=str) + "\n"
    (shadow / "leakage_report.json").write_text(text)
    out = Path("experiments/exp018/manifests/leakage_report.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print(text)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
