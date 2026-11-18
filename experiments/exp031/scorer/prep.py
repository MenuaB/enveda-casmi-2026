"""EXP031 scorer: the training cache for our own runs of the public spectrum-candidate kit.

The public chain's second neural scorer is Saner Turhaner's kit `sanpier/casmi-spectrum-model-v1` (stated Apache-2.0 on popwenman's public notebook
`casmi26-scorer-train-v80`), trained on the competition's train.parquet. `kit/` holds the kit's model.py / features.py / train.py / inference.py unchanged.

This file is the kit's `prepare.prepare` (same rows, same order, same rejections, same binary files) with three differences:
  1. `normalized_smiles` is accepted as the structure column (the fix the public v80 notebook applies to the kit);
  2. `features.structure` (RDKit tautomer canonicalisation) runs once per distinct structure string in a process pool, not inline;
  3. every accepted row also records the table's `ingest_lib` (which library / instrument the spectrum comes from), and no split is written:
     the trainer derives the validation identities itself (the kit's hash rule) so that several runs can share one cache.

It fails closed unless the counts equal the public v80 run's data audit (2,430,327 spectra, 273,833 molecules, 10,242 duplicates, 99,039 short spectra).

    python prep.py --train .../train.parquet --out .../CASMI_Experiment_031/scorer/cache [--workers 8]
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent / "kit"))
from features import metadata, peaks, structure  # noqa: E402

FP_BITS, MAX_PEAKS, MIN_PEAKS = 2048, 96, 3
ALIASES = {"smiles": ["smiles", "canonical_smiles", "normalized_smiles"], "mzs": ["ms2_mzs", "mzs"], "intensities": ["ms2_normalized_intensities", "intensities"],
           "precursor": ["precursor_mz"], "adduct": ["adduct"], "mode": ["ionization_mode", "ion_mode"], "ce": ["collision_energy_ev", "collision_energy"]}
PUBLIC_AUDIT = {"spectra": 2430327, "molecules": 273833, "duplicate_model_input": 10242, "too_few_peaks": 99039}


def _structures(chunk: list) -> list:
    out = []
    for s in chunk:
        try:
            key, canonical, formula, mass, fp = structure(s, FP_BITS)
            out.append((s, key, canonical, formula, float(mass), np.packbits(fp.astype(np.uint8)).tobytes()))
        except (ValueError, RuntimeError):      # the kit's own exceptions for "no structure"
            out.append((s, None, None, None, None, None))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit-groups", type=int, default=0, help="smoke only: read the first N row groups (the audit check is skipped)")
    a = ap.parse_args()
    t0 = time.time()
    a.out.mkdir(parents=True, exist_ok=True)
    assert not (a.out / "spectra.parquet").exists(), "the cache exists; choose a new folder"
    pf = pq.ParquetFile(a.train)
    names = pf.schema_arrow.names
    mapping = {k: next((c for c in al if c in names), None) for k, al in ALIASES.items()}
    assert all(mapping[k] for k in ("smiles", "mzs", "intensities", "precursor")), mapping
    groups = range(pf.metadata.num_row_groups if not a.limit_groups else min(a.limit_groups, pf.metadata.num_row_groups))

    # 1. structures, once per distinct string
    uniq: dict = {}
    for g in groups:
        for s in pf.read_row_group(g, columns=[mapping["smiles"]]).column(0).to_pylist():
            uniq.setdefault(str(s), None)
    todo = list(uniq)
    print(f"distinct structure strings {len(todo)} {time.time()-t0:.0f}s", flush=True)
    chunks = [todo[i:i + 500] for i in range(0, len(todo), 500)]
    cache: dict = {}
    with ProcessPoolExecutor(a.workers) as ex:
        for n, part in enumerate(ex.map(_structures, chunks)):
            for s, key, canonical, formula, mass, packed in part:
                cache[s] = None if key is None else (key, canonical, formula, mass, np.unpackbits(np.frombuffer(packed, dtype=np.uint8))[:FP_BITS])
            if n % 50 == 0:
                print(f"  structures {min((n+1)*500, len(todo))}/{len(todo)} {time.time()-t0:.0f}s", flush=True)
    print(f"structures done; invalid {sum(v is None for v in cache.values())} {time.time()-t0:.0f}s", flush=True)

    # 2. the kit's row loop
    molecules: dict = {}
    rows: list = []
    reject: collections.Counter = collections.Counter()
    seen: set = set()
    total = 0
    cols = sorted({c for c in mapping.values() if c} | ({"ingest_lib"} if "ingest_lib" in names else set()))
    with open(a.out / "peaks.bin", "wb") as px, open(a.out / "metadata.bin", "wb") as mx:
        for g in groups:
            frame = pf.read_row_group(g, columns=cols).to_pandas()
            for row in frame.to_dict("records"):
                total += 1
                try:
                    st = cache[str(row[mapping["smiles"]])]
                    if st is None:
                        reject["invalid_structure"] += 1
                        continue
                    key, canonical, formula, mass, fp = st
                    precursor = float(row[mapping["precursor"]])
                    if not np.isfinite(precursor) or precursor <= 0:
                        reject["invalid_precursor"] += 1
                        continue
                    pk, length = peaks(row[mapping["mzs"]], row[mapping["intensities"]], precursor, MAX_PEAKS)
                    if length < MIN_PEAKS:
                        reject["too_few_peaks"] += 1
                        continue
                    mt, ai = metadata(precursor, row.get(mapping["adduct"], ""), row.get(mapping["mode"], ""), row.get(mapping["ce"], None))
                    digest = hashlib.sha256(key.encode() + pk.astype("<f2").tobytes() + mt.astype("<f4").tobytes() + bytes([ai])).digest()
                    if digest in seen:
                        reject["duplicate_model_input"] += 1
                        continue
                    seen.add(digest)
                    if key not in molecules:
                        molecules[key] = (canonical, formula, mass, fp)
                    pk.astype("<f2").tofile(px)
                    mt.astype("<f4").tofile(mx)
                    rows.append((key, length, ai, 0, "", "", str(row.get("ingest_lib", ""))))
                except (ValueError, TypeError, OverflowError):
                    reject["invalid_spectrum"] += 1
            print(f"  row group {g}: rows {total} accepted {len(rows)} {time.time()-t0:.0f}s", flush=True)
    keys = sorted(molecules)
    lookup = {k: i for i, k in enumerate(keys)}
    mol = pd.DataFrame([(k, *molecules[k][:3]) for k in keys], columns=["key", "smiles", "formula", "mass"])
    np.save(a.out / "fingerprints.npy", np.stack([molecules[k][3] for k in keys]).astype(np.uint8))
    spec = pd.DataFrame(rows, columns=["key", "length", "adduct_id", "source", "original_molecule_id", "original_spectrum_id", "ingest_lib"])
    spec["mol_idx"] = spec.key.map(lookup)
    mol.to_parquet(a.out / "molecules.parquet", index=False)
    spec.to_parquet(a.out / "spectra.parquet", index=False)
    digest = hashlib.sha256()
    with a.train.open("rb") as h:
        for chunk in iter(lambda: h.read(8 << 20), b""):
            digest.update(chunk)
    audit = {"train_path": str(a.train), "train_sha256": digest.hexdigest(), "input_rows": total, "spectra": len(spec), "molecules": len(mol), "rejected": dict(reject),
             "by_ingest_lib": {k: int(v) for k, v in spec.ingest_lib.value_counts().items()},
             "molecules_by_ingest_lib": {k: int(v) for k, v in spec.groupby("ingest_lib").mol_idx.nunique().sort_values(ascending=False).items()},
             "identity": "stereo-stripped tautomer-canonical InChIKey14 (the kit's features.structure, RDKit 2026.03.3)", "fp_bits": FP_BITS, "max_peaks": MAX_PEAKS,
             "min_peaks": MIN_PEAKS, "limit_groups": a.limit_groups, "seconds": round(time.time() - t0, 1)}
    if not a.limit_groups:
        got = {"spectra": len(spec), "molecules": len(mol), "duplicate_model_input": reject["duplicate_model_input"], "too_few_peaks": reject["too_few_peaks"]}
        audit["equals_public_v80_audit"] = got == PUBLIC_AUDIT
        (a.out / "data_audit.json").write_text(json.dumps(audit, indent=1) + "\n")
        if got != PUBLIC_AUDIT:
            raise SystemExit(f"cache differs from the public v80 run's audit: {got} vs {PUBLIC_AUDIT}")
    else:
        (a.out / "data_audit.json").write_text(json.dumps(audit, indent=1) + "\n")
    print(json.dumps(audit, indent=1), flush=True)


if __name__ == "__main__":
    main()
