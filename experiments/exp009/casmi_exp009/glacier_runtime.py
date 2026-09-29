"""Bounded GLACIER inference and frozen EXP009 G/T candidate fusion."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from .scoring import aggregate_state_scores, greedy_peak_cosine, rerank_supported_positions, unique_by_key

ENERGIES = (10.0, 20.0, 40.0)


def instrument_family(value: object) -> str | None:
    """Map only explicit acquisition labels; never default unknowns to Orbitrap."""
    text = str(value or "").lower()
    if "timstof" in text or "tof" in text:
        return "QTOF"
    if "orbitrap" in text or "exactive" in text:
        return "Orbitrap"
    if "qft" in text or "itft" in text or "hybrid ft" in text:
        return "IT-FT"
    return None


def _valid_structure(smiles: str, valid_atoms: set[int]) -> bool:
    from rdkit import Chem

    molecule = Chem.MolFromSmiles(smiles)
    return bool(
        molecule is not None
        and molecule.GetNumHeavyAtoms() <= 100
        and all(atom.GetAtomicNum() in valid_atoms for atom in molecule.GetAtoms())
    )


def _predict(
    requests: list[tuple[int, str, str, str]], checkpoint: str | Path,
    batch_size: int, workers: int,
) -> tuple[dict[tuple[int, str, str, float], tuple[np.ndarray, np.ndarray]], dict[str, Any]]:
    """Predict sparse spectra for (candidate, smiles, adduct, instrument) requests."""
    import torch
    from torch.utils.data import DataLoader
    import ms_pred.common as common
    from ms_pred.glacier import dataset as glacier_dataset
    from ms_pred.glacier import joint_model
    from ms_pred.glacier.predict_smis_joint import GraphormerFeatDataset, _batch_to_device, collate_predict

    model = joint_model.JointModel.load_from_checkpoint(str(checkpoint), map_location="cpu")
    model.eval().freeze()
    processor = glacier_dataset.TreeProcessor(
        pe_embed_k=model.pe_embed_k,
        root_encode="graphormer",
        embed_elem_group=model.embed_elem_group,
        multi_hop_max_dist=model.multi_hop_max_dist,
    )
    entries = []
    for candidate, smiles, adduct, instrument in requests:
        for energy in ENERGIES:
            name = f"exp009|{candidate}|{adduct}|{instrument}|{energy:g}"
            entries.append((smiles, name, energy, adduct, instrument, f"candidate {candidate}"))
    # Keep this cache deliberately small.  The first scored notebooks used one
    # cache of every requested molecule in each of six DataLoader workers.  The
    # notebook run completed, but Kaggle's stricter code-submission runner
    # rejected that peak host-RAM request.  Entries are sorted by structure, so
    # a bounded cache still reuses the three adjacent collision-energy views.
    data = GraphormerFeatDataset(entries, processor, sort_for_batching=True, feat_cache_size=512)
    loader_args = dict(batch_size=batch_size, num_workers=workers, collate_fn=collate_predict, shuffle=False)
    if workers:
        loader_args.update(multiprocessing_context="fork", prefetch_factor=2, persistent_workers=False)
    loader = DataLoader(data, **loader_args)
    iterator = iter(loader)  # fork CPU workers before CUDA initialization
    model = model.to("cuda:0")
    predictions = {}
    with torch.inference_mode():
        for batch in iterator:
            batch = _batch_to_device(batch, "cuda:0")
            output = model.predict_inten_frag_batch_sparse(batch, sparse_k=200)
            for name, masses, intensities, count in zip(
                batch["pred_names"], output["masses"], output["intens"], output["counts"]
            ):
                _, candidate, adduct, instrument, energy = name.split("|", 4)
                count = int(count)
                predictions[(int(candidate), adduct, instrument, float(energy))] = (
                    np.asarray(masses[:count], dtype=np.float32),
                    np.asarray(intensities[:count], dtype=np.float32),
                )
    return predictions, {
        "checkpoint_hparams": dict(model.hparams),
        "prediction_requests": len(requests),
        "prediction_entries": len(entries),
        "model_supported_instruments": sorted(common.instrument2onehot_pos),
        "model_supported_adducts": sorted(common.ion2onehot_pos),
    }


def rerank(
    recs: list[dict[str, Any]], baseline_scores: dict[str, np.ndarray], pool: dict[str, np.ndarray],
    checkpoint: str | Path, shortlist_k: int = 64, batch_size: int = 32, workers: int = 6,
) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    """Return score arrays whose stable descending order is frozen G/T order."""
    import ms_pred.common as common

    by_mid = {record["mid"]: record for record in recs}
    baseline_orders: dict[str, list[int]] = {}
    requests: dict[tuple[int, str, str], tuple[int, str, str, str]] = {}
    candidate_states: dict[tuple[str, int], set[tuple[str, str]]] = defaultdict(set)
    valid_atoms = set(common.chem_utils.VALID_ATOM_NUM)
    supported_adducts = set(common.ion2onehot_pos)
    unsupported_views = 0
    invalid_structures = 0
    for mid, scores in baseline_scores.items():
        record = by_mid[mid]
        raw = record["cand"][np.argsort(-scores, kind="mergesort")].tolist()
        order = unique_by_key(raw, pool["keys"])
        baseline_orders[mid] = order
        for candidate in order[:shortlist_k]:
            smiles = str(pool["smiles"][candidate])
            if not _valid_structure(smiles, valid_atoms):
                invalid_structures += 1
                continue
            for adduct, instrument_raw in zip(record["adducts"], record["instruments"]):
                instrument = instrument_family(instrument_raw)
                if adduct not in supported_adducts or instrument is None:
                    unsupported_views += 1
                    continue
                candidate_states[(mid, candidate)].add((adduct, instrument))
                requests.setdefault((candidate, adduct, instrument), (candidate, smiles, adduct, instrument))
    predictions, diagnostics = _predict(list(requests.values()), checkpoint, batch_size, workers)

    fused_orders: dict[str, list[int]] = {}
    supported_candidates = 0
    scored_views = 0
    for mid, baseline in baseline_orders.items():
        record = by_mid[mid]
        learned: dict[int, float] = {}
        for candidate in baseline[:shortlist_k]:
            view_scores = []
            for observed, precursor, adduct, instrument_raw in zip(
                record["specs"], record["precursors"], record["adducts"], record["instruments"]
            ):
                instrument = instrument_family(instrument_raw)
                if (adduct, instrument) not in candidate_states.get((mid, candidate), set()):
                    continue
                energy_scores = []
                for energy in ENERGIES:
                    predicted = predictions.get((candidate, adduct, instrument, energy))
                    if predicted is None:
                        continue
                    energy_scores.append(greedy_peak_cosine(
                        predicted[0], predicted[1], observed[0], observed[1], float(precursor)
                    ))
                if energy_scores:
                    view_scores.append(((adduct, instrument), max(energy_scores)))
                    scored_views += 1
            score = aggregate_state_scores(view_scores)
            if score is not None:
                learned[candidate] = score
        supported_candidates += len(learned)
        fused_orders[mid] = rerank_supported_positions(baseline, learned, rrf_k=10, learned_weight=0.25)

    output = {}
    changed_top1 = 0
    changed_rows = 0
    for mid, order in fused_orders.items():
        baseline = baseline_orders[mid]
        changed_top1 += order[0] != baseline[0]
        changed_rows += order != baseline
        rank_value = {candidate: len(order) - rank for rank, candidate in enumerate(order)}
        output[mid] = np.asarray([rank_value[int(candidate)] for candidate in by_mid[mid]["cand"]], dtype=float)
    diagnostics.update({
        "shortlist_k": shortlist_k,
        "queries": len(output),
        "supported_candidates": supported_candidates,
        "scored_views": scored_views,
        "unsupported_view_candidate_pairs": unsupported_views,
        "invalid_structures": invalid_structures,
        "changed_top1": changed_top1,
        "changed_rows": changed_rows,
    })
    return output, diagnostics
