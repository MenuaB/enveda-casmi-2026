"""Pinned native MSG-MIST inference for the frozen EXP011 challenger."""

from __future__ import annotations

import hashlib
import json
import sys
import types
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

try:
    from .scoring import rerank_formula_positions, score_array_from_order, selected_formula_groups
except ImportError:  # embedded notebook module
    from exp011_scoring import rerank_formula_positions, score_array_from_order, selected_formula_groups

MODEL_SHA256 = "59562ea6b41fdef0202a69b4a30dedcbc6a4ae5bb13d91ccd229c0407a832e35"
SOURCE_COMMIT = "16b44380097c658f36a4e6043a63988f47abf9ce"
VALID_ELEMENTS = frozenset(("C", "H", "As", "B", "Br", "Cl", "Co", "F", "Fe", "I", "K", "N", "Na", "O", "P", "S", "Se", "Si"))
H_ADDUCTS = frozenset(("[M+H]+", "M+H"))


def digest(path: str | Path) -> str:
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            value.update(block)
    return value.hexdigest()


def spectrum_cache_key(
    mz: np.ndarray,
    intensity: np.ndarray,
    formula: str,
    adduct: str,
    model_sha256: str = MODEL_SHA256,
) -> str:
    """Content key; formula is mandatory so hypotheses cannot overwrite one another."""
    value = hashlib.sha256()
    value.update(np.asarray(mz, dtype="<f4").tobytes())
    value.update(np.asarray(intensity, dtype="<f4").tobytes())
    value.update(f"|{formula}|{adduct}|ppm:20|floor:.001|peaks:50|{model_sha256}".encode())
    return value.hexdigest()


def candidate_formula(smiles: str) -> str | None:
    """Neutral exact formula from the parent pool representation, or unsupported."""
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula

    text = str(smiles)
    if not text or "." in text:
        return None
    molecule = Chem.MolFromSmiles(text)
    if molecule is None or Chem.GetFormalCharge(molecule) != 0:
        return None
    if any(atom.GetSymbol() not in VALID_ELEMENTS for atom in molecule.GetAtoms()):
        return None
    formula = CalcMolFormula(molecule)
    if not formula or "+" in formula or "-" in formula:
        return None
    return formula


def selected_h_views(record: dict[str, Any], *, max_views: int = 4) -> list[dict[str, Any]]:
    """Stable filtering of the parent's genuine positive protonated views."""
    result: list[dict[str, Any]] = []
    items = zip(
        record.get("specs", []),
        record.get("adducts", []),
        record.get("modes", []),
        record.get("instruments", [""] * len(record.get("specs", []))),
    )
    for index, (spectrum, raw_adduct, mode, instrument) in enumerate(items):
        if str(raw_adduct).strip() not in H_ADDUCTS or float(mode) <= 0:
            continue
        mz, intensity = spectrum
        result.append({
            "index": index,
            "mz": np.asarray(mz, dtype=np.float32),
            "intensity": np.asarray(intensity, dtype=np.float32),
            "adduct": "[M+H]+",
            "instrument": str(instrument),
        })
        if len(result) == max_views:
            break
    return result


def _stub_optional_ray() -> None:
    """MIST imports Ray training hooks unconditionally; inference never uses them."""
    if "ray.tune.integration.pytorch_lightning" in sys.modules:
        return
    ray = types.ModuleType("ray")
    tune = types.ModuleType("ray.tune")
    integration = types.ModuleType("ray.tune.integration")
    lightning = types.ModuleType("ray.tune.integration.pytorch_lightning")
    lightning.TuneCallback = object
    sys.modules.update({
        "ray": ray,
        "ray.tune": tune,
        "ray.tune.integration": integration,
        "ray.tune.integration.pytorch_lightning": lightning,
    })


def _stub_legacy_lightning() -> None:
    """Expose only the Lightning surface inherited by native inference classes.

    The pinned 2022 source imports removed training-only Lightning modules at
    module import time.  MIST inference uses ordinary ``torch.nn.Module``
    behavior, so this avoids replacing Kaggle's modern Lightning installation
    or invoking any training helper.
    """
    if "mist.models.base" in sys.modules:
        return
    import torch

    class LightningModule(torch.nn.Module):
        def save_hyperparameters(self, *args: Any, **kwargs: Any) -> None:
            del args, kwargs

        @property
        def device(self) -> Any:
            return next(self.parameters()).device

        def log(self, *args: Any, **kwargs: Any) -> None:
            del args, kwargs

    lightning = types.ModuleType("pytorch_lightning")
    lightning.LightningModule = LightningModule
    lightning.LightningDataModule = object
    lightning.Trainer = object
    lightning.loggers = types.SimpleNamespace(TensorBoardLogger=object)
    callbacks = types.ModuleType("pytorch_lightning.callbacks")
    early = types.ModuleType("pytorch_lightning.callbacks.early_stopping")
    lr = types.ModuleType("pytorch_lightning.callbacks.lr_monitor")
    checkpoint = types.ModuleType("pytorch_lightning.callbacks.model_checkpoint")
    early.EarlyStopping = object
    lr.LearningRateMonitor = object
    checkpoint.ModelCheckpoint = object
    loggers = types.ModuleType("pytorch_lightning.loggers")
    loggers_base = types.ModuleType("pytorch_lightning.loggers.base")
    loggers_base.LightningLoggerBase = object
    loggers_base.rank_zero_experiment = lambda function: function
    utilities = types.ModuleType("pytorch_lightning.utilities")
    rank_zero = types.ModuleType("pytorch_lightning.utilities.rank_zero")
    rank_zero.rank_zero_only = lambda function: function
    sys.modules.update({
        "pytorch_lightning": lightning,
        "pytorch_lightning.callbacks": callbacks,
        "pytorch_lightning.callbacks.early_stopping": early,
        "pytorch_lightning.callbacks.lr_monitor": lr,
        "pytorch_lightning.callbacks.model_checkpoint": checkpoint,
        "pytorch_lightning.loggers": loggers,
        "pytorch_lightning.loggers.base": loggers_base,
        "pytorch_lightning.utilities": utilities,
        "pytorch_lightning.utilities.rank_zero": rank_zero,
    })


def _native() -> tuple[Any, Any, Any, Any, Any]:
    _stub_optional_ray()
    _stub_legacy_lightning()
    from mist import utils
    from mist.data import data, featurizers
    from mist.models import base
    return utils, data, featurizers, base, __import__("torch")


def load_model(checkpoint: str | Path, device: str = "cpu") -> tuple[Any, dict[str, Any]]:
    utils, data, featurizers, base, torch = _native()
    del utils, data, featurizers
    if digest(checkpoint) != MODEL_SHA256:
        raise RuntimeError("MIST checkpoint hash mismatch")
    payload = torch.load(str(checkpoint), map_location="cpu", weights_only=False)
    hparams = dict(payload["hyper_parameters"])
    if hparams.get("fp_names") != ["morgan4096"] or hparams.get("model") != "MistNet":
        raise RuntimeError("checkpoint is not the pinned MSG Morgan4096 MIST model")
    model = base.build_model(**hparams)
    model.load_state_dict(payload["state_dict"], strict=True)
    model.eval().to(device)
    if int(model.output_size) != 4096:
        raise RuntimeError("MIST checkpoint output is not 4096-dimensional")
    hparams["_checkpoint_epoch"] = payload.get("epoch")
    return model, hparams


def _prepare_features(
    requests: list[dict[str, Any]],
    cache_dir: Path,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Run native 20 ppm/.001/top-50 assignment and native test featurization."""
    utils, data, featurizers, _, _ = _native()
    cache_dir.mkdir(parents=True, exist_ok=True)
    stats = Counter()
    spectra = []
    for request in requests:
        mz = np.asarray(request["mz"], dtype=float)
        intensity = np.asarray(request["intensity"], dtype=float)
        valid = np.isfinite(mz) & np.isfinite(intensity) & (intensity > 0)
        mz, intensity = mz[valid], intensity[valid]
        if not len(mz):
            stats["empty_spectrum"] += 1
            continue
        intensity = intensity / intensity.max()
        processed = np.column_stack((mz, np.sqrt(intensity)))
        processed = utils.max_inten_spec(processed, max_num_inten=50, inten_thresh=0.001)
        key = spectrum_cache_key(mz, intensity, request["formula"], "[M+H]+")
        destination = cache_dir / f"{key}.json"
        try:
            if not destination.exists():
                assigned = utils.get_output_dict(
                    spec_name=key,
                    spec=processed,
                    form=request["formula"],
                    mass_diff_type="ppm",
                    mass_diff_thresh=20,
                    ion_type="[M+H]+",
                )
                temporary = destination.with_suffix(".tmp")
                temporary.write_text(json.dumps(assigned, separators=(",", ":")))
                temporary.replace(destination)
                stats["cache_write"] += 1
            else:
                stats["cache_hit"] += 1
        except (KeyError, ValueError, MemoryError, OverflowError):
            stats["assignment_error"] += 1
            continue
        spectra.append((request, data.Spectra(
            spectra_name=key,
            spectra_formula=request["formula"],
            instrument=request.get("instrument", ""),
        )))
    featurizer = featurizers.PeakFormulaTest(
        subform_folder=str(cache_dir),
        forward_labels=None,
        augment_data=False,
        augment_prob=0.0,
        remove_prob=0.0,
        inten_prob=0.0,
        magma_folder=None,
        forward_aug_folder=None,
        max_peaks=None,
        inten_transform="float",
        cls_type="ms1",
        cache_featurizers=False,
    )
    prepared = []
    for request, spectrum in spectra:
        try:
            prepared.append((request, featureizer.featurize(spectrum, train_mode=False)))
        except (KeyError, ValueError, MemoryError, OverflowError):
            stats["featurization_error"] += 1
    return prepared, dict(stats)


def predict_formula_views(
    requests: list[dict[str, Any]],
    checkpoint: str | Path,
    cache_dir: str | Path,
    *,
    device: str,
    batch_size: int = 32,
) -> tuple[dict[tuple[str, str, int], np.ndarray], dict[str, Any]]:
    """Predict one continuous fingerprint for every formula/view request."""
    _, _, featurizers, _, torch = _native()
    model, hparams = load_model(checkpoint, device=device)
    prepared, cache_stats = _prepare_features(requests, Path(cache_dir))
    output: dict[tuple[str, str, int], np.ndarray] = {}
    with torch.inference_mode():
        for start in range(0, len(prepared), batch_size):
            part = prepared[start:start + batch_size]
            batch = featurizers.PeakFormulaTest.collate_fn([feature for _, feature in part])
            batch = {key: value.to(device) if isinstance(value, torch.Tensor) else value for key, value in batch.items()}
            predictions = model.encode_spectra(batch)[0].detach().cpu().numpy()
            for (request, _), prediction in zip(part, predictions, strict=True):
                output[(str(request["mid"]), str(request["formula"]), int(request["view_index"]))] = np.asarray(prediction, dtype=np.float32)
    return output, {
        "requests": len(requests),
        "predictions": len(output),
        "cache": cache_stats,
        "checkpoint_epoch": int(hparams["_checkpoint_epoch"]) if hparams.get("_checkpoint_epoch") is not None else None,
        "output_dimension": int(model.output_size),
        "continuous_predictions": True,
    }


def native_fingerprint(smiles: str) -> np.ndarray | None:
    """Use the pinned native radius-2 Morgan4096 implementation."""
    _, data, featurizers, _, _ = _native()
    molecule = data.Mol.MolFromSmiles(str(smiles))
    if molecule is None:
        return None
    featureizer = featurizers.FingerprintFeaturizer(fp_names=["morgan4096"], cache_featurizers=False)
    value = np.asarray(featureizer.featurize(molecule), dtype=np.float32)
    return value if value.shape == (4096,) and np.isfinite(value).all() else None


def rerank(
    recs: list[dict[str, Any]],
    g_scores: dict[str, np.ndarray],
    pool: dict[str, np.ndarray],
    checkpoint: str | Path,
    cache_dir: str | Path,
    *,
    source_root: str | Path | None = None,
    python_dependencies: str | Path | None = None,
    device: str = "cuda:0",
    batch_size: int = 32,
    candidate_prefix: int = 256,
    max_formula_groups: int = 16,
    max_views: int = 4,
) -> tuple[dict[str, np.ndarray], dict[str, Any], dict[str, dict[str, Any]]]:
    """Apply MIST only within candidate-derived formula groups."""
    if python_dependencies:
        sys.path.insert(0, str(python_dependencies))
    if source_root:
        sys.path.insert(0, str(Path(source_root) / "src"))
    from rdkit import Chem  # validate runtime before any output mutation
    del Chem

    keys = pool["keys"]
    smiles = pool["smiles"]
    baseline_orders: dict[str, list[int]] = {}
    selected: dict[str, list[tuple[str, list[int], list[int]]]] = {}
    views: dict[str, list[dict[str, Any]]] = {}
    formulas_by_candidate: dict[int, str | None] = {}
    requests: list[dict[str, Any]] = []
    diagnostics = Counter()
    for record in recs:
        mid = str(record["mid"])
        if mid not in g_scores or not len(record.get("cand", [])):
            continue
        raw = np.asarray(record["cand"])[np.argsort(-np.asarray(g_scores[mid]), kind="mergesort")]
        order: list[int] = []
        seen: set[str] = set()
        for candidate in raw:
            identity = str(keys[int(candidate)])
            if identity not in seen:
                seen.add(identity)
                order.append(int(candidate))
        baseline_orders[mid] = order
        local_formulas: dict[int, str | None] = {}
        for candidate in order[:candidate_prefix]:
            if candidate not in formulas_by_candidate:
                formulas_by_candidate[candidate] = candidate_formula(str(smiles[candidate]))
            local_formulas[candidate] = formulas_by_candidate[candidate]
        groups = selected_formula_groups(
            order,
            local_formulas,
            candidate_prefix=candidate_prefix,
            max_groups=max_formula_groups,
        )
        selected[mid] = groups
        current_views = selected_h_views(record, max_views=max_views)
        views[mid] = current_views
        diagnostics["selected_groups"] += len(groups)
        diagnostics["selected_candidates"] += sum(len(group[1]) for group in groups)
        if not current_views:
            diagnostics["no_valid_view_queries"] += 1
            continue
        for formula, _, _ in groups:
            for view in current_views:
                requests.append({"mid": mid, "formula": formula, "view_index": view["index"], **view})

    predictions, prediction_diagnostics = predict_formula_views(
        requests,
        checkpoint,
        cache_dir,
        device=device,
        batch_size=batch_size,
    ) if requests else ({}, {"requests": 0, "predictions": 0, "continuous_predictions": True})

    candidate_fingerprints: dict[int, np.ndarray | None] = {}
    output: dict[str, np.ndarray] = {}
    details: dict[str, dict[str, Any]] = {}
    reasons = Counter()
    for record in recs:
        mid = str(record["mid"])
        if mid not in baseline_orders:
            continue
        baseline = baseline_orders[mid]
        formula_scores: dict[str, dict[int, float]] = {}
        for formula, candidates, _ in selected[mid]:
            formula_predictions = [
                predictions[(mid, formula, view["index"])]
                for view in views[mid]
                if (mid, formula, view["index"]) in predictions
            ]
            if len(formula_predictions) != len(views[mid]) or not formula_predictions:
                reasons["missing_formula_prediction"] += 1
                continue
            fingerprints = []
            valid = True
            for candidate in candidates:
                if candidate not in candidate_fingerprints:
                    candidate_fingerprints[candidate] = native_fingerprint(str(smiles[candidate]))
                fingerprint = candidate_fingerprints[candidate]
                if fingerprint is None:
                    valid = False
                    break
                fingerprints.append(fingerprint)
            if not valid:
                reasons["candidate_fingerprint_failure"] += 1
                continue
            matrix = np.vstack(fingerprints)
            norms = np.linalg.norm(matrix, axis=1)
            per_view = []
            for prediction in formula_predictions:
                prediction_norm = float(np.linalg.norm(prediction))
                if not np.isfinite(prediction_norm) or prediction_norm == 0 or np.any(norms == 0):
                    valid = False
                    break
                per_view.append(matrix @ prediction / (norms * prediction_norm))
            if not valid:
                reasons["nonfinite_cosine"] += 1
                continue
            values = np.mean(np.vstack(per_view), axis=0)
            formula_scores[formula] = {candidate: float(value) for candidate, value in zip(candidates, values, strict=True)}
        arranged, group_reasons = rerank_formula_positions(baseline, selected[mid], formula_scores)
        reasons.update(group_reasons.values())
        details[mid] = {
            "baseline_order": baseline,
            "final_order": arranged,
            "groups": selected[mid],
            "formula_scores": formula_scores,
            "view_indices": [view["index"] for view in views[mid]],
            "group_reasons": group_reasons,
        }
        output[mid] = score_array_from_order(arranged, record["cand"])
        diagnostics["changed_rows"] += arranged != baseline
        diagnostics["changed_top1"] += bool(arranged and baseline and arranged[0] != baseline[0])
    result_diagnostics = {
        **dict(diagnostics),
        "queries": len(output),
        "candidate_prefix": candidate_prefix,
        "max_formula_groups": max_formula_groups,
        "max_views": max_views,
        "rrf": {"k": 10, "g_weight": 0.40, "mist_weight": 0.60},
        "fallback_reasons": dict(reasons),
        "prediction": prediction_diagnostics,
        "model_sha256": MODEL_SHA256,
        "source_commit": SOURCE_COMMIT,
    }
    return output, result_diagnostics, details
