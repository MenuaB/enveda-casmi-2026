"""Run the pinned GLACIER checkpoint on a deterministic 32-molecule pilot."""

from __future__ import annotations

import hashlib
import json
import os
import resource
import sys
import time
import types
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import torch
from rdkit import Chem
from torch.utils.data import DataLoader

from casmi_exp009 import pygmtools_compat, torch_scatter_compat

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")
SOURCE = PRIVATE / "sources/ms-pred"
CHECKPOINT = PRIVATE / "models/msg_glacier/best.ckpt"
sys.path.insert(0, str(SOURCE / "src"))
sys.modules.setdefault("torch_scatter", torch_scatter_compat)
sys.modules.setdefault("pygmtools", pygmtools_compat)
# Plotting is not used by the profile; avoid loading RDKit's optional X11 renderer.
sys.modules.setdefault("rdkit.Chem.Draw", types.ModuleType("rdkit.Chem.Draw"))

from ms_pred.glacier import dataset as glacier_dataset  # noqa: E402
from ms_pred.glacier import joint_model  # noqa: E402
import ms_pred.common as common  # noqa: E402
from ms_pred.glacier.predict_smis_joint import (  # noqa: E402
    GraphormerFeatDataset,
    _batch_to_device,
    collate_predict,
)


def digest(path: Path) -> str:
    block = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            block.update(chunk)
    return block.hexdigest()


def main() -> None:
    assert torch.cuda.is_available(), "Slurm H100 allocation is required"
    split = pq.read_table(PRIVATE / "adaptation/split_rows.parquet").to_pandas()
    supported = split.adduct.isin(common.ion2mass)
    unique = split[supported].drop_duplicates("identity").copy()
    unique["atoms"] = unique.smiles.map(lambda value: Chem.MolFromSmiles(value).GetNumAtoms())
    unique = unique.sort_values(["atoms", "identity"], kind="mergesort")
    pilot = unique.iloc[np.linspace(0, len(unique) - 1, 32, dtype=int)]
    assert len(pilot) == 32
    entries = []
    for row in pilot.itertuples():
        for energy in (10.0, 20.0, 40.0):
            entries.append((row.smiles, f"pilot_{row.identity}_{int(energy)}", energy,
                            row.adduct, row.instrument_family, f"ikey {row.identity}"))

    started = time.perf_counter()
    model = joint_model.JointModel.load_from_checkpoint(CHECKPOINT, map_location="cpu")
    model.eval().freeze()
    tree_processor = glacier_dataset.TreeProcessor(
        pe_embed_k=model.pe_embed_k,
        root_encode="graphormer",
        embed_elem_group=model.embed_elem_group,
        multi_hop_max_dist=model.multi_hop_max_dist,
    )
    data = GraphormerFeatDataset(entries, tree_processor, sort_for_batching=True, feat_cache_size=64)
    loader = DataLoader(data, batch_size=16, num_workers=4, collate_fn=collate_predict,
                        multiprocessing_context="fork", prefetch_factor=2)
    iterator = iter(loader)
    model = model.to("cuda:0")
    batches = 0
    finite_rows = 0
    peak_counts = []
    with torch.inference_mode():
        for batch in iterator:
            batch = _batch_to_device(batch, "cuda:0")
            out = model.predict_inten_frag_batch_sparse(batch, sparse_k=200)
            for masses, intensities, count in zip(out["masses"], out["intens"], out["counts"]):
                assert torch.isfinite(torch.as_tensor(masses[: int(count)])).all()
                assert torch.isfinite(torch.as_tensor(intensities[: int(count)])).all()
            peak_counts.extend(int(value) for value in out["counts"])
            finite_rows += len(out["counts"])
            batches += 1
    elapsed = time.perf_counter() - started
    receipt = {
        "stage": "profile_glacier",
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "job_id": os.environ.get("SLURM_JOB_ID"),
        "checkpoint_sha256": digest(CHECKPOINT),
        "checkpoint_hparams": dict(model.hparams),
        "molecules": len(pilot),
        "entries": len(entries),
        "energies": [10, 20, 40],
        "atom_count_min_median_max": [int(pilot.atoms.min()), float(pilot.atoms.median()), int(pilot.atoms.max())],
        "batches": batches,
        "finite_rows": finite_rows,
        "predicted_peak_count_min_max": [min(peak_counts), max(peak_counts)],
        "wall_seconds": elapsed,
        "projected_400x64x3_hours_linear": elapsed * 400 * 64 / 32 / 3600,
        "peak_rss_gib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2,
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
    }
    output = ROOT / "experiments/exp009/manifests/profile_glacier.json"
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(receipt, indent=2, default=str) + "\n")
    temporary.replace(output)
    print(json.dumps(receipt, indent=2, default=str))


if __name__ == "__main__":
    main()
