"""Pinned COCONUT P1 catalogue construction and coverage accounting.

This is a structure-resource diagnostic, not a learned ranker or a leaderboard
estimate.  It uses the official documented RDKit identity rule and evaluates
only the frozen development cohort because the original confirmation cohort
was already opened before this delayed P1 run.
"""
from __future__ import annotations

import csv
import math
import time
from bisect import bisect_left, bisect_right
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from .adducts import AdductError, neutral_mass_from_precursor_mz, precursor_mz_from_neutral_mass
from .baselines import (
    BaselineInputError,
    Candidate,
    CandidateCatalog,
    _load_candidate_catalog,
    _load_queries,
    _primary_position,
    _stage_inputs,
    load_or_build_sparse_index,
)
from .normalization import NormalizationError, normalize_smiles, require_official_rdkit_version
from .util import atomic_json, safe_relpath, sha256_file, sha256_text, utc_now


COCONUT_STAGE_VERSION = "coconut-raw-scored-identity-v1"
COCONUT_SOURCE = "__external_coconut_2026_09__"


class P1Error(RuntimeError):
    """The pinned external catalogue cannot safely be used."""


def _positive_float(value: object) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) and result > 0 else None


def _settings(config: Mapping[str, Any]) -> Mapping[str, Any]:
    candidates = config.get("candidates")
    if not isinstance(candidates, Mapping):
        raise P1Error("config.candidates must be a mapping")
    coconut = candidates.get("coconut")
    if not isinstance(coconut, Mapping):
        raise P1Error("config.candidates.coconut must be a mapping")
    return coconut


def _raw_path(root: Path, config: Mapping[str, Any]) -> Path:
    value = _settings(config).get("raw_csv")
    if not isinstance(value, str) or not value:
        raise P1Error("config.candidates.coconut.raw_csv is required")
    path = (root / value).resolve()
    if not path.is_file():
        raise P1Error(f"Pinned COCONUT CSV is missing: {path}")
    return path


def _key_path(root: Path, config: Mapping[str, Any]) -> Path:
    value = _settings(config).get("scorer_keys_parquet")
    if not isinstance(value, str) or not value:
        raise P1Error("config.candidates.coconut.scorer_keys_parquet is required")
    path = (root / value).resolve()
    if not path.is_file():
        raise P1Error(f"Pinned COCONUT scorer-key parquet is missing: {path}")
    return path


def _cache_paths(root: Path, raw_sha256: str, key_sha256: str) -> tuple[Path, Path]:
    key = sha256_text(f"{COCONUT_STAGE_VERSION}|{raw_sha256}|{key_sha256}")[:24]
    directory = root / "data" / "processed" / f"coconut-keys-{key}"
    return directory / "identities.parquet", directory / "manifest.json"


def _read_catalog(path: Path) -> CandidateCatalog:
    import pyarrow.parquet as pq

    table = pq.read_table(path, columns=["identity", "neutral_mass", "canonical_tautomer_smiles"])
    candidates = [
        Candidate(
            identity=str(row["identity"]),
            neutral_mass=_positive_float(row["neutral_mass"]),
            canonical_smiles=str(row["canonical_tautomer_smiles"]) if row["canonical_tautomer_smiles"] else None,
            sources=(COCONUT_SOURCE,),
        )
        for row in table.to_pylist()
    ]
    return CandidateCatalog(candidates, provenance={
        "candidate_asset": str(path),
        "candidate_asset_kind": "pinned_coconut_lite_author_derived_rdkit_2026_03_3_scorer_keys",
        "candidate_source": COCONUT_SOURCE,
    })


def _raw_row_count(raw: Path) -> int:
    with raw.open(encoding="utf-8", newline="") as stream:
        return max(0, sum(1 for _ in stream) - 1)


def build_coconut_catalog(*, root: Path, config: Mapping[str, Any]) -> tuple[CandidateCatalog, Path, Path, dict[str, Any]]:
    """Build a COCONUT identity catalog from a separately published, inspectable key table.

    The public derivation package states that its key column was calculated from
    the same September raw release using the documented scorer normalization.
    We do not promote that author statement to an official scorer artifact:
    the local checks below only validate the pinned bytes, schema, and raw-row
    count match.  Direct re-normalization was halted because a small number of
    molecules caused multi-minute tautomer enumeration; its incomplete run is
    preserved in the ledger as superseded.
    """
    raw = _raw_path(root, config)
    key_table = _key_path(root, config)
    raw_sha256 = sha256_file(raw)
    key_sha256 = sha256_file(key_table)
    catalog_path, manifest_path = _cache_paths(root, raw_sha256, key_sha256)
    if catalog_path.is_file() and manifest_path.is_file():
        import json
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if (manifest.get("stage_version") == COCONUT_STAGE_VERSION
                and manifest.get("raw_csv_sha256") == raw_sha256
                and manifest.get("scorer_keys_sha256") == key_sha256):
            return _read_catalog(catalog_path), catalog_path, manifest_path, manifest

    import pyarrow as pa
    import pyarrow.parquet as pq
    started = time.perf_counter()
    required = {"identifier", "canonical_smiles", "scorer_inchikey14_rdkit_2026_03_3", "status", "exact_mass"}
    parquet = pq.ParquetFile(key_table)
    missing = required - set(parquet.schema_arrow.names)
    if missing:
        raise P1Error(f"COCONUT scorer-key table lacks required columns: {sorted(missing)}")
    states: dict[str, dict[str, set[Any]]] = {}
    counts: Counter[str] = Counter()
    for batch in parquet.iter_batches(batch_size=65_536, columns=sorted(required)):
        for row in batch.to_pylist():
            counts["key_table_rows"] += 1
            identity = str(row.get("scorer_inchikey14_rdkit_2026_03_3") or "").strip()
            status = str(row.get("status") or "").strip().lower()
            if status != "ok" or len(identity) != 14 or not identity.isupper():
                counts["unusable_key_rows"] += 1
                continue
            counts["usable_key_rows"] += 1
            state = states.setdefault(identity, {"masses": set(), "smiles": set()})
            mass = _positive_float(row.get("exact_mass"))
            if mass is not None:
                state["masses"].add(mass)
            smiles = str(row.get("canonical_smiles") or "").strip()
            if smiles:
                state["smiles"].add(smiles)
    raw_rows = _raw_row_count(raw)
    if raw_rows != counts["key_table_rows"]:
        raise P1Error(
            f"Raw COCONUT row count {raw_rows} does not match scorer-key table {counts['key_table_rows']}; refusing to treat them as the same snapshot."
        )
    rows: list[dict[str, Any]] = []
    mass_conflicts = 0
    smiles_conflicts = 0
    for identity, state in sorted(states.items()):
        masses = sorted(state["masses"])
        smiles_values = sorted(state["smiles"])
        mass_conflicts += len(masses) != 1
        smiles_conflicts += len(smiles_values) != 1
        rows.append({
            "identity": identity,
            "neutral_mass": masses[0] if len(masses) == 1 else None,
            "canonical_tautomer_smiles": smiles_values[0] if len(smiles_values) == 1 else None,
        })
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    schema = pa.schema([
        pa.field("identity", pa.string(), nullable=False),
        pa.field("neutral_mass", pa.float64()),
        pa.field("canonical_tautomer_smiles", pa.string()),
    ])
    pq.write_table(pa.Table.from_pylist(rows, schema=schema), catalog_path, compression="zstd")
    manifest = {
        "stage_version": COCONUT_STAGE_VERSION,
        "created_utc": utc_now(),
        "raw_csv": safe_relpath(raw, root),
        "raw_csv_sha256": raw_sha256,
        "raw_csv_rows_locally_counted": raw_rows,
        "scorer_keys_parquet": safe_relpath(key_table, root),
        "scorer_keys_sha256": key_sha256,
        "identity_source": "author-derived public COCONUT scorer-key table; its included package.py reports RDKit 2026.03.3 tautomer canonicalization",
        "local_validation": "raw and key-table row counts match; source-to-key pairing and derivation are author-reported, not official executable-scorer parity",
        "processed_catalog": safe_relpath(catalog_path, root),
        "processed_catalog_sha256": sha256_file(catalog_path),
        "counts": {**dict(sorted(counts.items())), "unique_scored_identities": len(rows), "mass_conflict_identities": mass_conflicts, "canonical_smiles_conflict_identities": smiles_conflicts},
        "wall_time_seconds": time.perf_counter() - started,
    }
    atomic_json(manifest_path, manifest)
    return _read_catalog(catalog_path), catalog_path, manifest_path, manifest

def _union_catalog(p0: CandidateCatalog, coconut: CandidateCatalog) -> CandidateCatalog:
    merged = dict(p0.by_identity)
    mass_conflicts = 0
    for identity, external in coconut.by_identity.items():
        prior = merged.get(identity)
        if prior is None:
            merged[identity] = external
            continue
        if prior.neutral_mass is not None and external.neutral_mass is not None and abs(prior.neutral_mass - external.neutral_mass) > 1e-5:
            mass_conflicts += 1
        merged[identity] = Candidate(
            identity=identity,
            neutral_mass=prior.neutral_mass if prior.neutral_mass is not None else external.neutral_mass,
            canonical_smiles=prior.canonical_smiles or external.canonical_smiles,
            sources=tuple(sorted(set(prior.sources) | set(external.sources))),
        )
    return CandidateCatalog(merged.values(), provenance={
        "candidate_asset_kind": "P0_union_pinned_coconut_lite",
        "p0_identities": len(p0.by_identity),
        "coconut_identities": len(coconut.by_identity),
        "union_identities": len(merged),
        "p0_coconut_mass_conflicts_over_1e-5_da": mass_conflicts,
    })


def _query_mass(index: Any, query: Any) -> tuple[float | None, str]:
    position = _primary_position(index, query)
    if position is None:
        return None, "missing_primary_spectrum"
    precursor = _positive_float(index.precursor_mz[position])
    adduct = index.adduct_for_position(position)
    if precursor is None or not adduct:
        return None, "unsupported_missing_precursor_or_adduct"
    try:
        return neutral_mass_from_precursor_mz(precursor, adduct), "supported"
    except (AdductError, TypeError, ValueError):
        return None, "unsupported_adduct_or_precursor"


def _metrics(catalog: CandidateCatalog, query: Any, mass: float | None, status: str, ppm: float, caps: tuple[int, ...]) -> dict[str, Any]:
    pool = catalog._pool(query.query_source)
    result: dict[str, Any] = {
        "full_pool_candidates": len(pool.identities),
        "answer_in_full_pool": query.identity in pool.identities,
        "valid_mass_candidates": len(pool.mass_identities),
        "mass_supported": mass is not None,
        "mass_status": status,
    }
    if mass is None:
        result["mass_window_candidates"] = None
        result["answer_in_mass_window"] = None
        for cap in caps:
            result[f"answer_in_nearest_{cap}"] = None
        return result
    tolerance = mass * ppm / 1_000_000.0
    left = bisect_left(pool.masses, mass - tolerance)
    right = bisect_right(pool.masses, mass + tolerance)
    window = pool.mass_candidates[left:right]
    result["mass_window_candidates"] = len(window)
    result["answer_in_mass_window"] = any(candidate.identity == query.identity for candidate in window)
    # CandidateCatalog.select expects precursor/adduct; neutral mass fed with [M+H]+ round-trips exactly.
    for cap in caps:
        selection = catalog.select(query_identity=query.identity, query_source=query.query_source, precursor_mz=precursor_mz_from_neutral_mass(mass, "[M+H]+"), adduct="[M+H]+", cap=cap, regime="R2")
        result[f"answer_in_nearest_{cap}"] = query.identity in selection.shortlist_ids
    return result


def _fraction_ci(values: list[bool], seed: int) -> tuple[float | None, float | None]:
    if not values:
        return None, None
    array = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(array), size=(2_000, len(array)))
    samples = array[draws].mean(axis=1)
    return float(np.quantile(samples, 0.025)), float(np.quantile(samples, 0.975))


def _aggregate(rows: list[dict[str, Any]], pool: str, caps: tuple[int, ...], seed: int) -> dict[str, Any]:
    n = len(rows)
    supported = [row for row in rows if row[f"{pool}_mass_supported"]]
    full_values = [bool(row[f"{pool}_answer_in_full_pool"]) for row in rows]
    window_values = [bool(row[f"{pool}_answer_in_mass_window"]) for row in supported]
    full_ci = _fraction_ci(full_values, seed)
    window_ci = _fraction_ci(window_values, seed + 1)
    output: dict[str, Any] = {
        "candidate_pool": pool,
        "n_queries": n,
        "n_mass_supported": len(supported),
        "full_pool_membership_count": sum(full_values),
        "full_pool_membership_fraction": sum(full_values) / n if n else None,
        "full_pool_membership_ci95_low": full_ci[0],
        "full_pool_membership_ci95_high": full_ci[1],
        "mass_window_membership_count": sum(window_values),
        "mass_window_membership_fraction_supported": sum(window_values) / len(supported) if supported else None,
        "mass_window_membership_ci95_low_supported": window_ci[0],
        "mass_window_membership_ci95_high_supported": window_ci[1],
    }
    for cap in caps:
        values = [bool(row[f"{pool}_answer_in_nearest_{cap}"]) for row in supported]
        ci = _fraction_ci(values, seed + cap)
        output[f"nearest_{cap}_count"] = sum(values)
        output[f"nearest_{cap}_fraction_supported"] = sum(values) / len(supported) if supported else None
        output[f"nearest_{cap}_ci95_low_supported"] = ci[0]
        output[f"nearest_{cap}_ci95_high_supported"] = ci[1]
    return output


def _comparison(rows: list[dict[str, Any]], *, left: str, right: str, field: str, supported_only: bool, seed: int) -> dict[str, Any]:
    selected = [row for row in rows if not supported_only or bool(row[f"{left}_mass_supported"])]
    deltas = np.asarray([float(bool(row[f"{right}_{field}"])) - float(bool(row[f"{left}_{field}"])) for row in selected], dtype=np.float64)
    if len(deltas):
        rng = np.random.default_rng(seed)
        draws = rng.integers(0, len(deltas), size=(2_000, len(deltas)))
        distribution = deltas[draws].mean(axis=1)
        low, high = float(np.quantile(distribution, 0.025)), float(np.quantile(distribution, 0.975))
    else:
        low = high = None
    return {
        "comparison": f"{right}-{left}", "metric": field, "n_queries": len(selected),
        "delta_fraction": float(deltas.mean()) if len(deltas) else None,
        "ci95_low": low, "ci95_high": high,
        "n_right_only": int((deltas > 0).sum()), "n_left_only": int((deltas < 0).sum()),
        "n_tied": int((deltas == 0).sum()), "bootstrap_resamples": 2_000, "bootstrap_seed": seed,
    }


def _comparison_list(rows: list[dict[str, Any]], caps: tuple[int, ...], seed: int) -> list[dict[str, Any]]:
    return [
        _comparison(rows, left="P0", right="P1", field="answer_in_mass_window", supported_only=True, seed=seed + 1),
        *[_comparison(rows, left="P0", right="P1", field=f"answer_in_nearest_{cap}", supported_only=True, seed=seed + cap) for cap in caps],
    ]

def _write_csv(path: Path, rows: list[dict[str, Any]], *, append: bool) -> None:
    fields = sorted({key for row in rows for key in row})
    mode = "a" if append and path.exists() else "w"
    with path.open(mode, newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        if mode == "w":
            writer.writeheader()
        writer.writerows(rows)


def run_p1_coverage(*, root: Path, config: dict[str, Any], config_path: Path, run: Any, cohort: str, regime: str) -> dict[str, Any]:
    """Run P0/COCONUT/P1 membership and mass-shortlist accounting."""
    del config_path, regime
    settings = _settings(config)
    expected_cohort = str(settings.get("evaluation_cohort", "development"))
    if cohort != expected_cohort:
        raise P1Error(f"P1 is registered for the {expected_cohort!r} cohort, not {cohort!r}")
    ppm = _positive_float(settings.get("mass_window_ppm", 10.0))
    if ppm is None:
        raise P1Error("coconut.mass_window_ppm must be positive and finite")
    audit, splits = _stage_inputs(root)
    p0 = _load_candidate_catalog(root, audit)
    coconut, catalog_path, catalog_manifest_path, coconut_manifest = build_coconut_catalog(root=root, config=config)
    p1 = _union_catalog(p0, coconut)
    index, cache_artifacts, cache_status = load_or_build_sparse_index(root, audit)
    queries = _load_queries(root, splits, cohort)
    caps = (int(config["candidates"]["shortlist_primary"]), int(config["candidates"]["shortlist_sensitivity"]))
    detail_rows: list[dict[str, Any]] = []
    for query in queries:
        mass, status = _query_mass(index, query)
        row: dict[str, Any] = {"producing_run_id": run.run_id, "query_id": query.identity, "query_source": query.query_source, "cohort": cohort, "mass_window_ppm": ppm}
        for name, catalog in (("P0", p0), ("COCONUT", coconut), ("P1", p1)):
            row.update({f"{name}_{key}": value for key, value in _metrics(catalog, query, mass, status, ppm, caps).items()})
        detail_rows.append(row)
    seed = int(config["seed"])
    summaries = [_aggregate(detail_rows, pool, caps, seed) for pool in ("P0", "COCONUT", "P1")]
    comparisons = [_comparison(detail_rows, left="P0", right="P1", field="answer_in_full_pool", supported_only=False, seed=seed), *_comparison_list(detail_rows, caps, seed)]
    for summary in summaries:
        summary.update({"producing_run_id": run.run_id, "cohort": cohort, "mass_window_ppm": ppm, "scope": "exploratory development-only delayed P1 diagnostic; no ranker trained or evaluated"})
    table_path = root / "tables" / "p1_coverage.csv"
    detail_path = run.directory / f"p1-coverage-detail-{cohort}.csv"
    comparison_path = root / "tables" / "p1_coverage_comparisons.csv"
    _write_csv(table_path, summaries, append=False)
    _write_csv(comparison_path, comparisons, append=False)
    _write_csv(detail_path, detail_rows, append=False)
    return {
        "artifacts": [str(table_path), str(comparison_path), str(detail_path), str(catalog_path), str(catalog_manifest_path), *map(str, cache_artifacts)],
        "metrics_path": str(table_path),
        "n_identities_attempted": len(queries),
        "n_identities_scored": len(queries),
        "summary": {"cohort": cohort, "mass_window_ppm": ppm, "scope": "exploratory P0/P1 candidate coverage only; no learned ranker or submission", "coconut_catalog": coconut_manifest, "p1_catalog": p1.provenance, "aggregate": summaries, "comparisons": comparisons, "sparse_index_cache": cache_status},
    }
