from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from .core import aggregate, atomic_json, rank, sha256, write_csv


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp006"


class Exp006Error(RuntimeError):
    pass


def load_config(path: Path) -> dict[str, Any]:
    config = yaml.safe_load(path.read_text())
    if config.get("experiment_id") != "casmi-exp006":
        raise Exp006Error("not an EXP006 config")
    return config


def data_root(config: dict[str, Any]) -> Path:
    return Path(config["paths"]["data_root"])


def manifest(name: str) -> Path:
    return EXP / "manifests" / name


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def ledger(stage: str, status: str, **values: Any) -> None:
    path = manifest("experiment_ledger.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"timestamp_utc": utc(), "stage": stage, "status": status, **values}
    if os.environ.get("SLURM_JOB_ID"):
        row["slurm_job_id"] = os.environ["SLURM_JOB_ID"]
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, sort_keys=True, default=str) + "\n")


def _git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def _fact(value: Any, state: str, evidence: str) -> dict[str, Any]:
    return {"value": value, "verification": state, "evidence": evidence}


def stage_audit(config: dict[str, Any]) -> dict[str, Any]:
    archive = data_root(config) / "archive"
    legacy_notebook = archive / "git_ec84871/kaggle_submission/exp001_public_analogue_reproduction.ipynb"
    legacy_metadata = archive / "git_ec84871/kaggle_submission/kernel-metadata.json"
    checkpoint = ROOT / "data/external/public_analogue/2026-09-17/fp_model/fp_model_s2.pt"
    if not checkpoint.is_file():
        checkpoint = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/external/public_analogue/2026-09-17/fp_model/fp_model_s2.pt")
    rank_train = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/external/kaggle_exp001_ranker_features_v1/rank_train.npz")
    author = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/models/author_derived.joblib")
    s_csv = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003/runs/kaggle_a_v4/submission.csv")
    l_latest_csv = archive / "kaggle_l_v2/submission.csv"
    expected = {
        legacy_notebook: "72f8d048e977900cea0a44fb1b55c79abae1d5122ac203dcff2ad028e810b580",
        legacy_metadata: "d93f403442634025bbd76df77dda14bef7bf661af2489c383833e4cd0cfbeeb2",
        checkpoint: "d193f7ef1489b3a5605baa03c980722208667c67656adf2481238d0c38365147",
        rank_train: "f90adc996857698b54219fba0979ac6a32b63b63926bbbd64088efe37f57f04d",
        author: "0e250528200f1bf73ca9f0b73c505b59d4cd1db214ff0ece6377e1e0762f87d5",
        s_csv: "cfa3dfe35783253a33e4c5d958937d5ee639dd02a78f6e5291c58c081414a1fd",
    }
    checked = {}
    for path, wanted in expected.items():
        actual = sha256(path)
        if actual != wanted:
            raise Exp006Error(f"hash mismatch: {path}")
        checked[str(path)] = {"sha256": actual, "bytes": path.stat().st_size}
    metadata = json.loads(legacy_metadata.read_text())
    checkpoint_source = "prvsiyan/casmi26-fp-model-best"
    if checkpoint_source not in metadata["dataset_sources"]:
        raise Exp006Error("historical checkpoint dataset is absent from v2 metadata")
    rank = np.load(rank_train)
    if rank["X"].shape != (142762, 25):
        raise Exp006Error("rank archive schema drift")
    baselines = {
        "created_utc": utc(),
        "L": {
            "name": "historical_full_v2",
            "submission": _fact({"id": 56300153, "public_mrr_at_25": 0.296}, "verified_runtime", "manifests/experiment_ledger.jsonl:61-62"),
            "source": _fact({"commit": config["controls"]["L"]["source_commit"], "notebook_sha256": expected[legacy_notebook]}, "verified_source_only", str(legacy_notebook)),
            "checkpoint_membership": _fact([{"file": "fp_model_s2.pt", "sha256": expected[checkpoint]}], "verified_runtime", "v2 metadata attaches prvsiyan/casmi26-fp-model-best; dataset has only version 1, whose only file is fp_model_s2.pt; versions 2 and 3 return 404"),
            "checkpoint_ensemble": _fact(False, "verified_runtime", "the sole existing attached dataset version contains one matching checkpoint; the source glob therefore resolved one file"),
            "rank_training": _fact({"archive": str(rank_train), "archive_sha256": expected[rank_train], "shape": [142762, 25], "recipe": "HistGradientBoostingClassifier notebook defaults plus explicit depth/iterations/rate/min_leaf/l2; no random_state"}, "verified_source_only", str(legacy_notebook)),
            "ranker_bytes": _fact(None, "unresolved", "v2 fitted in-notebook and emitted no ranker artifact; notebook uses early_stopping='auto' and random_state=None, so the later deterministic author_derived.joblib is not byte-equivalent evidence"),
            "original_csv": _fact(None, "unresolved", "Kaggle CLI output endpoint ignores /version and returned latest v5 output; no archived v2 CSV hash exists"),
            "latest_output_warning": _fact({"path": str(l_latest_csv), "sha256": sha256(l_latest_csv)}, "verified_runtime", "negative control only: this is latest v5, not v2"),
            "environment": _fact(metadata.get("docker_image"), "verified_source_only", str(legacy_metadata)),
        },
        "S": {
            "name": "exp003_shared_A",
            "submission": _fact({"id": 56516531, "public_mrr_at_25": 0.278}, "verified_runtime", "manifests/exp003/kaggle_submissions.jsonl"),
            "checkpoint_membership": _fact([{"file": "fp_model_s2.pt", "sha256": expected[checkpoint]}], "verified_runtime", "configs/exp003.yaml plus deployment bundle hash checks"),
            "ranker_bytes": _fact({"path": str(author), "sha256": expected[author]}, "verified_runtime", "manifests/exp003/deployment_submission_a.json"),
            "original_csv": _fact({"path": str(s_csv), "sha256": expected[s_csv], "rows": 400}, "verified_runtime", "manifests/exp003/kaggle_a_parity_v4.json"),
            "environment": _fact("EXP003 v4 private dynamic notebook", "verified_runtime", "manifests/exp003/kaggle_a_parity_v4.json"),
        },
        "integrity": {"checked_files": checked, "rank_arrays": {key: list(rank[key].shape) for key in ("X", "Y", "M", "G")}},
        "replay_gate": {"eligible": False, "blocking_reasons": ["L historical fitted ranker bytes/output parity are unavailable", "L v2 original CSV bytes or archived predictions are unavailable"], "single_arm_replay_allowed": False},
    }
    atomic_json(manifest("baselines.json"), baselines)
    ledger("audit", "completed", baselines_sha256=sha256(manifest("baselines.json")), replay_eligible=False)
    return baselines


def stage_freeze(config: dict[str, Any]) -> dict[str, Any]:
    baselines_path = manifest("baselines.json")
    if not baselines_path.is_file():
        raise Exp006Error("audit must run first")
    differences = [
        {"component": "encoder checkpoint membership", "L_setting": "fp_model_s2.pt only", "S_setting": "fp_model_s2.pt only", "supporting_evidence": "baselines.json", "difference_type": "excluded hypothesis", "expected_affected_outputs": "none", "safety_constraints": "do not invent s1", "isolatable_with_fixed_S_ranker": "no difference"},
        {"component": "encoder/view fusion", "L_setting": "mean per-view logits averaged with one all-view merged pseudo-spectrum; cross-state", "S_setting": "first-valid physical-state group only; aligned metadata; median collision energy", "supporting_evidence": "EXP001 v2 notebook; casmi_exp003/shared.py and run.py", "difference_type": "scientific", "expected_affected_outputs": "fingerprint columns 15-20 and ranks", "safety_constraints": "recompute logits from selected views", "isolatable_with_fixed_S_ranker": "yes"},
        {"component": "view admission and physical state", "L_setting": "all input spectra and median neutral mass; mixed adduct/polarity/instrument allowed", "S_setting": "one anchor adduct/polarity/instrument group", "supporting_evidence": "EXP001 v2 notebook; casmi_exp003/shared.py", "difference_type": "scientific", "expected_affected_outputs": "mass, candidates, all spectrum-dependent channels", "safety_constraints": "retain source/content exclusions", "isolatable_with_fixed_S_ranker": "yes"},
        {"component": "candidate fallback ordering", "L_setting": "choose 10/30 ppm window before source eligibility", "S_setting": "source eligibility before fallback", "supporting_evidence": "casmi_exp002/provider.py; casmi_exp003/shared.py", "difference_type": "scientific", "expected_affected_outputs": "candidate membership and every relative feature", "safety_constraints": "never relax source policy", "isolatable_with_fixed_S_ranker": "yes"},
        {"component": "reference retrieval exclusions", "L_setting": "historical deployment uses all training references", "S_setting": "shared source/content/identity exclusions", "supporting_evidence": "EXP001 v2 notebook; EXP003 provider", "difference_type": "operational and leakage-relevant", "expected_affected_outputs": "direct and analogue features", "safety_constraints": "historical leakage may not be restored locally", "isolatable_with_fixed_S_ranker": "no"},
        {"component": "ranker", "L_setting": "in-notebook nondeterministic/default early-stopping fit from rank_train.npz", "S_setting": "frozen deterministic author_derived.joblib; early_stopping=False, seed 20260918", "supporting_evidence": "EXP001 v2 notebook; casmi_exp002/run.py; baselines.json", "difference_type": "scientific but unresolved", "expected_affected_outputs": "all ranking probabilities/order", "safety_constraints": "no unverifiable reconstruction may be relabelled L", "isolatable_with_fixed_S_ranker": "no"},
        {"component": "tie handling", "L_setting": "np.argsort(-p), mass-order tie dependence", "S_setting": "score then ascending canonical identity", "supporting_evidence": "EXP001 v2 notebook; casmi_exp003/shared.py", "difference_type": "operational", "expected_affected_outputs": "ties", "safety_constraints": "adapter reports fixed stable ranking", "isolatable_with_fixed_S_ranker": "not selected"},
        {"component": "output fallback", "L_setting": "literal CCO for empty results", "S_setting": "dynamic zero-credit validated output path", "supporting_evidence": "EXP001 v2 notebook; EXP003 deployment lessons", "difference_type": "operational", "expected_affected_outputs": "unsupported rows", "safety_constraints": "unsupported remains zero credit", "isolatable_with_fixed_S_ranker": "not selected"},
    ]
    write_csv(EXP / "tables/implementation_differences.csv", differences)
    arms = {
        "created_utc": utc(), "source_driven_before_outcomes": True,
        "controls": {
            "S": "frozen shared A feature records and ranker bytes",
            "L_adapter": "verified legacy view/fusion/fallback semantics under shared leakage exclusions, scored by frozen S A ranker; not the unrecovered historical L ranker",
        },
        "restorations": [
            {"arm": "R_encoder_fusion", "category": "encoder_checkpoint_or_fusion", "change": "legacy per-view-plus-merged logits", "ranker": "S A fixed", "stress": False},
            {"arm": "R_view", "category": "view_or_preprocessing", "change": "legacy all-view physical-state admission for mass/direct/analogue/fragment", "ranker": "S A fixed", "stress": False},
            {"arm": "R_fallback", "category": "reference_retrieval_or_mass_fallback", "change": "legacy fallback decision before source eligibility", "ranker": "S A fixed", "stress": False},
        ],
        "omitted": ["checkpoint ensemble: verified absent", "reference leakage: prohibited", "ranker: inseparable/unrecovered", "tie/output changes: lower-priority operational differences"],
        "required_stress": ["S", "L_adapter"],
    }
    atomic_json(manifest("arm_matrix.json"), arms)
    snapshot = {
        "config_sha256": sha256(EXP / "configs/exp006.yaml"),
        "broad": {"cohort": sha256(ROOT / "experiments/exp004/manifests/cohorts.json"), "draws": sha256(ROOT / "experiments/exp004/manifests/draws.json")},
        "np": {"assignments": sha256(Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/wrapup/np_assignments.parquet")), "queries": sha256(Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/wrapup/np_queries.parquet"))},
        "S_ranker": "0e250528200f1bf73ca9f0b73c505b59d4cd1db214ff0ece6377e1e0762f87d5",
        "exp004_confirmation_hydrated": False,
    }
    atomic_json(manifest("frozen_inputs.json"), snapshot)
    ledger("freeze", "completed", arms_sha256=sha256(manifest("arm_matrix.json")), differences_sha256=sha256(EXP / "tables/implementation_differences.csv"))
    return arms


def _cohort_paths(cohort: str) -> tuple[Path, Path]:
    if cohort == "broad":
        value = json.loads((ROOT / "experiments/exp004/manifests/cohorts.json").read_text())
        return Path(value["assignments_path"]), Path(value["query_spectra_path"])
    if cohort == "np":
        base = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/wrapup")
        return base / "np_assignments.parquet", base / "np_queries.parquet"
    raise Exp006Error(f"unknown cohort: {cohort}")


def _metadata_rows(cohort: str, draw: int | None, limit: int | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    import pyarrow.parquet as pq

    assignments_path, queries_path = _cohort_paths(cohort)
    assignments = pq.read_table(assignments_path).to_pylist()
    identities = sorted(str(row["identity"]) for row in assignments if row["cohort"] == "development")
    if limit is not None:
        identities = identities[:limit]
    selected = set(identities)
    grouped: dict[str, list[dict[str, Any]]] = {identity: [] for identity in identities}
    for row in pq.read_table(queries_path).to_pylist():
        identity = str(row["identity"])
        if identity in selected and row["cohort"] == "development":
            grouped[identity].append(row)
    output = []
    for identity in identities:
        values = sorted(grouped[identity], key=lambda row: (int(row["view_rank"]), int(row["row_index"])))
        if draw is not None and values:
            anchor, rest = values[0], values[1:]
            rest.sort(key=lambda row: hashlib.sha256(f"20260924|{identity}|{draw}|{row['row_index']}".encode()).hexdigest())
            values = [anchor, *rest[:2]]
        output.extend(values)
    return [row for row in assignments if row["cohort"] != "development" or str(row["identity"]) in selected], output


def _hydrate(metadata: list[dict[str, Any]]) -> list[dict[str, Any]]:
    import pyarrow.parquet as pq

    data = json.loads((ROOT / "manifests/data_manifest.json").read_text())
    train = next(Path(row["path"]) for row in data["records"] if row.get("role") == "official_labeled_training")
    requested = {int(row["row_index"]): row for row in metadata}
    parquet = pq.ParquetFile(train)
    columns = ["precursor_mz", "adduct", "ms2_mzs", "ms2_normalized_intensities", "ingest_lib",
               "instrument_type", "collision_energy_ev", "ionization_mode"]
    result = []
    start = 0
    for group in range(parquet.num_row_groups):
        count = parquet.metadata.row_group(group).num_rows
        local = [index - start for index in requested if start <= index < start + count]
        if local:
            rows = parquet.read_row_group(group, columns=columns).take(np.asarray(local, np.int64)).to_pylist()
            for offset, row in zip(local, rows, strict=True):
                result.append({**requested[start + offset], **row})
        start += count
    if len(result) != len(metadata):
        raise Exp006Error("query hydration coverage failure")
    return sorted(result, key=lambda row: (str(row["identity"]), int(row["view_rank"])))


def _collision_energy(values: list[object]) -> float:
    parsed = []
    for value in values:
        try:
            array = np.asarray(value, float)
            parsed.extend(array[np.isfinite(array)].tolist())
        except (TypeError, ValueError):
            pass
    return float(np.median(parsed)) if parsed else 25.0


def _encoder_logits(config: dict[str, Any], cohort: str, draw: int | None, rows: list[dict[str, Any]], mode: str,
                    scope: str) -> dict[str, np.ndarray]:
    destination = data_root(config) / scope / "encoder" / f"{cohort}_{'all' if draw is None else f'draw{draw}'}_{mode}.npz"
    if destination.is_file():
        saved = np.load(destination)
        return {str(key): value for key, value in zip(saved["identities"], saved["logits"], strict=True)}
    from casmi_exp001.analogue import _logits, _model, _prep
    from casmi_exp003.run import _candidate_pool
    from casmi_exp003.shared import usable_views

    exp3 = yaml.safe_load((ROOT / "configs/exp003.yaml").read_text())
    model, device, _ = _model(ROOT, _candidate_pool(exp3)["nbits"])
    if "cuda" not in str(device):
        raise Exp006Error("encoder comparison requires CUDA")
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row["identity"]), []).append(row)
    per_view_rows: list[dict[str, Any]] = []
    merged_rows: list[dict[str, Any]] = []
    keys: dict[str, list[str]] = {}
    for identity, original in sorted(grouped.items()):
        if mode == "shared":
            views, _ = usable_views(original)
        elif mode == "legacy":
            views = sorted(original, key=lambda row: (int(row["view_rank"]), int(row["row_index"])))
        else:
            raise Exp006Error(f"unknown encoder mode: {mode}")
        views = [row for row in views if len(_prep(row["ms2_mzs"], row["ms2_normalized_intensities"], float(row["precursor_mz"]))[0])]
        if not views:
            continue
        identity_keys = []
        for index, row in enumerate(views):
            key = f"{identity}:view:{index}"
            identity_keys.append(key)
            per_view_rows.append({**row, "identity": key})
        keys[identity] = identity_keys
        all_mz = np.concatenate([np.asarray(row["ms2_mzs"], float) for row in views])
        all_i = np.concatenate([np.asarray(row["ms2_normalized_intensities"], float) /
                                max(float(np.asarray(row["ms2_normalized_intensities"], float).max()), 1e-9) for row in views])
        order = np.argsort(all_mz, kind="mergesort")
        all_mz, all_i = all_mz[order], all_i[order]
        keep = np.ones(len(all_mz), bool)
        for index in range(1, len(all_mz)):
            if all_mz[index] - all_mz[index - 1] < 0.005:
                keep[index - 1 if all_i[index] >= all_i[index - 1] else index] = False
        anchor = views[0]
        merged = {**anchor, "identity": f"{identity}:merged", "ms2_mzs": all_mz[keep],
                  "ms2_normalized_intensities": all_i[keep],
                  "precursor_mz": float(np.median([row["precursor_mz"] for row in views]))}
        if mode == "legacy":
            merged["collision_energy_ev"] = 25.0
            merged["ionization_mode"] = "positive" if np.mean([1.0 if str(row.get("ionization_mode", "")).lower() == "positive" else -1.0 for row in views]) > 0 else "negative"
        else:
            merged["collision_energy_ev"] = _collision_energy([row.get("collision_energy_ev") for row in views])
        merged_rows.append(merged)
    per_view = _logits(model, device, per_view_rows)
    merged = _logits(model, device, merged_rows)
    values = {identity: (np.mean(np.stack([per_view[key] for key in identity_keys]), axis=0) + merged[f"{identity}:merged"]) / 2.0
              for identity, identity_keys in keys.items()}
    destination.parent.mkdir(parents=True, exist_ok=True)
    identities = np.asarray(sorted(values), dtype="U14")
    np.savez_compressed(destination, identities=identities,
                        logits=np.stack([values[identity] for identity in identities]).astype(np.float32))
    return values


def _candidate_indices(pool: dict[str, Any], target: float, source: str, mode: str) -> tuple[np.ndarray, str]:
    from casmi_exp003.shared import candidate_indices, source_eligible
    if mode == "shared":
        return candidate_indices(sorted_masses=pool["mass"], sources=pool["sources"], target_mass=target,
                                 query_source=source, tight_ppm=10.0, fallback_ppm=30.0)
    for ppm, label in ((10.0, "tight"), (30.0, "fallback")):
        tolerance = target * ppm / 1e6
        lo = int(np.searchsorted(pool["mass"], target - tolerance, side="left"))
        hi = int(np.searchsorted(pool["mass"], target + tolerance, side="right"))
        raw = np.arange(lo, hi, dtype=np.int64)
        if len(raw):
            return np.asarray([index for index in raw if source_eligible(pool["sources"][index], source)], np.int64), label
    return np.empty(0, np.int64), "empty"


def _features(*, pool: dict[str, Any], library: Any, query_rows: list[dict[str, Any]], query_source: str,
              logits: np.ndarray, excluded: set[str], content: set[str], view_mode: str,
              candidate_mode: str) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    from casmi_exp001.adducts import AdductError, neutral_mass_from_precursor_mz
    from casmi_exp002.fragment import explain_score
    from casmi_exp002.spectral import clean
    from casmi_exp002.v2_features import rank_features
    from casmi_exp003.provider import _fragments
    from casmi_exp003.shared import usable_views

    if view_mode == "shared":
        views, audit = usable_views(query_rows)
        if not views:
            return np.empty(0, object), np.empty((0, 25), np.float32), {**audit, "status": "unsupported_views"}
        target = float(audit["neutral_mass"])
        mode = 1.0 if audit["anchor_polarity"] == "positive" else -1.0
    else:
        views = sorted(query_rows, key=lambda row: (int(row["view_rank"]), int(row["row_index"])))
        try:
            masses = [neutral_mass_from_precursor_mz(float(row["precursor_mz"]), row["adduct"]) for row in views]
        except (AdductError, TypeError, ValueError):
            return np.empty(0, object), np.empty((0, 25), np.float32), {"status": "unsupported_views"}
        target = float(np.median(masses))
        mode = float(np.mean([1.0 if str(row.get("ionization_mode", "")).lower() == "positive" else -1.0 for row in views]))
        audit = {"input_views": len(views), "retained_views": len(views), "neutral_mass": target, "status": "supported"}
    indices, window = _candidate_indices(pool, target, query_source, candidate_mode)
    if not len(indices):
        return np.empty(0, object), np.empty((0, 25), np.float32), {**audit, "status": "empty_candidate_window", "candidate_window": window}
    spectra = [(row["ms2_mzs"], row["ms2_normalized_intensities"]) for row in views]
    direct = library.direct_scores(target_mass=target, query_spectra=spectra, query_source=query_source,
                                   excluded_identities=excluded, excluded_content=content)
    analogues = library.analogue_scores(target_mass=target, query_spectra=spectra, query_source=query_source,
                                        excluded_identities=excluded, excluded_content=content)
    ids = pool["identity"][indices]
    bits = np.unpackbits(np.asarray(pool["packed"][indices]), axis=1)[:, :pool["nbits"]].astype(np.float32)
    direct_values = np.asarray([direct.get(str(identity), 0.0) for identity in ids], np.float32)
    analogue_indices = [pool["identity_to_index"][identity] for identity, _ in analogues if identity in pool["identity_to_index"]]
    analogue_similarity = np.asarray([value for identity, value in analogues if identity in pool["identity_to_index"]], np.float32)
    analogue_bits = np.unpackbits(np.asarray(pool["packed"][analogue_indices]), axis=1)[:, :pool["nbits"]].astype(np.float32) if analogue_indices else None
    prepared = [clean(mz, intensity, entropy_weighting=False) for mz, intensity in spectra]
    fragments = []
    for smiles in pool["smiles"][indices]:
        masses = np.asarray(_fragments(str(smiles)))
        fragments.append(max((explain_score(masses, mz, intensity, mode=mode) for mz, intensity in prepared), default=0.0))
    features = rank_features(bits, direct_values, analogue_bits, analogue_similarity, np.asarray(logits, np.float32), np.asarray(fragments, np.float32))
    return ids, features, {**audit, "status": "supported", "candidate_window": window,
                           "candidate_count": len(indices), "analogue_count": len(analogue_indices)}


def _s_records(cohort: str, draw: int | None) -> np.ndarray:
    base = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004")
    if cohort == "broad":
        path = base / "features" / ("development_all.npz" if draw is None else f"development_draw{draw}.npz")
    else:
        path = base / "wrapup/features" / ("all.npz" if draw is None else f"draw{draw}.npz")
    return np.load(path, allow_pickle=True)["records"]


def _score_record(record: Any, model: Any, arm: str) -> dict[str, Any]:
    identity, regime, ids, features, positions, detail = record
    scores = model.predict_proba(features)[:, 1] if len(features) else np.empty(0)
    value, position = rank(np.asarray(ids), scores, str(identity))
    return {"identity": str(identity), "regime": str(regime), f"{arm}_mrr": value, f"{arm}_rank": position,
            f"{arm}_candidate_count": int(len(ids)), f"{arm}_candidate_survival": bool(len(positions)),
            f"{arm}_status": str(detail.get("status")), f"{arm}_retained_views": int(detail.get("retained_views", 0)),
            f"{arm}_candidate_window": str(detail.get("candidate_window", ""))}


def _custom_records(config: dict[str, Any], *, cohort: str, draw: int | None, scope: str, arm: str,
                    assignments: list[dict[str, Any]], metadata: list[dict[str, Any]], hydrated: list[dict[str, Any]],
                    pool: dict[str, Any], library: Any, logits: dict[str, np.ndarray], view_mode: str,
                    candidate_mode: str) -> np.ndarray:
    suffix = "all" if draw is None else f"draw{draw}"
    path = data_root(config) / scope / "features" / f"{cohort}_{suffix}_{arm}.npz"
    if path.is_file():
        return np.load(path, allow_pickle=True)["records"]
    identities = sorted({str(row["identity"]) for row in assignments if row["cohort"] == "development"})
    evaluation = {str(row["identity"]) for row in assignments if row["cohort"] in {"development", "confirmation"}}
    source = {str(row["identity"]): str(row["query_source"]) for row in assignments if row["cohort"] == "development"}
    grouped = {identity: [] for identity in identities}
    for row in hydrated:
        grouped[str(row["identity"])].append(row)
    records = []
    for identity in identities:
        query = grouped[identity]
        if identity not in logits:
            records.extend((identity, regime, np.empty(0, object), np.empty((0, 25), np.float32), np.empty(0, np.int32),
                            {"status": "unsupported_encoder", "regime": regime}) for regime in ("R1", "R2"))
            continue
        content = {str(row["content_hash"]) for row in query if row.get("content_hash")}
        for regime in ("R1", "R2"):
            excluded = set() if regime == "R1" else set(evaluation)
            ids, features, detail = _features(pool=pool, library=library, query_rows=query,
                query_source=source[identity], logits=logits[identity], excluded=excluded, content=content,
                view_mode=view_mode, candidate_mode=candidate_mode)
            positions = np.flatnonzero(ids == identity).astype(np.int32)
            records.append((identity, regime, ids, features, positions,
                            {**detail, "regime": regime, "full_catalog_answer_present": identity in pool["identity_to_index"],
                             "mass_filter_answer_present": bool(len(positions))}))
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, records=np.asarray(records, object))
    return np.asarray(records, object)


def _reconcile_restoration(records: np.ndarray, shared: np.ndarray, arm: str) -> np.ndarray:
    """Remove unrelated shared-encoder recomputation noise from restoration arms.

    Candidate-changing interventions must recompute candidate-relative features.
    When membership is unchanged, however, the fallback arm is exactly S and the
    view arm must retain S's exact fingerprint columns.
    """
    baseline = {(str(row[0]), str(row[1])): row for row in shared}
    output = []
    for row in records:
        key = (str(row[0]), str(row[1]))
        source = baseline[key]
        same_candidates = np.array_equal(np.asarray(row[2], str), np.asarray(source[2], str))
        if arm == "R_fallback" and same_candidates:
            output.append(source)
            continue
        if arm == "R_view" and same_candidates and len(row[2]):
            values = np.asarray(row[3]).copy()
            values[:, 15:21] = np.asarray(source[3])[:, 15:21]
            output.append((row[0], row[1], row[2], values, row[4], row[5]))
            continue
        output.append(row)
    return np.asarray(output, object)


def _merge_scored(target: dict[tuple[str, str, int | None, str], dict[str, Any]], *, cohort: str,
                  draw: int | None, rows: list[dict[str, Any]]) -> None:
    for row in rows:
        key = (cohort, str(row["regime"]), draw, str(row["identity"]))
        target.setdefault(key, {"cohort": cohort, "regime": str(row["regime"]), "draw": draw,
                                "policy": "all_view" if draw is None else "three_view_mean_5", "identity": str(row["identity"])})
        target[key].update(row)


def _validate_s_reproduction(rows: list[dict[str, Any]]) -> dict[str, float]:
    expected = {
        ("broad", "all_view", "R1"): 0.3457792843979314,
        ("broad", "all_view", "R2"): 0.3129558936082226,
        ("np", "all_view", "R1"): 0.8426287674385237,
        ("np", "all_view", "R2"): 0.6672801541200618,
    }
    # Expected values are checked against the saved EXP004 wrap-up tables below,
    # rather than trusted as literals when those tables are available.
    published = {}
    for path in (ROOT / "experiments/exp004/tables/wrapup/draw_coverage.csv",
                 ROOT / "experiments/exp004/tables/wrapup/np_metrics.csv"):
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                policy = str(row.get("policy"))
                if policy != "all_view":
                    continue
                cohort = "np" if "np_metrics" in path.name else "broad"
                if cohort == "broad":
                    for arm in ("A",):
                        published[(cohort, policy, row["regime"])] = float(row[f"mean_{arm}"])
                elif row["arm"] == "A":
                    published[(cohort, policy, row["regime"])] = float(row["mrr_at_25"])
    expected.update(published)
    actual = {}
    for key, wanted in expected.items():
        cohort, policy, regime = key
        selected = [row for row in rows if row["cohort"] == cohort and row["policy"] == policy and row["regime"] == regime]
        if not selected:
            continue
        value = float(np.mean([row["S_mrr"] for row in selected]))
        if abs(value - wanted) > 1e-10:
            raise Exp006Error(f"S control reproduction failed for {key}: {value} != {wanted}")
        actual["|".join(key)] = value
    return actual


def _execute_comparison(config: dict[str, Any], *, scope: str, limit: int | None) -> dict[str, Any]:
    import joblib
    import resource
    from casmi_exp003.reference import IndexedReferenceLibrary
    from casmi_exp003.run import _candidate_pool

    started = time.monotonic()
    exp3 = yaml.safe_load((ROOT / "configs/exp003.yaml").read_text())
    pool = _candidate_pool(exp3)
    data = json.loads((ROOT / "manifests/data_manifest.json").read_text())
    train = next(Path(row["path"]) for row in data["records"] if row.get("role") == "official_labeled_training")
    audit = json.loads((ROOT / "manifests/audit_manifest.json").read_text())
    library = IndexedReferenceLibrary.load(train_path=train, row_metadata_path=Path(audit["paths"]["row_metadata"]))
    model_path = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/models/author_derived.joblib")
    model = joblib.load(model_path)
    scored: dict[tuple[str, str, int | None, str], dict[str, Any]] = {}
    arms = {
        "L_adapter": ("legacy", "legacy", "legacy"),
        "R_encoder_fusion": ("shared", "shared", "legacy"),
        "R_view": ("legacy", "shared", "shared"),
        "R_fallback": ("shared", "legacy", "shared"),
    }
    for cohort in ("broad", "np"):
        draws = (None, 0) if scope == "profile" else (None, 0, 1, 2, 3, 4)
        for draw in draws:
            assignments, metadata = _metadata_rows(cohort, draw, limit)
            hydrated = _hydrate(metadata)
            identities = {str(row["identity"]) for row in assignments if row["cohort"] == "development"}
            s_records = np.asarray([record for record in _s_records(cohort, draw) if str(record[0]) in identities], object)
            _merge_scored(scored, cohort=cohort, draw=draw,
                          rows=[_score_record(record, model, "S") for record in s_records])
            needed = {"legacy"}
            if draw is None:
                needed.add("shared")
            logits_by_mode = {mode: _encoder_logits(config, cohort, draw, hydrated, mode, scope) for mode in needed}
            selected_arms = arms if draw is None else {"L_adapter": arms["L_adapter"]}
            for arm, (view_mode, candidate_mode, encoder_mode) in selected_arms.items():
                records = _custom_records(config, cohort=cohort, draw=draw, scope=scope, arm=arm,
                    assignments=assignments, metadata=metadata, hydrated=hydrated, pool=pool, library=library,
                    logits=logits_by_mode[encoder_mode], view_mode=view_mode, candidate_mode=candidate_mode)
                if arm in {"R_view", "R_fallback"}:
                    records = _reconcile_restoration(records, s_records, arm)
                    cache = data_root(config) / scope / "features" / f"{cohort}_{'all' if draw is None else f'draw{draw}'}_{arm}.npz"
                    np.savez_compressed(cache, records=records)
                _merge_scored(scored, cohort=cohort, draw=draw,
                              rows=[_score_record(record, model, arm) for record in records])
    rows = list(scored.values())
    metrics, comparisons = aggregate(rows, ["S", "L_adapter", "R_encoder_fusion", "R_view", "R_fallback"],
                                     seed=int(config["local"]["bootstrap_seed"]), resamples=int(config["local"]["bootstrap_resamples"]))
    if scope == "local":
        reproduced = _validate_s_reproduction(rows)
        write_csv(EXP / "tables/local_metrics.csv", metrics)
        write_csv(EXP / "tables/local_paired_comparisons.csv", comparisons)
    else:
        reproduced = {}
    output = data_root(config) / scope
    output.mkdir(parents=True, exist_ok=True)
    atomic_json(output / "scored_rows.json", rows)
    elapsed = time.monotonic() - started
    receipt = {
        "stage": scope, "created_utc": utc(), "scope_limit_per_cohort": limit, "wall_seconds": elapsed,
        "peak_rss_gib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2,
        "rows": len(rows), "metrics": metrics, "comparisons": comparisons, "S_reproduction": reproduced,
        "checkpoint_sha256": "d193f7ef1489b3a5605baa03c980722208667c67656adf2481238d0c38365147",
        "ranker_sha256": sha256(model_path), "confirmation_hydrated": False,
        "output": str(output / "scored_rows.json"), "output_sha256": sha256(output / "scored_rows.json"),
    }
    atomic_json(manifest(f"{scope}.json"), receipt)
    ledger(scope, "completed", wall_seconds=elapsed, rows=len(rows), manifest_sha256=sha256(manifest(f"{scope}.json")))
    return receipt


def stage_profile(config: dict[str, Any]) -> dict[str, Any]:
    return _execute_comparison(config, scope="profile", limit=32)


def stage_local(config: dict[str, Any]) -> dict[str, Any]:
    if not manifest("profile.json").is_file():
        raise Exp006Error("profile must complete before full local comparison")
    return _execute_comparison(config, scope="local", limit=None)


def stage_package(config: dict[str, Any]) -> dict[str, Any]:
    baselines = json.loads(manifest("baselines.json").read_text())
    local_complete = manifest("local.json").is_file()
    reasons = list(baselines["replay_gate"]["blocking_reasons"])
    if not local_complete:
        reasons.append("required local controls incomplete")
    payload = {"stage": "package", "created_utc": utc(), "eligible": not reasons,
               "blocking_reasons": reasons, "bundles_created": [], "private_notebook_runs": 0,
               "submission_authorized": False, "single_arm_fallback": False}
    atomic_json(manifest("replay_gate.json"), payload)
    ledger("package", "gated_out" if reasons else "completed", reasons=reasons)
    return payload


def stage_submit(config: dict[str, Any]) -> dict[str, Any]:
    gate = json.loads(manifest("replay_gate.json").read_text()) if manifest("replay_gate.json").is_file() else stage_package(config)
    if not gate["eligible"]:
        payload = {"stage": "submit", "created_utc": utc(), "status": "not_submitted_gate_failed",
                   "accepted_attempts": 0, "scored_controls": 0, "reasons": gate["blocking_reasons"]}
        atomic_json(manifest("submissions.json"), payload)
        ledger("submit", "not_submitted_gate_failed", reasons=gate["blocking_reasons"])
        return payload
    raise Exp006Error("replay gate unexpectedly passed without frozen package implementation")


def stage_status(config: dict[str, Any]) -> dict[str, Any]:
    jobs = subprocess.run(["squeue", "-u", os.environ.get("USER", ""), "-h", "-o", "%i|%j|%T|%M|%R"],
                          text=True, capture_output=True, check=False).stdout.strip().splitlines()
    submissions = subprocess.run([str(ROOT / ".venv/bin/kaggle"), "competitions", "submissions",
                                  "enveda-CASMI26-molecule-id-mass-spectra", "--format", "json", "--page-size", "100"],
                                 cwd=ROOT, text=True, capture_output=True, check=False)
    payload = {"stage": "status", "created_utc": utc(), "owned_jobs": [row for row in jobs if "exp006" in row.lower()],
               "submission_query_ok": submissions.returncode == 0,
               "exp006_submissions": [], "replay_gate": json.loads(manifest("replay_gate.json").read_text()) if manifest("replay_gate.json").is_file() else None}
    atomic_json(manifest("status_snapshot.json"), payload)
    return payload


def stage_report(config: dict[str, Any]) -> dict[str, Any]:
    import joblib

    model = joblib.load("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/models/author_derived.joblib")
    channel_slices = {"direct": slice(0, 5), "analogue": slice(5, 14), "candidate_count": slice(14, 15),
                      "fingerprint": slice(15, 21), "fragment": slice(21, 25)}
    disagreement_rows = []
    for cohort in ("broad", "np"):
        shared = {(str(row[0]), str(row[1])): row for row in _s_records(cohort, None)}
        for arm in ("L_adapter", "R_encoder_fusion", "R_view", "R_fallback"):
            path = data_root(config) / "local/features" / f"{cohort}_all_{arm}.npz"
            changed = {(str(row[0]), str(row[1])): row for row in np.load(path, allow_pickle=True)["records"]}
            for regime in ("R1", "R2"):
                counts = {"candidate_set_changed": 0, "top1_changed": 0, "top25_order_changed": 0,
                          **{f"{name}_changed": 0 for name in channel_slices}}
                for key in sorted(key for key in shared if key[1] == regime):
                    left, right = shared[key], changed[key]
                    left_ids, right_ids = np.asarray(left[2], str), np.asarray(right[2], str)
                    left_score = model.predict_proba(left[3])[:, 1] if len(left_ids) else np.empty(0)
                    right_score = model.predict_proba(right[3])[:, 1] if len(right_ids) else np.empty(0)
                    left_ranked = left_ids[np.lexsort((left_ids, -left_score))][:25].tolist() if len(left_ids) else []
                    right_ranked = right_ids[np.lexsort((right_ids, -right_score))][:25].tolist() if len(right_ids) else []
                    counts["candidate_set_changed"] += int(set(left_ids) != set(right_ids))
                    counts["top1_changed"] += int((left_ranked[:1] or [None]) != (right_ranked[:1] or [None]))
                    counts["top25_order_changed"] += int(left_ranked != right_ranked)
                    common = sorted(set(left_ids) & set(right_ids))
                    if common:
                        li = {value: index for index, value in enumerate(left_ids)}
                        ri = {value: index for index, value in enumerate(right_ids)}
                        lx = np.asarray([left[3][li[value]] for value in common])
                        rx = np.asarray([right[3][ri[value]] for value in common])
                        for name, columns in channel_slices.items():
                            counts[f"{name}_changed"] += int(not np.allclose(lx[:, columns], rx[:, columns], atol=1e-8, rtol=1e-8))
                disagreement_rows.append({"cohort": cohort, "policy": "all_view", "regime": regime,
                                          "arm": arm, "identities": 256 if cohort == "broad" else 250, **counts})
    write_csv(EXP / "tables/local_disagreements.csv", disagreement_rows)
    local = json.loads(manifest("local.json").read_text()) if manifest("local.json").is_file() else {}
    gate = json.loads(manifest("replay_gate.json").read_text()) if manifest("replay_gate.json").is_file() else stage_package(config)
    submissions = json.loads(manifest("submissions.json").read_text()) if manifest("submissions.json").is_file() else stage_submit(config)
    payload = {"stage": "report", "created_utc": utc(), "local_complete": bool(local), "replay_gate": gate,
               "submissions": submissions, "metrics_rows": len(local.get("metrics", [])),
               "comparison_rows": len(local.get("comparisons", [])),
               "disagreement_rows": len(disagreement_rows),
               "disagreements_sha256": sha256(EXP / "tables/local_disagreements.csv")}
    atomic_json(manifest("report_validation.json"), payload)
    ledger("report", "completed", validation_sha256=sha256(manifest("report_validation.json")))
    return payload


STAGES = {
    "audit": stage_audit, "freeze": stage_freeze, "profile": stage_profile, "local": stage_local,
    "package": stage_package, "submit": stage_submit, "status": stage_status, "report": stage_report,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=tuple(STAGES), required=True)
    parser.add_argument("--config", type=Path, default=EXP / "configs/exp006.yaml")
    args = parser.parse_args()
    config = load_config(args.config.resolve())
    result = STAGES[args.stage](config)
    print(json.dumps({"stage": args.stage, "status": result.get("status", "completed")}, sort_keys=True))


if __name__ == "__main__":
    main()
